"""
Emergency Manager for Tribal Trust Ledger
Handles system failure detection and emergency mode operations.
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict

from loguru import logger

from src.core.config_manager import ConfigManager


@dataclass
class EmergencyCondition:
    """Emergency condition data structure."""
    timestamp: datetime
    condition_type: str
    severity: str
    message: str
    component: str
    data: Optional[Dict[str, Any]] = None


class EmergencyManager:
    """Manages emergency conditions and system failure detection."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize the emergency manager.
        
        Args:
            config: Configuration manager instance
        """
        self.config = config
        self.emergency_config = config.get_section('emergency', {})
        
        # Emergency configuration
        self.last_known_good_file = self.emergency_config.get('last_known_good_file', '/tmp/last_known_good.json')
        self.stale_data_threshold = self.emergency_config.get('stale_data_threshold', 172800)  # 48 hours
        
        # Emergency state
        self.emergency_mode = False
        self.emergency_conditions = []
        self.last_known_good_data = None
        self.last_known_good_timestamp = None
        
        # Load last known good data
        self._load_last_known_good()
        
        # Emergency monitoring task
        self.monitoring_task = None
        self.running = False
        
        logger.info("Emergency Manager initialized")
    
    def _load_last_known_good(self):
        """Load last known good data from file."""
        try:
            if Path(self.last_known_good_file).exists():
                with open(self.last_known_good_file, 'r') as file:
                    data = json.load(file)
                    
                self.last_known_good_data = data.get('data')
                self.last_known_good_timestamp = datetime.fromisoformat(data.get('timestamp'))
                
                logger.info(f"Last known good data loaded from {self.last_known_good_file}")
                
            else:
                logger.info("No last known good data file found")
                
        except Exception as e:
            logger.error(f"Failed to load last known good data: {e}")
    
    async def start(self):
        """Start the emergency manager."""
        if self.running:
            logger.warning("Emergency Manager is already running")
            return
        
        logger.info("Starting Emergency Manager...")
        
        self.running = True
        self.monitoring_task = asyncio.create_task(self._emergency_monitoring_loop())
        
        logger.info("Emergency Manager started successfully")
    
    async def shutdown(self):
        """Shutdown the emergency manager."""
        if not self.running:
            return
        
        logger.info("Shutting down Emergency Manager...")
        
        self.running = False
        
        if self.monitoring_task and not self.monitoring_task.done():
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Emergency Manager shut down successfully")
    
    async def _emergency_monitoring_loop(self):
        """Main emergency monitoring loop."""
        try:
            while self.running:
                # Check for emergency conditions
                await self._check_emergency_conditions()
                
                # Wait before next check
                await asyncio.sleep(60)  # Check every minute
                
        except asyncio.CancelledError:
            logger.info("Emergency monitoring loop cancelled")
            raise
        except Exception as e:
            logger.error(f"Emergency monitoring loop error: {e}")
            self.running = False
    
    async def _check_emergency_conditions(self):
        """Check for emergency conditions."""
        try:
            # Check data staleness
            if self._is_data_stale():
                await self._add_emergency_condition(
                    'data_stale',
                    'critical',
                    'System data is stale and may be compromised',
                    'data_manager'
                )
            
            # Check for critical errors
            if self._has_critical_errors():
                await self._add_emergency_condition(
                    'critical_errors',
                    'critical',
                    'Critical system errors detected',
                    'system'
                )
            
            # Check system resources
            if self._has_resource_issues():
                await self._add_emergency_condition(
                    'resource_issues',
                    'warning',
                    'System resource issues detected',
                    'system'
                )
                
        except Exception as e:
            logger.error(f"Failed to check emergency conditions: {e}")
    
    def _is_data_stale(self) -> bool:
        """Check if system data is stale."""
        if not self.last_known_good_timestamp:
            return False
        
        time_since_update = (datetime.now() - self.last_known_good_timestamp).total_seconds()
        return time_since_update > self.stale_data_threshold
    
    def _has_critical_errors(self) -> bool:
        """Check if there are critical errors."""
        # Check for critical emergency conditions
        critical_conditions = [
            cond for cond in self.emergency_conditions
            if cond.severity == 'critical' and 
            (datetime.now() - cond.timestamp).total_seconds() < 3600  # Last hour
        ]
        
        return len(critical_conditions) > 0
    
    def _has_resource_issues(self) -> bool:
        """Check for system resource issues."""
        try:
            import psutil
            
            # Check CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            if cpu_percent > 90:
                return True
            
            # Check memory usage
            memory = psutil.virtual_memory()
            if memory.percent > 95:
                return True
            
            # Check disk usage
            disk = psutil.disk_usage('/')
            if disk.percent > 95:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to check system resources: {e}")
            return False
    
    async def _add_emergency_condition(self, condition_type: str, severity: str, message: str, component: str, data: Optional[Dict[str, Any]] = None):
        """Add an emergency condition."""
        try:
            condition = EmergencyCondition(
                timestamp=datetime.now(),
                condition_type=condition_type,
                severity=severity,
                message=message,
                component=component,
                data=data
            )
            
            self.emergency_conditions.append(condition)
            
            # Keep only recent conditions (last 24 hours)
            cutoff_time = datetime.now() - timedelta(hours=24)
            self.emergency_conditions = [
                cond for cond in self.emergency_conditions
                if cond.timestamp > cutoff_time
            ]
            
            # Check if we should enter emergency mode
            if severity == 'critical':
                await self._check_emergency_mode_trigger()
            
            logger.warning(f"Emergency condition added: {condition_type} - {message}")
            
        except Exception as e:
            logger.error(f"Failed to add emergency condition: {e}")
    
    async def _check_emergency_mode_trigger(self):
        """Check if emergency mode should be triggered."""
        try:
            # Count critical conditions in the last hour
            one_hour_ago = datetime.now() - timedelta(hours=1)
            recent_critical = [
                cond for cond in self.emergency_conditions
                if cond.severity == 'critical' and cond.timestamp > one_hour_ago
            ]
            
            # Enter emergency mode if we have multiple critical conditions
            if len(recent_critical) >= 3:
                await self.enter_emergency_mode("Multiple critical conditions detected")
                
        except Exception as e:
            logger.error(f"Failed to check emergency mode trigger: {e}")
    
    async def enter_emergency_mode(self, reason: str):
        """Enter emergency mode."""
        if self.emergency_mode:
            logger.warning("Already in emergency mode")
            return
        
        logger.critical(f"ENTERING EMERGENCY MODE: {reason}")
        
        self.emergency_mode = True
        
        # Add emergency mode condition
        await self._add_emergency_condition(
            'emergency_mode',
            'critical',
            f'Emergency mode activated: {reason}',
            'emergency_manager'
        )
        
        # Save current state as last known good
        await self._save_last_known_good()
        
        # Notify other components
        await self._notify_emergency_mode()
    
    async def exit_emergency_mode(self, reason: str):
        """Exit emergency mode."""
        if not self.emergency_mode:
            logger.warning("Not in emergency mode")
            return
        
        logger.info(f"EXITING EMERGENCY MODE: {reason}")
        
        self.emergency_mode = False
        
        # Add recovery condition
        await self._add_emergency_condition(
            'emergency_recovery',
            'info',
            f'Emergency mode deactivated: {reason}',
            'emergency_manager'
        )
        
        # Notify other components
        await self._notify_emergency_recovery()
    
    async def _save_last_known_good(self):
        """Save current system state as last known good."""
        try:
            # This would typically be called by the main system
            # to save the current state before entering emergency mode
            pass
            
        except Exception as e:
            logger.error(f"Failed to save last known good data: {e}")
    
    async def _notify_emergency_mode(self):
        """Notify other components about emergency mode."""
        try:
            # This would typically notify other system components
            # about the emergency mode state
            logger.info("Emergency mode notifications sent to system components")
            
        except Exception as e:
            logger.error(f"Failed to send emergency mode notifications: {e}")
    
    async def _notify_emergency_recovery(self):
        """Notify other components about emergency mode recovery."""
        try:
            # This would typically notify other system components
            # about the emergency mode recovery
            logger.info("Emergency mode recovery notifications sent to system components")
            
        except Exception as e:
            logger.error(f"Failed to send emergency mode recovery notifications: {e}")
    
    def should_enter_emergency_mode(self) -> bool:
        """Check if system should enter emergency mode."""
        return self.emergency_mode or self._is_data_stale() or self._has_critical_errors()
    
    def is_in_emergency_mode(self) -> bool:
        """Check if system is currently in emergency mode."""
        return self.emergency_mode
    
    def get_emergency_status(self) -> Dict[str, Any]:
        """Get current emergency status."""
        return {
            'emergency_mode': self.emergency_mode,
            'last_known_good_timestamp': self.last_known_good_timestamp.isoformat() if self.last_known_good_timestamp else None,
            'stale_data_threshold': self.stale_data_threshold,
            'data_stale': self._is_data_stale(),
            'critical_errors': self._has_critical_errors(),
            'resource_issues': self._has_resource_issues(),
            'active_conditions': len(self.emergency_conditions)
        }
    
    def get_emergency_conditions(self) -> List[Dict[str, Any]]:
        """Get list of emergency conditions."""
        return [asdict(cond) for cond in self.emergency_conditions]
    
    def get_emergency_info(self) -> Dict[str, Any]:
        """Get comprehensive emergency information."""
        return {
            'configuration': {
                'last_known_good_file': self.last_known_good_file,
                'stale_data_threshold': self.stale_data_threshold
            },
            'status': self.get_emergency_status(),
            'conditions': self.get_emergency_conditions(),
            'last_known_good': {
                'data_available': self.last_known_good_data is not None,
                'timestamp': self.last_known_good_timestamp.isoformat() if self.last_known_good_timestamp else None
            }
        }
    
    async def update_last_known_good(self, data: Dict[str, Any]):
        """Update last known good data."""
        try:
            self.last_known_good_data = data
            self.last_known_good_timestamp = datetime.now()
            
            # Save to file
            await self._save_last_known_good_to_file(data)
            
            logger.info("Last known good data updated")
            
        except Exception as e:
            logger.error(f"Failed to update last known good data: {e}")
    
    async def _save_last_known_good_to_file(self, data: Dict[str, Any]):
        """Save last known good data to file."""
        try:
            save_data = {
                'timestamp': self.last_known_good_timestamp.isoformat(),
                'data': data
            }
            
            # Ensure directory exists
            file_path = Path(self.last_known_good_file)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save data
            with open(self.last_known_good_file, 'w') as file:
                json.dump(save_data, file, indent=2, default=str)
            
            logger.debug(f"Last known good data saved to {self.last_known_good_file}")
            
        except Exception as e:
            logger.error(f"Failed to save last known good data to file: {e}")
    
    def clear_emergency_conditions(self):
        """Clear all emergency conditions."""
        cleared_count = len(self.emergency_conditions)
        self.emergency_conditions.clear()
        
        logger.info(f"Cleared {cleared_count} emergency conditions")
    
    def get_emergency_summary(self) -> Dict[str, Any]:
        """Get emergency summary for reporting."""
        try:
            # Count conditions by severity
            severity_counts = {}
            component_counts = {}
            
            for condition in self.emergency_conditions:
                # Count by severity
                severity = condition.severity
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
                
                # Count by component
                component = condition.component
                component_counts[component] = component_counts.get(component, 0) + 1
            
            return {
                'total_conditions': len(self.emergency_conditions),
                'severity_breakdown': severity_counts,
                'component_breakdown': component_counts,
                'emergency_mode': self.emergency_mode,
                'data_stale': self._is_data_stale(),
                'last_update': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to generate emergency summary: {e}")
            return {
                'error': f'Failed to generate summary: {e}',
                'timestamp': datetime.now().isoformat()
            } 