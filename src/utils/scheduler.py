"""
Task Scheduler for Tribal Trust Ledger
Manages all scheduled tasks including data updates, S3 uploads, and system maintenance.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable, Coroutine
from dataclasses import dataclass, asdict

from loguru import logger


@dataclass
class ScheduledTask:
    """Scheduled task data structure."""
    name: str
    function: Callable
    interval: float
    last_run: Optional[datetime]
    next_run: Optional[datetime]
    enabled: bool
    description: str
    task_handle: Optional[asyncio.Task] = None


class TaskScheduler:
    """Manages scheduled tasks for the Tribal Trust Ledger system."""
    
    def __init__(self, components: Dict[str, Any]):
        """
        Initialize the task scheduler.
        
        Args:
            components: Dictionary of system components
        """
        self.components = components
        self.scheduled_tasks: Dict[str, ScheduledTask] = {}
        self.running = False
        
        # Initialize scheduled tasks
        self._initialize_scheduled_tasks()
        
        logger.info("Task Scheduler initialized")
    
    def _initialize_scheduled_tasks(self):
        """Initialize all scheduled tasks."""
        try:
            # Data update tasks
            self._add_task(
                'update_power_reliability',
                self._update_power_reliability,
                60,  # 1 minute
                'Update power reliability data'
            )
            
            self._add_task(
                'update_delivery_trust',
                self._update_delivery_trust,
                300,  # 5 minutes
                'Update delivery trust data'
            )
            
            self._add_task(
                'update_currency_rates',
                self._update_currency_rates,
                300,  # 5 minutes
                'Update currency exchange rates'
            )
            
            self._add_task(
                'update_gps_tags',
                self._update_gps_tags,
                300,  # 5 minutes
                'Update GPS tag locations'
            )
            
            self._add_task(
                'update_telegram_mood',
                self._update_telegram_mood,
                60,  # 1 minute
                'Update Telegram mood data'
            )
            
            # Display update task
            self._add_task(
                'update_display',
                self._update_display,
                60,  # 1 minute
                'Update e-ink display'
            )
            
            # S3 upload task
            self._add_task(
                'upload_to_s3',
                self._upload_to_s3,
                3600,  # 1 hour
                'Upload data to S3 bucket'
            )
            
            # Weekly summary task
            self._add_task(
                'generate_weekly_summary',
                self._generate_weekly_summary,
                604800,  # 1 week
                'Generate and print weekly summary'
            )
            
            # System health check task
            self._add_task(
                'system_health_check',
                self._system_health_check,
                300,  # 5 minutes
                'Check system health and resources'
            )
            
            # Data cleanup task
            self._add_task(
                'cleanup_old_data',
                self._cleanup_old_data,
                86400,  # 1 day
                'Clean up old data and logs'
            )
            
            logger.info(f"Initialized {len(self.scheduled_tasks)} scheduled tasks")
            
        except Exception as e:
            logger.error(f"Failed to initialize scheduled tasks: {e}")
    
    def _add_task(self, name: str, function: Callable, interval: float, description: str):
        """Add a scheduled task."""
        try:
            task = ScheduledTask(
                name=name,
                function=function,
                interval=interval,
                last_run=None,
                next_run=datetime.now() + timedelta(seconds=interval),
                enabled=True,
                description=description
            )
            
            self.scheduled_tasks[name] = task
            logger.debug(f"Added scheduled task: {name} (interval: {interval}s)")
            
        except Exception as e:
            logger.error(f"Failed to add scheduled task {name}: {e}")
    
    def start(self):
        """Start the task scheduler."""
        if self.running:
            logger.warning("Task Scheduler is already running")
            return
        
        logger.info("Starting Task Scheduler...")
        
        self.running = True
        
        # Start all enabled tasks
        for task_name, task in self.scheduled_tasks.items():
            if task.enabled:
                self._start_task(task)
        
        logger.info("Task Scheduler started successfully")
    
    def stop(self):
        """Stop the task scheduler."""
        if not self.running:
            return
        
        logger.info("Stopping Task Scheduler...")
        
        self.running = False
        
        # Cancel all running tasks
        for task_name, task in self.scheduled_tasks.items():
            if task.task_handle and not task.task_handle.done():
                task.task_handle.cancel()
        
        logger.info("Task Scheduler stopped")
    
    def _start_task(self, task: ScheduledTask):
        """Start a specific scheduled task."""
        try:
            if task.task_handle and not task.task_handle.done():
                logger.warning(f"Task {task.name} is already running")
                return
            
            # Create and start task
            task.task_handle = asyncio.create_task(self._task_runner(task))
            logger.debug(f"Started scheduled task: {task.name}")
            
        except Exception as e:
            logger.error(f"Failed to start task {task.name}: {e}")
    
    def _stop_task(self, task: ScheduledTask):
        """Stop a specific scheduled task."""
        try:
            if task.task_handle and not task.task_handle.done():
                task.task_handle.cancel()
                logger.debug(f"Stopped scheduled task: {task.name}")
            
        except Exception as e:
            logger.error(f"Failed to stop task {task.name}: {e}")
    
    async def _task_runner(self, task: ScheduledTask):
        """Main task runner for scheduled tasks."""
        try:
            while self.running and task.enabled:
                try:
                    # Wait until next run time
                    now = datetime.now()
                    if task.next_run and now < task.next_run:
                        wait_seconds = (task.next_run - now).total_seconds()
                        if wait_seconds > 0:
                            await asyncio.sleep(wait_seconds)
                    
                    # Check if still running and enabled
                    if not self.running or not task.enabled:
                        break
                    
                    # Execute task
                    logger.debug(f"Executing scheduled task: {task.name}")
                    start_time = time.time()
                    
                    if asyncio.iscoroutinefunction(task.function):
                        await task.function()
                    else:
                        # Run synchronous function in executor
                        loop = asyncio.get_event_loop()
                        await loop.run_in_executor(None, task.function)
                    
                    execution_time = time.time() - start_time
                    
                    # Update task state
                    task.last_run = datetime.now()
                    task.next_run = datetime.now() + timedelta(seconds=task.interval)
                    
                    logger.debug(f"Completed scheduled task: {task.name} (took {execution_time:.2f}s)")
                    
                except asyncio.CancelledError:
                    logger.debug(f"Task {task.name} was cancelled")
                    break
                except Exception as e:
                    logger.error(f"Error in scheduled task {task.name}: {e}")
                    
                    # Wait before retry (but don't exceed original interval)
                    await asyncio.sleep(min(60, task.interval))
                    
        except Exception as e:
            logger.error(f"Task runner error for {task.name}: {e}")
        finally:
            # Clean up task handle
            task.task_handle = None
    
    # Task implementations
    
    async def _update_power_reliability(self):
        """Update power reliability data."""
        try:
            if 'data_manager' in self.components:
                await self.components['data_manager'].update_data('power_reliability')
                
                # Indicate data update with LED
                if 'led_manager' in self.components:
                    await self.components['led_manager'].indicate_data_update()
                    
        except Exception as e:
            logger.error(f"Failed to update power reliability: {e}")
    
    async def _update_delivery_trust(self):
        """Update delivery trust data."""
        try:
            if 'data_manager' in self.components:
                await self.components['data_manager'].update_data('delivery_trust')
                
                # Indicate data update with LED
                if 'led_manager' in self.components:
                    await self.components['led_manager'].indicate_data_update()
                    
        except Exception as e:
            logger.error(f"Failed to update delivery trust: {e}")
    
    async def _update_currency_rates(self):
        """Update currency exchange rates."""
        try:
            if 'data_manager' in self.components:
                await self.components['data_manager'].update_data('currency_rates')
                
                # Indicate data update with LED
                if 'led_manager' in self.components:
                    await self.components['led_manager'].indicate_data_update()
                    
        except Exception as e:
            logger.error(f"Failed to update currency rates: {e}")
    
    async def _update_gps_tags(self):
        """Update GPS tag locations."""
        try:
            if 'data_manager' in self.components:
                await self.components['data_manager'].update_data('gps_tags')
                
                # Indicate data update with LED
                if 'led_manager' in self.components:
                    await self.components['led_manager'].indicate_data_update()
                    
        except Exception as e:
            logger.error(f"Failed to update GPS tags: {e}")
    
    async def _update_telegram_mood(self):
        """Update Telegram mood data."""
        try:
            if 'data_manager' in self.components:
                await self.components['data_manager'].update_data('telegram_mood')
                
                # Indicate data update with LED
                if 'led_manager' in self.components:
                    await self.components['led_manager'].indicate_data_update()
                    
        except Exception as e:
            logger.error(f"Failed to update Telegram mood: {e}")
    
    async def _update_display(self):
        """Update the e-ink display."""
        try:
            if 'data_manager' in self.components and 'display_manager' in self.components:
                await self.components['display_manager'].update_main_display(
                    self.components['data_manager']
                )
                
        except Exception as e:
            logger.error(f"Failed to update display: {e}")
    
    async def _upload_to_s3(self):
        """Upload data to S3 bucket."""
        try:
            if 'data_manager' in self.components and 's3_manager' in self.components:
                # Get current data
                data = self.components['data_manager'].export_data_for_s3()
                
                # Add to S3 upload cache
                await self.components['s3_manager'].add_data_for_upload(data)
                
                logger.info("Data added to S3 upload cache")
                
        except Exception as e:
            logger.error(f"Failed to prepare S3 upload: {e}")
    
    async def _generate_weekly_summary(self):
        """Generate and print weekly summary."""
        try:
            if 'data_manager' in self.components and 'thermal_printer' in self.components:
                # Generate weekly summary data
                summary_data = await self._generate_weekly_summary_data()
                
                # Print weekly summary
                await self.components['thermal_printer'].print_weekly_summary(summary_data)
                
                # Upload weekly summary to S3
                if 's3_manager' in self.components:
                    await self.components['s3_manager'].upload_weekly_summary(summary_data)
                
                logger.info("Weekly summary generated and printed")
                
        except Exception as e:
            logger.error(f"Failed to generate weekly summary: {e}")
    
    async def _generate_weekly_summary_data(self) -> Dict[str, Any]:
        """Generate weekly summary data."""
        try:
            if 'data_manager' not in self.components:
                return {}
            
            data_manager = self.components['data_manager']
            
            # Get current data
            power_data = data_manager.get_power_reliability()
            delivery_data = data_manager.get_delivery_trust()
            currency_data = data_manager.get_currency_rates()
            gps_data = data_manager.get_gps_tags()
            telegram_data = data_manager.get_telegram_mood()
            
            # Generate summary
            summary = {
                'power_reliability': {
                    'average_reliability': power_data.reliability_percentage if power_data else 'N/A',
                    'total_uptime_hours': power_data.uptime_hours if power_data else 'N/A',
                    'total_outages': 0,  # Would track actual outages
                    'last_outage': power_data.last_outage.isoformat() if power_data and power_data.last_outage else 'N/A'
                },
                'delivery_trust': {
                    'overall_score': delivery_data.trust_score if delivery_data else 'N/A',
                    'total_deliveries': delivery_data.total_deliveries if delivery_data else 'N/A',
                    'successful_deliveries': delivery_data.successful_deliveries if delivery_data else 'N/A',
                    'failed_deliveries': delivery_data.failed_deliveries if delivery_data else 'N/A',
                    'last_100_score': delivery_data.last_100_score if delivery_data else 'N/A'
                },
                'currency_rates': {
                    'usd_zar_average': currency_data.usd_zar_rate if currency_data else 'N/A',
                    'usd_zar_range': 'N/A',  # Would calculate from historical data
                    'btc_zar_average': currency_data.btc_zar_rate if currency_data else 'N/A',
                    'btc_zar_range': 'N/A'  # Would calculate from historical data
                },
                'gps_tags': {},
                'telegram_mood': {
                    'top_emojis': telegram_data.emojis[-10:] if telegram_data else []  # Last 10 emojis
                }
            }
            
            # Process GPS data
            for tag_id, tag_data in gps_data.items():
                if hasattr(tag_data, 'latitude') and hasattr(tag_data, 'longitude'):
                    summary['gps_tags'][tag_id] = {
                        'average_latitude': tag_data.latitude,
                        'average_longitude': tag_data.longitude,
                        'update_count': 1,  # Would track actual count
                        'last_seen': tag_data.timestamp.isoformat() if hasattr(tag_data, 'timestamp') else 'N/A'
                    }
            
            return summary
            
        except Exception as e:
            logger.error(f"Failed to generate weekly summary data: {e}")
            return {'error': str(e)}
    
    async def _system_health_check(self):
        """Check system health and resources."""
        try:
            # Check system resources
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Log resource usage
            logger.debug(f"System health - CPU: {cpu_percent}%, Memory: {memory.percent}%, Disk: {disk.percent}%")
            
            # Check component health
            if 'heartbeat_manager' in self.components:
                heartbeat_status = self.components['heartbeat_manager'].get_heartbeat_status()
                if heartbeat_status.get('should_enter_emergency'):
                    logger.warning("Heartbeat manager indicates emergency mode should be activated")
            
            # Check emergency conditions
            if 'emergency_manager' in self.components:
                emergency_status = self.components['emergency_manager'].get_emergency_status()
                if emergency_status.get('emergency_mode'):
                    logger.warning("System is in emergency mode")
                    
        except Exception as e:
            logger.error(f"System health check failed: {e}")
    
    async def _cleanup_old_data(self):
        """Clean up old data and logs."""
        try:
            # This would clean up old log files, temporary data, etc.
            logger.info("Data cleanup task executed")
            
        except Exception as e:
            logger.error(f"Data cleanup failed: {e}")
    
    # Task management methods
    
    def enable_task(self, task_name: str):
        """Enable a scheduled task."""
        if task_name in self.scheduled_tasks:
            task = self.scheduled_tasks[task_name]
            task.enabled = True
            
            if self.running:
                self._start_task(task)
            
            logger.info(f"Enabled scheduled task: {task_name}")
        else:
            logger.warning(f"Task not found: {task_name}")
    
    def disable_task(self, task_name: str):
        """Disable a scheduled task."""
        if task_name in self.scheduled_tasks:
            task = self.scheduled_tasks[task_name]
            task.enabled = False
            
            if self.running:
                self._stop_task(task)
            
            logger.info(f"Disabled scheduled task: {task_name}")
        else:
            logger.warning(f"Task not found: {task_name}")
    
    def get_task_status(self, task_name: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific task."""
        if task_name not in self.scheduled_tasks:
            return None
        
        task = self.scheduled_tasks[task_name]
        
        return {
            'name': task.name,
            'enabled': task.enabled,
            'interval': task.interval,
            'last_run': task.last_run.isoformat() if task.last_run else None,
            'next_run': task.next_run.isoformat() if task.next_run else None,
            'running': task.task_handle is not None and not task.task_handle.done(),
            'description': task.description
        }
    
    def get_all_task_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all tasks."""
        return {
            name: self.get_task_status(name)
            for name in self.scheduled_tasks.keys()
        }
    
    def get_scheduler_info(self) -> Dict[str, Any]:
        """Get comprehensive scheduler information."""
        return {
            'running': self.running,
            'total_tasks': len(self.scheduled_tasks),
            'enabled_tasks': len([t for t in self.scheduled_tasks.values() if t.enabled]),
            'running_tasks': len([t for t in self.scheduled_tasks.values() if t.task_handle and not t.task_handle.done()]),
            'tasks': self.get_all_task_status()
        }
    
    def run_task_now(self, task_name: str):
        """Run a task immediately."""
        if task_name not in self.scheduled_tasks:
            logger.warning(f"Task not found: {task_name}")
            return
        
        task = self.scheduled_tasks[task_name]
        
        if not task.enabled:
            logger.warning(f"Task {task_name} is disabled")
            return
        
        try:
            # Create task to run immediately
            asyncio.create_task(self._execute_task_immediately(task))
            logger.info(f"Task {task_name} scheduled for immediate execution")
            
        except Exception as e:
            logger.error(f"Failed to schedule immediate execution of task {task_name}: {e}")
    
    async def _execute_task_immediately(self, task: ScheduledTask):
        """Execute a task immediately."""
        try:
            logger.info(f"Executing task {task.name} immediately")
            
            if asyncio.iscoroutinefunction(task.function):
                await task.function()
            else:
                # Run synchronous function in executor
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, task.function)
            
            logger.info(f"Task {task.name} completed immediately")
            
        except Exception as e:
            logger.error(f"Immediate execution of task {task.name} failed: {e}")
    
    def modify_task_interval(self, task_name: str, new_interval: float):
        """Modify the interval of a scheduled task."""
        if task_name not in self.scheduled_tasks:
            logger.warning(f"Task not found: {task_name}")
            return
        
        task = self.scheduled_tasks[task_name]
        old_interval = task.interval
        task.interval = new_interval
        
        # Recalculate next run time
        if task.last_run:
            task.next_run = task.last_run + timedelta(seconds=new_interval)
        else:
            task.next_run = datetime.now() + timedelta(seconds=new_interval)
        
        logger.info(f"Modified task {task_name} interval from {old_interval}s to {new_interval}s") 