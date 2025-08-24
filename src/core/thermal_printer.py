"""
Thermal Printer Manager for Tribal Trust Ledger
Handles printing weekly summaries and reports on thermal printer.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import json

import serial
from loguru import logger

from src.core.config_manager import ConfigManager


class ThermalPrinter:
    """Manages thermal printer operations for the Tribal Trust Ledger."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize the thermal printer manager.
        
        Args:
            config: Configuration manager instance
        """
        self.config = config
        self.printer_config = config.get_section('hardware').get('thermal_printer', {})
        
        # Printer configuration
        self.port = self.printer_config.get('port', '/dev/ttyUSB0')
        self.baudrate = self.printer_config.get('baudrate', 9600)
        self.timeout = self.printer_config.get('timeout', 1)
        
        # Serial connection
        self.serial_conn = None
        self._initialize_printer()
        
        # Printer state
        self.connected = False
        self.last_print = None
        self.print_count = 0
        self.error_count = 0
        
        # Print queue
        self.print_queue = asyncio.Queue()
        self.print_task = None
        self.running = False
        
        logger.info("Thermal Printer Manager initialized")
    
    def _initialize_printer(self):
        """Initialize the thermal printer connection."""
        try:
            # Try to open serial connection
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout
            )
            
            # Test connection
            if self._test_printer_connection():
                self.connected = True
                logger.info(f"Thermal printer connected on {self.port}")
            else:
                self.connected = False
                logger.warning("Thermal printer connection test failed")
                
        except serial.SerialException as e:
            logger.warning(f"Failed to connect to thermal printer on {self.port}: {e}")
            self.connected = False
        except Exception as e:
            logger.error(f"Failed to initialize thermal printer: {e}")
            self.connected = False
    
    def _test_printer_connection(self) -> bool:
        """Test printer connection."""
        if not self.serial_conn:
            return False
        
        try:
            # Send status query command (ESC v)
            self.serial_conn.write(b'\x1Bv')
            response = self.serial_conn.read(1)
            
            # Check if we got a response
            return len(response) > 0
            
        except Exception as e:
            logger.error(f"Printer connection test failed: {e}")
            return False
    
    async def start(self):
        """Start the thermal printer manager."""
        if self.running:
            logger.warning("Thermal Printer Manager is already running")
            return
        
        if not self.connected:
            logger.warning("Thermal printer not connected, manager will not start")
            return
        
        logger.info("Starting Thermal Printer Manager...")
        
        self.running = True
        self.print_task = asyncio.create_task(self._print_loop())
        
        logger.info("Thermal Printer Manager started successfully")
    
    async def shutdown(self):
        """Shutdown the thermal printer manager."""
        if not self.running:
            return
        
        logger.info("Shutting down Thermal Printer Manager...")
        
        self.running = False
        
        if self.print_task and not self.print_task.done():
            self.print_task.cancel()
            try:
                await self.print_task
            except asyncio.CancelledError:
                pass
        
        # Close serial connection
        if self.serial_conn:
            try:
                self.serial_conn.close()
                logger.info("Serial connection closed")
            except Exception as e:
                logger.error(f"Failed to close serial connection: {e}")
        
        logger.info("Thermal Printer Manager shut down successfully")
    
    async def _print_loop(self):
        """Main print loop."""
        try:
            while self.running:
                try:
                    # Wait for print job
                    print_job = await asyncio.wait_for(
                        self.print_queue.get(), 
                        timeout=1.0
                    )
                    
                    # Process print job
                    await self._process_print_job(print_job)
                    
                    # Mark task as done
                    self.print_queue.task_done()
                    
                except asyncio.TimeoutError:
                    # No print jobs, continue
                    continue
                    
        except asyncio.CancelledError:
            logger.info("Print loop cancelled")
            raise
        except Exception as e:
            logger.error(f"Print loop error: {e}")
            self.running = False
    
    async def _process_print_job(self, print_job: Dict[str, Any]):
        """Process a print job."""
        try:
            job_type = print_job.get('type', 'unknown')
            
            if job_type == 'weekly_summary':
                await self._print_weekly_summary(print_job.get('data', {}))
            elif job_type == 'status_report':
                await self._print_status_report(print_job.get('data', {}))
            elif job_type == 'error_report':
                await self._print_error_report(print_job.get('data', {}))
            else:
                logger.warning(f"Unknown print job type: {job_type}")
                
        except Exception as e:
            logger.error(f"Failed to process print job: {e}")
            self.error_count += 1
    
    async def print_weekly_summary(self, summary_data: Dict[str, Any]):
        """Print weekly summary report."""
        if not self.connected:
            logger.warning("Printer not connected, cannot print weekly summary")
            return
        
        try:
            # Add to print queue
            await self.print_queue.put({
                'type': 'weekly_summary',
                'data': summary_data,
                'timestamp': datetime.now().isoformat()
            })
            
            logger.info("Weekly summary added to print queue")
            
        except Exception as e:
            logger.error(f"Failed to queue weekly summary: {e}")
    
    async def _print_weekly_summary(self, summary_data: Dict[str, Any]):
        """Print the weekly summary on thermal printer."""
        try:
            # Prepare print content
            print_content = self._format_weekly_summary(summary_data)
            
            # Send to printer
            await self._send_to_printer(print_content)
            
            # Update stats
            self.last_print = datetime.now()
            self.print_count += 1
            
            logger.info("Weekly summary printed successfully")
            
        except Exception as e:
            logger.error(f"Failed to print weekly summary: {e}")
            self.error_count += 1
    
    def _format_weekly_summary(self, summary_data: Dict[str, Any]) -> str:
        """Format weekly summary for thermal printer."""
        try:
            # Get current date
            now = datetime.now()
            week_start = now - timedelta(days=now.weekday())
            week_end = week_start + timedelta(days=6)
            
            # Format header
            header = (
                f"{'='*32}\n"
                f"TRIBAL TRUST LEDGER\n"
                f"Weekly Summary Report\n"
                f"{'='*32}\n"
                f"Period: {week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}\n"
                f"Generated: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"{'='*32}\n\n"
            )
            
            # Format power reliability section
            power_section = self._format_power_section(summary_data.get('power_reliability', {}))
            
            # Format delivery trust section
            delivery_section = self._format_delivery_section(summary_data.get('delivery_trust', {}))
            
            # Format currency rates section
            currency_section = self._format_currency_section(summary_data.get('currency_rates', {}))
            
            # Format GPS data section
            gps_section = self._format_gps_section(summary_data.get('gps_tags', {}))
            
            # Format emoji usage section
            emoji_section = self._format_emoji_section(summary_data.get('telegram_mood', {}))
            
            # Format footer
            footer = (
                f"\n{'='*32}\n"
                f"End of Report\n"
                f"Tribal Trust Ledger Oracle\n"
                f"{'='*32}\n\n\n\n\n"  # Extra newlines for paper feed
            )
            
            # Combine all sections
            full_report = (
                header +
                power_section +
                delivery_section +
                currency_section +
                gps_section +
                emoji_section +
                footer
            )
            
            return full_report
            
        except Exception as e:
            logger.error(f"Failed to format weekly summary: {e}")
            return f"Error formatting report: {e}\n\n\n\n\n"
    
    def _format_power_section(self, power_data: Dict[str, Any]) -> str:
        """Format power reliability section."""
        try:
            if not power_data:
                return "Power Reliability: No data available\n\n"
            
            section = (
                f"POWER RELIABILITY\n"
                f"{'-'*20}\n"
                f"Average: {power_data.get('average_reliability', 'N/A')}%\n"
                f"Uptime: {power_data.get('total_uptime_hours', 'N/A')} hours\n"
                f"Outages: {power_data.get('total_outages', 'N/A')}\n"
                f"Last Outage: {power_data.get('last_outage', 'N/A')}\n\n"
            )
            
            return section
            
        except Exception as e:
            logger.error(f"Failed to format power section: {e}")
            return "Power Reliability: Format error\n\n"
    
    def _format_delivery_section(self, delivery_data: Dict[str, Any]) -> str:
        """Format delivery trust section."""
        try:
            if not delivery_data:
                return "Delivery Trust: No data available\n\n"
            
            section = (
                f"DELIVERY TRUST\n"
                f"{'-'*20}\n"
                f"Overall Score: {delivery_data.get('overall_score', 'N/A')}%\n"
                f"Total Deliveries: {delivery_data.get('total_deliveries', 'N/A')}\n"
                f"Successful: {delivery_data.get('successful_deliveries', 'N/A')}\n"
                f"Failed: {delivery_data.get('failed_deliveries', 'N/A')}\n"
                f"Last 100 Score: {delivery_data.get('last_100_score', 'N/A')}%\n\n"
            )
            
            return section
            
        except Exception as e:
            logger.error(f"Failed to format delivery section: {e}")
            return "Delivery Trust: Format error\n\n"
    
    def _format_currency_section(self, currency_data: Dict[str, Any]) -> str:
        """Format currency rates section."""
        try:
            if not currency_data:
                return "Currency Rates: No data available\n\n"
            
            section = (
                f"CURRENCY RATES\n"
                f"{'-'*20}\n"
                f"USD-ZAR Average: {currency_data.get('usd_zar_average', 'N/A')}\n"
                f"USD-ZAR Range: {currency_data.get('usd_zar_range', 'N/A')}\n"
                f"BTC-ZAR Average: {currency_data.get('btc_zar_average', 'N/A')}\n"
                f"BTC-ZAR Range: {currency_data.get('btc_zar_range', 'N/A')}\n\n"
            )
            
            return section
            
        except Exception as e:
            logger.error(f"Failed to format currency section: {e}")
            return "Currency Rates: Format error\n\n"
    
    def _format_gps_section(self, gps_data: Dict[str, Any]) -> str:
        """Format GPS data section."""
        try:
            if not gps_data:
                return "GPS Tracking: No data available\n\n"
            
            section = "GPS TRACKING\n"
            section += "-" * 20 + "\n"
            
            for tag_id, tag_data in gps_data.items():
                if isinstance(tag_data, dict):
                    section += f"{tag_id}:\n"
                    section += f"  Avg Lat: {tag_data.get('average_latitude', 'N/A')}\n"
                    section += f"  Avg Lon: {tag_data.get('average_longitude', 'N/A')}\n"
                    section += f"  Updates: {tag_data.get('update_count', 'N/A')}\n"
                    section += f"  Last Seen: {tag_data.get('last_seen', 'N/A')}\n\n"
            
            return section
            
        except Exception as e:
            logger.error(f"Failed to format GPS section: {e}")
            return "GPS Tracking: Format error\n\n"
    
    def _format_emoji_section(self, emoji_data: Dict[str, Any]) -> str:
        """Format emoji usage section."""
        try:
            if not emoji_data:
                return "Emoji Usage: No data available\n\n"
            
            section = (
                f"EMOJI USAGE (Top 10)\n"
                f"{'-'*20}\n"
            )
            
            # Get top emojis
            top_emojis = emoji_data.get('top_emojis', [])
            
            if top_emojis:
                for i, (emoji, count) in enumerate(top_emojis[:10], 1):
                    section += f"{i:2d}. {emoji}: {count}\n"
            else:
                section += "No emoji data available\n"
            
            section += "\n"
            return section
            
        except Exception as e:
            logger.error(f"Failed to format emoji section: {e}")
            return "Emoji Usage: Format error\n\n"
    
    async def _send_to_printer(self, content: str):
        """Send content to the thermal printer."""
        if not self.serial_conn or not self.connected:
            raise Exception("Printer not connected")
        
        try:
            # Convert content to bytes
            content_bytes = content.encode('utf-8', errors='ignore')
            
            # Send to printer
            self.serial_conn.write(content_bytes)
            
            # Wait for transmission to complete
            self.serial_conn.flush()
            
            # Small delay to ensure printing completes
            await asyncio.sleep(0.5)
            
        except Exception as e:
            logger.error(f"Failed to send to printer: {e}")
            raise
    
    async def print_status_report(self, status_data: Dict[str, Any]):
        """Print system status report."""
        if not self.connected:
            logger.warning("Printer not connected, cannot print status report")
            return
        
        try:
            # Add to print queue
            await self.print_queue.put({
                'type': 'status_report',
                'data': status_data,
                'timestamp': datetime.now().isoformat()
            })
            
            logger.info("Status report added to print queue")
            
        except Exception as e:
            logger.error(f"Failed to queue status report: {e}")
    
    async def _print_status_report(self, status_data: Dict[str, Any]):
        """Print system status report."""
        try:
            # Format status report
            content = self._format_status_report(status_data)
            
            # Send to printer
            await self._send_to_printer(content)
            
            # Update stats
            self.last_print = datetime.now()
            self.print_count += 1
            
            logger.info("Status report printed successfully")
            
        except Exception as e:
            logger.error(f"Failed to print status report: {e}")
            self.error_count += 1
    
    def _format_status_report(self, status_data: Dict[str, Any]) -> str:
        """Format status report for thermal printer."""
        try:
            now = datetime.now()
            
            content = (
                f"{'='*32}\n"
                f"SYSTEM STATUS REPORT\n"
                f"{'='*32}\n"
                f"Generated: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"{'='*32}\n\n"
            )
            
            # Add system status
            if 'system_status' in status_data:
                sys_status = status_data['system_status']
                content += (
                    f"System Status: {sys_status.get('status', 'Unknown')}\n"
                    f"Uptime: {sys_status.get('uptime', 'Unknown')}\n"
                    f"CPU Usage: {sys_status.get('cpu_percent', 'Unknown')}%\n"
                    f"Memory Usage: {sys_status.get('memory_percent', 'Unknown')}%\n\n"
                )
            
            # Add component status
            if 'components' in status_data:
                content += "Component Status:\n"
                content += "-" * 20 + "\n"
                
                for component, status in status_data['components'].items():
                    content += f"{component}: {status}\n"
                
                content += "\n"
            
            # Add footer
            content += (
                f"{'='*32}\n"
                f"End of Status Report\n"
                f"{'='*32}\n\n\n\n\n"
            )
            
            return content
            
        except Exception as e:
            logger.error(f"Failed to format status report: {e}")
            return f"Error formatting status report: {e}\n\n\n\n\n"
    
    async def print_error_report(self, error_data: Dict[str, Any]):
        """Print error report."""
        if not self.connected:
            logger.warning("Printer not connected, cannot print error report")
            return
        
        try:
            # Add to print queue
            await self.print_queue.put({
                'type': 'error_report',
                'data': error_data,
                'timestamp': datetime.now().isoformat()
            })
            
            logger.info("Error report added to print queue")
            
        except Exception as e:
            logger.error(f"Failed to queue error report: {e}")
    
    async def _print_error_report(self, error_data: Dict[str, Any]):
        """Print error report."""
        try:
            # Format error report
            content = self._format_error_report(error_data)
            
            # Send to printer
            await self._send_to_printer(content)
            
            # Update stats
            self.last_print = datetime.now()
            self.print_count += 1
            
            logger.info("Error report printed successfully")
            
        except Exception as e:
            logger.error(f"Failed to print error report: {e}")
            self.error_count += 1
    
    def _format_error_report(self, error_data: Dict[str, Any]) -> str:
        """Format error report for thermal printer."""
        try:
            now = datetime.now()
            
            content = (
                f"{'='*32}\n"
                f"ERROR REPORT\n"
                f"{'='*32}\n"
                f"Generated: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"{'='*32}\n\n"
            )
            
            # Add error details
            if 'errors' in error_data:
                for i, error in enumerate(error_data['errors'], 1):
                    content += f"Error {i}:\n"
                    content += f"  Time: {error.get('timestamp', 'Unknown')}\n"
                    content += f"  Component: {error.get('component', 'Unknown')}\n"
                    content += f"  Message: {error.get('message', 'Unknown')}\n"
                    content += f"  Severity: {error.get('severity', 'Unknown')}\n\n"
            
            # Add footer
            content += (
                f"{'='*32}\n"
                f"End of Error Report\n"
                f"{'='*32}\n\n\n\n\n"
            )
            
            return content
            
        except Exception as e:
            logger.error(f"Failed to format error report: {e}")
            return f"Error formatting error report: {e}\n\n\n\n\n"
    
    def get_printer_status(self) -> Dict[str, Any]:
        """Get current printer status."""
        return {
            'connected': self.connected,
            'port': self.port,
            'baudrate': self.baudrate,
            'last_print': self.last_print.isoformat() if self.last_print else None,
            'print_count': self.print_count,
            'error_count': self.error_count,
            'queue_size': self.print_queue.qsize(),
            'running': self.running
        }
    
    def get_printer_info(self) -> Dict[str, Any]:
        """Get comprehensive printer information."""
        return {
            'configuration': {
                'port': self.port,
                'baudrate': self.baudrate,
                'timeout': self.timeout
            },
            'status': self.get_printer_status(),
            'connection': {
                'serial_available': self.serial_conn is not None,
                'connection_test': self._test_printer_connection() if self.serial_conn else False
            }
        }
    
    async def test_printer(self) -> Dict[str, Any]:
        """Test printer functionality."""
        if not self.connected:
            return {
                'success': False,
                'error': 'Printer not connected'
            }
        
        try:
            # Send test print
            test_content = (
                f"{'='*32}\n"
                f"PRINTER TEST\n"
                f"{'='*32}\n"
                f"Timestamp: {datetime.now().isoformat()}\n"
                f"Status: OK\n"
                f"{'='*32}\n\n\n\n\n"
            )
            
            await self._send_to_printer(test_content)
            
            return {
                'success': True,
                'message': 'Printer test successful',
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Printer test failed: {e}'
            }
    
    def clear_print_queue(self):
        """Clear the print queue."""
        queue_size = self.print_queue.qsize()
        
        # Clear queue
        while not self.print_queue.empty():
            try:
                self.print_queue.get_nowait()
                self.print_queue.task_done()
            except asyncio.QueueEmpty:
                break
        
        logger.info(f"Print queue cleared ({queue_size} jobs removed)")
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """Get print queue statistics."""
        return {
            'queue_size': self.print_queue.qsize(),
            'running': self.running,
            'last_print': self.last_print.isoformat() if self.last_print else None,
            'print_count': self.print_count,
            'error_count': self.error_count
        } 