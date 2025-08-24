"""
S3 Manager for Tribal Trust Ledger
Manages data uploads to AWS S3 bucket for auditing and data persistence.
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List
import hashlib

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from loguru import logger

from src.core.config_manager import ConfigManager


class S3Manager:
    """Manages AWS S3 operations for the Tribal Trust Ledger."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize the S3 manager.
        
        Args:
            config: Configuration manager instance
        """
        self.config = config
        self.aws_config = config.get_section('aws', {})
        
        # S3 configuration
        self.bucket_name = self.aws_config.get('bucket_name')
        self.region = self.aws_config.get('region', 'us-east-1')
        self.access_key = self.aws_config.get('access_key')
        self.secret_key = self.aws_config.get('secret_key')
        self.upload_interval = self.aws_config.get('upload_interval', 3600)  # 1 hour
        
        # S3 client
        self.s3_client = None
        self._initialize_s3_client()
        
        # Upload state
        self.last_upload = None
        self.upload_count = 0
        self.failed_uploads = 0
        self.upload_task = None
        self.running = False
        
        # Data cache for uploads
        self.data_cache = []
        self.max_cache_size = 1000  # Maximum number of data points to cache
        
        logger.info("S3 Manager initialized")
    
    def _initialize_s3_client(self):
        """Initialize the S3 client."""
        try:
            if not all([self.bucket_name, self.access_key, self.secret_key]):
                logger.warning("Incomplete AWS configuration, S3 uploads will be disabled")
                return
            
            # Create S3 client
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key,
                region_name=self.region
            )
            
            # Test connection
            self._test_s3_connection()
            
            logger.info("S3 client initialized successfully")
            
        except NoCredentialsError:
            logger.error("AWS credentials not found")
            self.s3_client = None
        except ClientError as e:
            logger.error(f"AWS client error: {e}")
            self.s3_client = None
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {e}")
            self.s3_client = None
    
    def _test_s3_connection(self):
        """Test S3 connection by listing buckets."""
        try:
            response = self.s3_client.list_buckets()
            buckets = [bucket['Name'] for bucket in response['Buckets']]
            
            if self.bucket_name in buckets:
                logger.info(f"S3 bucket '{self.bucket_name}' is accessible")
            else:
                logger.warning(f"S3 bucket '{self.bucket_name}' not found in accessible buckets")
                
        except ClientError as e:
            logger.error(f"S3 connection test failed: {e}")
            raise
    
    async def start(self):
        """Start the S3 manager."""
        if self.running:
            logger.warning("S3 Manager is already running")
            return
        
        if not self.s3_client:
            logger.warning("S3 client not available, S3 Manager will not start")
            return
        
        logger.info("Starting S3 Manager...")
        
        self.running = True
        self.upload_task = asyncio.create_task(self._upload_loop())
        
        logger.info("S3 Manager started successfully")
    
    async def shutdown(self):
        """Shutdown the S3 manager."""
        if not self.running:
            return
        
        logger.info("Shutting down S3 Manager...")
        
        self.running = False
        
        if self.upload_task and not self.upload_task.done():
            self.upload_task.cancel()
            try:
                await self.upload_task
            except asyncio.CancelledError:
                pass
        
        # Final upload of cached data
        if self.data_cache:
            await self._upload_cached_data()
        
        logger.info("S3 Manager shut down successfully")
    
    async def _upload_loop(self):
        """Main upload loop."""
        try:
            while self.running:
                # Wait for next upload interval
                await asyncio.sleep(self.upload_interval)
                
                # Upload cached data
                if self.data_cache:
                    await self._upload_cached_data()
                
        except asyncio.CancelledError:
            logger.info("Upload loop cancelled")
            raise
        except Exception as e:
            logger.error(f"Upload loop error: {e}")
            self.running = False
    
    async def add_data_for_upload(self, data: Dict[str, Any]):
        """Add data to the upload cache."""
        try:
            # Add timestamp if not present
            if 'upload_timestamp' not in data:
                data['upload_timestamp'] = datetime.now().isoformat()
            
            # Add data to cache
            self.data_cache.append(data)
            
            # Limit cache size
            if len(self.data_cache) > self.max_cache_size:
                # Remove oldest entries
                self.data_cache = self.data_cache[-self.max_cache_size:]
                logger.debug(f"Data cache trimmed to {self.max_cache_size} entries")
            
            logger.debug(f"Data added to upload cache (cache size: {len(self.data_cache)})")
            
        except Exception as e:
            logger.error(f"Failed to add data to upload cache: {e}")
    
    async def _upload_cached_data(self):
        """Upload all cached data to S3."""
        if not self.data_cache:
            logger.debug("No data to upload")
            return
        
        try:
            # Prepare upload data
            upload_data = {
                'timestamp': datetime.now().isoformat(),
                'data_points': self.data_cache,
                'count': len(self.data_cache),
                'checksum': self._calculate_data_checksum(self.data_cache)
            }
            
            # Generate filename
            filename = self._generate_filename()
            
            # Upload to S3
            success = await self._upload_to_s3(filename, upload_data)
            
            if success:
                await self._handle_successful_upload(filename, len(self.data_cache))
            else:
                await self._handle_failed_upload()
                
        except Exception as e:
            logger.error(f"Failed to upload cached data: {e}")
            await self._handle_failed_upload()
    
    def _calculate_data_checksum(self, data: List[Dict[str, Any]]) -> str:
        """Calculate checksum of data for integrity verification."""
        try:
            # Convert data to sorted JSON string for consistent checksum
            data_str = json.dumps(data, sort_keys=True, default=str)
            checksum = hashlib.md5(data_str.encode()).hexdigest()
            return checksum
        except Exception as e:
            logger.error(f"Failed to calculate checksum: {e}")
            return "checksum_error"
    
    def _generate_filename(self) -> str:
        """Generate filename for S3 upload."""
        timestamp = datetime.now()
        
        # Format: tribal-trust-ledger/YYYY/MM/DD/HH/data-YYYYMMDD-HHMMSS.json
        filename = (
            f"tribal-trust-ledger/"
            f"{timestamp.year:04d}/"
            f"{timestamp.month:02d}/"
            f"{timestamp.day:02d}/"
            f"{timestamp.hour:02d}/"
            f"data-{timestamp.strftime('%Y%m%d-%H%M%S')}.json"
        )
        
        return filename
    
    async def _upload_to_s3(self, filename: str, data: Dict[str, Any]) -> bool:
        """Upload data to S3."""
        if not self.s3_client:
            logger.error("S3 client not available")
            return False
        
        try:
            # Convert data to JSON
            json_data = json.dumps(data, indent=2, default=str)
            
            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=filename,
                Body=json_data,
                ContentType='application/json',
                Metadata={
                    'upload_timestamp': datetime.now().isoformat(),
                    'data_points': str(len(data.get('data_points', []))),
                    'checksum': data.get('checksum', 'unknown')
                }
            )
            
            logger.info(f"Data uploaded to S3: {filename}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            logger.error(f"S3 upload failed - {error_code}: {error_message}")
            return False
        except Exception as e:
            logger.error(f"S3 upload error: {e}")
            return False
    
    async def _handle_successful_upload(self, filename: str, data_count: int):
        """Handle successful upload."""
        self.last_upload = datetime.now()
        self.upload_count += 1
        
        # Clear cache after successful upload
        self.data_cache.clear()
        
        logger.info(f"Upload successful: {filename} ({data_count} data points)")
    
    async def _handle_failed_upload(self):
        """Handle failed upload."""
        self.failed_uploads += 1
        
        logger.warning(f"Upload failed (total failures: {self.failed_uploads})")
        
        # Keep data in cache for retry
        logger.info(f"Data kept in cache for retry (cache size: {len(self.data_cache)})")
    
    async def upload_data_immediately(self, data: Dict[str, Any]) -> bool:
        """Upload data immediately without caching."""
        try:
            # Prepare upload data
            upload_data = {
                'timestamp': datetime.now().isoformat(),
                'data_points': [data],
                'count': 1,
                'checksum': self._calculate_data_checksum([data])
            }
            
            # Generate filename
            filename = self._generate_filename()
            
            # Upload to S3
            success = await self._upload_to_s3(filename, upload_data)
            
            if success:
                self.upload_count += 1
                logger.info(f"Immediate upload successful: {filename}")
            else:
                self.failed_uploads += 1
                logger.error(f"Immediate upload failed: {filename}")
            
            return success
            
        except Exception as e:
            logger.error(f"Immediate upload error: {e}")
            self.failed_uploads += 1
            return False
    
    async def upload_weekly_summary(self, summary_data: Dict[str, Any]) -> bool:
        """Upload weekly summary report."""
        try:
            # Prepare weekly summary
            upload_data = {
                'timestamp': datetime.now().isoformat(),
                'type': 'weekly_summary',
                'summary': summary_data,
                'checksum': self._calculate_data_checksum([summary_data])
            }
            
            # Generate weekly summary filename
            timestamp = datetime.now()
            filename = (
                f"tribal-trust-ledger/weekly-summaries/"
                f"summary-{timestamp.strftime('%Y-%m')}-week-{timestamp.isocalendar()[1]}.json"
            )
            
            # Upload to S3
            success = await self._upload_to_s3(filename, upload_data)
            
            if success:
                logger.info(f"Weekly summary uploaded: {filename}")
            else:
                logger.error(f"Weekly summary upload failed: {filename}")
            
            return success
            
        except Exception as e:
            logger.error(f"Weekly summary upload error: {e}")
            return False
    
    async def list_uploads(self, prefix: str = "tribal-trust-ledger/", max_keys: int = 100) -> List[Dict[str, Any]]:
        """List recent uploads from S3."""
        if not self.s3_client:
            return []
        
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            uploads = []
            for obj in response.get('Contents', []):
                uploads.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'].isoformat(),
                    'etag': obj['ETag']
                })
            
            # Sort by last modified (newest first)
            uploads.sort(key=lambda x: x['last_modified'], reverse=True)
            
            return uploads
            
        except ClientError as e:
            logger.error(f"Failed to list uploads: {e}")
            return []
        except Exception as e:
            logger.error(f"Error listing uploads: {e}")
            return []
    
    async def download_data(self, key: str) -> Optional[Dict[str, Any]]:
        """Download data from S3."""
        if not self.s3_client:
            return None
        
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            data = json.loads(response['Body'].read().decode('utf-8'))
            logger.info(f"Data downloaded from S3: {key}")
            return data
            
        except ClientError as e:
            logger.error(f"Failed to download data: {e}")
            return None
        except Exception as e:
            logger.error(f"Error downloading data: {e}")
            return None
    
    def get_upload_status(self) -> Dict[str, Any]:
        """Get current upload status."""
        return {
            'running': self.running,
            'bucket_name': self.bucket_name,
            'region': self.region,
            'upload_interval': self.upload_interval,
            'last_upload': self.last_upload.isoformat() if self.last_upload else None,
            'upload_count': self.upload_count,
            'failed_uploads': self.failed_uploads,
            'cache_size': len(self.data_cache),
            's3_client_available': self.s3_client is not None
        }
    
    def get_s3_info(self) -> Dict[str, Any]:
        """Get comprehensive S3 information."""
        return {
            'configuration': {
                'bucket_name': self.bucket_name,
                'region': self.region,
                'access_key': self.access_key[:8] + '...' if self.access_key else None,
                'secret_key': '***' if self.secret_key else None,
                'upload_interval': self.upload_interval
            },
            'status': self.get_upload_status(),
            'cache_info': {
                'current_size': len(self.data_cache),
                'max_size': self.max_cache_size,
                'oldest_entry': self.data_cache[0]['upload_timestamp'] if self.data_cache else None,
                'newest_entry': self.data_cache[-1]['upload_timestamp'] if self.data_cache else None
            }
        }
    
    async def test_s3_connection(self) -> Dict[str, Any]:
        """Test S3 connection and return detailed results."""
        if not self.s3_client:
            return {
                'success': False,
                'error': 'S3 client not initialized'
            }
        
        try:
            # Test bucket access
            response = self.s3_client.head_bucket(Bucket=self.bucket_name)
            
            return {
                'success': True,
                'message': f'S3 bucket "{self.bucket_name}" is accessible',
                'bucket_name': self.bucket_name,
                'region': self.region
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            return {
                'success': False,
                'error': f'{error_code}: {error_message}',
                'bucket_name': self.bucket_name,
                'region': self.region
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Unexpected error: {e}',
                'bucket_name': self.bucket_name,
                'region': self.region
            }
    
    def clear_cache(self):
        """Clear the upload cache."""
        cache_size = len(self.data_cache)
        self.data_cache.clear()
        logger.info(f"Upload cache cleared ({cache_size} entries removed)")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if not self.data_cache:
            return {
                'size': 0,
                'oldest_entry': None,
                'newest_entry': None,
                'data_types': {}
            }
        
        # Analyze data types in cache
        data_types = {}
        for entry in self.data_cache:
            entry_type = entry.get('type', 'unknown')
            data_types[entry_type] = data_types.get(entry_type, 0) + 1
        
        return {
            'size': len(self.data_cache),
            'oldest_entry': self.data_cache[0]['upload_timestamp'] if self.data_cache else None,
            'newest_entry': self.data_cache[-1]['upload_timestamp'] if self.data_cache else None,
            'data_types': data_types
        } 