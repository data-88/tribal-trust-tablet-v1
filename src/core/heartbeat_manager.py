"""
Heartbeat Manager for Tribal Trust Ledger
Manages heartbeat communication with external server and tracks system health.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import json

import aiohttp
from loguru import logger

from src.core.config_manager import ConfigManager


class HeartbeatManager:
    """Manages heartbeat communication and system health monitoring."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize the heartbeat manager.
        
        Args:
            config: Configuration manager instance
        """
        self.config = config
        self.heartbeat_config = config.get_section('heartbeat', {})
        
        # Heartbeat configuration
        self.server_url = self.heartbeat_config.get('server_url')
        self.interval = self.heartbeat_config.get('interval', 300)  # 5 minutes
        self.timeout = self.heartbeat_config.get('timeout', 30)
        self.max_failures = self.heartbeat_config.get('max_failures', 576)  # 48 hours worth
        
        # Heartbeat state
        self.last_successful_heartbeat = None
        self.last_heartbeat_attempt = None
        self.consecutive_failures = 0
        self.total_heartbeats = 0
        self.total_failures = 0
        
        # Heartbeat task
        self.heartbeat_task = None
        self.running = False
        
        # Health metrics
        self.health_metrics = {
            'system_uptime': 0,
            'last_heartbeat': None,
            'heartbeat_success_rate': 100.0,
            'consecutive_failures': 0,
            'total_heartbeats': 0,
            'total_failures': 0
        }
        
        logger.info("Heartbeat Manager initialized")
    
    async def start(self):
        """Start the heartbeat manager."""
        if self.running:
            logger.warning("Heartbeat Manager is already running")
            return
        
        if not self.server_url:
            logger.warning("No heartbeat server URL configured, heartbeat manager will not start")
            return
        
        logger.info("Starting Heartbeat Manager...")
        
        self.running = True
        self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        
        logger.info("Heartbeat Manager started successfully")
    
    async def shutdown(self):
        """Shutdown the heartbeat manager."""
        if not self.running:
            return
        
        logger.info("Shutting down Heartbeat Manager...")
        
        self.running = False
        
        if self.heartbeat_task and not self.heartbeat_task.done():
            self.heartbeat_task.cancel()
            try:
                await self.heartbeat_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Heartbeat Manager shut down successfully")
    
    async def _heartbeat_loop(self):
        """Main heartbeat loop."""
        try:
            while self.running:
                await self._send_heartbeat()
                
                # Wait for next heartbeat interval
                await asyncio.sleep(self.interval)
                
        except asyncio.CancelledError:
            logger.info("Heartbeat loop cancelled")
            raise
        except Exception as e:
            logger.error(f"Heartbeat loop error: {e}")
            self.running = False
    
    async def _send_heartbeat(self):
        """Send heartbeat to the server."""
        self.last_heartbeat_attempt = datetime.now()
        
        try:
            # Prepare heartbeat data
            heartbeat_data = await self._prepare_heartbeat_data()
            
            # Send heartbeat
            success = await self._send_heartbeat_request(heartbeat_data)
            
            if success:
                await self._handle_successful_heartbeat()
            else:
                await self._handle_failed_heartbeat()
                
        except Exception as e:
            logger.error(f"Heartbeat error: {e}")
            await self._handle_failed_heartbeat()
    
    async def _prepare_heartbeat_data(self) -> Dict[str, Any]:
        """Prepare heartbeat data payload."""
        try:
            import psutil
            
            # System metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Network metrics
            network = psutil.net_io_counters()
            
            heartbeat_data = {
                'timestamp': datetime.now().isoformat(),
                'system_id': self._get_system_id(),
                'system_metrics': {
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'disk_percent': disk.percent,
                    'network_bytes_sent': network.bytes_sent,
                    'network_bytes_recv': network.bytes_recv
                },
                'heartbeat_metrics': {
                    'consecutive_failures': self.consecutive_failures,
                    'total_heartbeats': self.total_heartbeats,
                    'total_failures': self.total_failures,
                    'success_rate': self._calculate_success_rate()
                },
                'version': '1.0.0',
                'status': 'healthy' if self.consecutive_failures == 0 else 'degraded'
            }
            
            return heartbeat_data
            
        except Exception as e:
            logger.error(f"Failed to prepare heartbeat data: {e}")
            # Return minimal heartbeat data
            return {
                'timestamp': datetime.now().isoformat(),
                'system_id': self._get_system_id(),
                'status': 'error',
                'error': str(e)
            }
    
    def _get_system_id(self) -> str:
        """Get unique system identifier."""
        try:
            import platform
            import uuid
            
            # Try to get MAC address for unique identification
            mac = uuid.getnode()
            system_info = f"{platform.system()}-{platform.machine()}-{mac}"
            return system_info
            
        except Exception as e:
            logger.error(f"Failed to get system ID: {e}")
            return "unknown-system"
    
    def _calculate_success_rate(self) -> float:
        """Calculate heartbeat success rate."""
        if self.total_heartbeats == 0:
            return 100.0
        
        success_rate = ((self.total_heartbeats - self.total_failures) / self.total_heartbeats) * 100
        return round(success_rate, 2)
    
    async def _send_heartbeat_request(self, heartbeat_data: Dict[str, Any]) -> bool:
        """Send heartbeat request to server."""
        try:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    self.server_url,
                    json=heartbeat_data,
                    headers={'Content-Type': 'application/json'},
                    ssl=False  # Allow self-signed certificates
                ) as response:
                    
                    if response.status == 200:
                        response_data = await response.json()
                        logger.debug(f"Heartbeat response: {response_data}")
                        return True
                    else:
                        logger.warning(f"Heartbeat failed with status {response.status}")
                        return False
                        
        except asyncio.TimeoutError:
            logger.warning("Heartbeat request timed out")
            return False
        except aiohttp.ClientError as e:
            logger.warning(f"Heartbeat client error: {e}")
            return False
        except Exception as e:
            logger.error(f"Heartbeat request error: {e}")
            return False
    
    async def _handle_successful_heartbeat(self):
        """Handle successful heartbeat."""
        self.last_successful_heartbeat = datetime.now()
        self.consecutive_failures = 0
        self.total_heartbeats += 1
        
        # Update health metrics
        self.health_metrics.update({
            'last_heartbeat': self.last_successful_heartbeat.isoformat(),
            'heartbeat_success_rate': self._calculate_success_rate(),
            'consecutive_failures': self.consecutive_failures,
            'total_heartbeats': self.total_heartbeats
        })
        
        logger.debug("Heartbeat successful")
    
    async def _handle_failed_heartbeat(self):
        """Handle failed heartbeat."""
        self.consecutive_failures += 1
        self.total_failures += 1
        
        # Update health metrics
        self.health_metrics.update({
            'heartbeat_success_rate': self._calculate_success_rate(),
            'consecutive_failures': self.consecutive_failures,
            'total_failures': self.total_failures
        })
        
        logger.warning(f"Heartbeat failed (consecutive failures: {self.consecutive_failures})")
        
        # Check if we should enter emergency mode
        if self.consecutive_failures >= self.max_failures:
            logger.critical(f"Maximum consecutive heartbeat failures reached ({self.consecutive_failures})")
    
    async def send_immediate_heartbeat(self) -> bool:
        """Send an immediate heartbeat (for testing or emergency situations)."""
        try:
            heartbeat_data = await self._prepare_heartbeat_data()
            success = await self._send_heartbeat_request(heartbeat_data)
            
            if success:
                await self._handle_successful_heartbeat()
            else:
                await self._handle_failed_heartbeat()
            
            return success
            
        except Exception as e:
            logger.error(f"Immediate heartbeat failed: {e}")
            await self._handle_failed_heartbeat()
            return False
    
    def should_enter_emergency_mode(self) -> bool:
        """Check if system should enter emergency mode due to heartbeat failures."""
        return self.consecutive_failures >= self.max_failures
    
    def get_heartbeat_status(self) -> Dict[str, Any]:
        """Get current heartbeat status."""
        return {
            'running': self.running,
            'server_url': self.server_url,
            'interval': self.interval,
            'last_successful': self.last_successful_heartbeat.isoformat() if self.last_successful_heartbeat else None,
            'last_attempt': self.last_heartbeat_attempt.isoformat() if self.last_heartbeat_attempt else None,
            'consecutive_failures': self.consecutive_failures,
            'total_heartbeats': self.total_heartbeats,
            'total_failures': self.total_failures,
            'success_rate': self._calculate_success_rate(),
            'max_failures': self.max_failures,
            'should_enter_emergency': self.should_enter_emergency_mode()
        }
    
    def get_health_metrics(self) -> Dict[str, Any]:
        """Get system health metrics."""
        try:
            import psutil
            
            # Update system metrics
            self.health_metrics['system_uptime'] = time.time() - psutil.boot_time()
            
        except Exception as e:
            logger.error(f"Failed to update system metrics: {e}")
        
        return self.health_metrics.copy()
    
    def get_heartbeat_info(self) -> Dict[str, Any]:
        """Get comprehensive heartbeat information."""
        return {
            'configuration': {
                'server_url': self.server_url,
                'interval': self.interval,
                'timeout': self.timeout,
                'max_failures': self.max_failures
            },
            'status': self.get_heartbeat_status(),
            'health': self.get_health_metrics()
        }
    
    async def test_heartbeat_connection(self) -> Dict[str, Any]:
        """Test heartbeat connection and return detailed results."""
        if not self.server_url:
            return {
                'success': False,
                'error': 'No heartbeat server configured'
            }
        
        try:
            # Test connection
            timeout = aiohttp.ClientTimeout(total=10)
            
            async with aiohttp.ClientSession(timeout=timeout) as session:
                # Test basic connectivity
                async with session.get(self.server_url, ssl=False) as response:
                    if response.status == 200:
                        return {
                            'success': True,
                            'message': 'Heartbeat server is reachable',
                            'status_code': response.status,
                            'response_time': 'N/A'  # Could add timing measurement
                        }
                    else:
                        return {
                            'success': False,
                            'error': f'Server returned status {response.status}',
                            'status_code': response.status
                        }
                        
        except asyncio.TimeoutError:
            return {
                'success': False,
                'error': 'Connection timeout'
            }
        except aiohttp.ClientError as e:
            return {
                'success': False,
                'error': f'Client error: {e}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Unexpected error: {e}'
            }
    
    def reset_heartbeat_counters(self):
        """Reset heartbeat failure counters (for testing or manual recovery)."""
        logger.info("Resetting heartbeat counters")
        self.consecutive_failures = 0
        self.total_failures = 0
        self.total_heartbeats = 0
        
        # Update health metrics
        self.health_metrics.update({
            'heartbeat_success_rate': 100.0,
            'consecutive_failures': 0,
            'total_heartbeats': 0,
            'total_failures': 0
        }) 