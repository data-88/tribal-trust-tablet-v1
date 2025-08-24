#!/usr/bin/env python3
"""
Tribal Trust Ledger - Main Application
A real-time e-ink oracle system for monitoring power, delivery trust, and currency rates.
"""

import asyncio
import signal
import sys
import time
from pathlib import Path
from typing import Dict, Any

from loguru import logger
import yaml
from dotenv import load_dotenv

from src.core.config_manager import ConfigManager
from src.core.data_manager import DataManager
from src.core.display_manager import DisplayManager
from src.core.led_manager import LEDManager
from src.core.heartbeat_manager import HeartbeatManager
from src.core.s3_manager import S3Manager
from src.core.thermal_printer import ThermalPrinter
from src.core.emergency_manager import EmergencyManager
from src.utils.scheduler import TaskScheduler


class TribalTrustLedger:
    """Main application class for the Tribal Trust Ledger Oracle."""
    
    def __init__(self):
        """Initialize the Tribal Trust Ledger system."""
        self.running = False
        self.config = None
        self.components = {}
        
        # Load environment variables
        load_dotenv()
        
        # Setup logging
        self._setup_logging()
        
        logger.info("Initializing Tribal Trust Ledger Oracle...")
        
        try:
            # Initialize configuration
            self.config = ConfigManager()
            
            # Initialize core components
            self._initialize_components()
            
            # Initialize task scheduler
            self.scheduler = TaskScheduler(self.components)
            
            logger.info("Tribal Trust Ledger Oracle initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Tribal Trust Ledger: {e}")
            self._emergency_shutdown()
    
    def _setup_logging(self):
        """Setup logging configuration."""
        logger.remove()
        logger.add(
            sys.stderr,
            level="INFO",
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
        )
        logger.add(
            "/var/log/tribal_trust_ledger.log",
            rotation="10 MB",
            retention="5 days",
            level="DEBUG",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
        )
    
    def _initialize_components(self):
        """Initialize all system components."""
        try:
            # Core managers
            self.components['data_manager'] = DataManager(self.config)
            self.components['display_manager'] = DisplayManager(self.config)
            self.components['led_manager'] = LEDManager(self.config)
            self.components['heartbeat_manager'] = HeartbeatManager(self.config)
            self.components['s3_manager'] = S3Manager(self.config)
            self.components['thermal_printer'] = ThermalPrinter(self.config)
            self.components['emergency_manager'] = EmergencyManager(self.config)
            
            logger.info("All components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            raise
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down gracefully...")
            self.shutdown()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def _emergency_shutdown(self):
        """Emergency shutdown when initialization fails."""
        logger.critical("EMERGENCY SHUTDOWN - System initialization failed")
        
        try:
            # Try to display emergency message
            if 'display_manager' in self.components:
                self.components['display_manager'].show_emergency_screen("SYSTEM FAILURE")
            
            # Flash error LED
            if 'led_manager' in self.components:
                self.components['led_manager'].flash_error()
                
        except Exception as e:
            logger.error(f"Emergency shutdown display failed: {e}")
        
        sys.exit(1)
    
    async def start(self):
        """Start the Tribal Trust Ledger system."""
        if self.running:
            logger.warning("System is already running")
            return
        
        logger.info("Starting Tribal Trust Ledger Oracle...")
        
        try:
            # Setup signal handlers
            self._setup_signal_handlers()
            
            # Start all components
            await self._start_components()
            
            # Start scheduled tasks
            self.scheduler.start()
            
            self.running = True
            logger.info("Tribal Trust Ledger Oracle started successfully")
            
            # Main event loop
            while self.running:
                await asyncio.sleep(1)
                
                # Check emergency conditions
                if self.components['emergency_manager'].should_enter_emergency_mode():
                    logger.warning("Entering emergency mode")
                    await self._enter_emergency_mode()
                    break
                    
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            await self.shutdown()
    
    async def _start_components(self):
        """Start all system components."""
        for name, component in self.components.items():
            try:
                if hasattr(component, 'start'):
                    await component.start()
                logger.info(f"Component {name} started")
            except Exception as e:
                logger.error(f"Failed to start component {name}: {e}")
                raise
    
    async def _enter_emergency_mode(self):
        """Enter emergency mode when system is compromised."""
        logger.warning("Entering emergency mode - showing last known good data")
        
        try:
            # Stop all normal operations
            self.scheduler.stop()
            
            # Show last known good screen
            await self.components['display_manager'].show_last_known_good()
            
            # Flash error LED
            self.components['led_manager'].flash_error()
            
            # Keep emergency display active
            while True:
                await asyncio.sleep(60)
                
        except Exception as e:
            logger.error(f"Emergency mode error: {e}")
            await self.shutdown()
    
    async def shutdown(self):
        """Shutdown the Tribal Trust Ledger system gracefully."""
        if not self.running:
            return
        
        logger.info("Shutting down Tribal Trust Ledger Oracle...")
        self.running = False
        
        try:
            # Stop scheduler
            if hasattr(self, 'scheduler'):
                self.scheduler.stop()
            
            # Shutdown components
            for name, component in self.components.items():
                try:
                    if hasattr(component, 'shutdown'):
                        await component.shutdown()
                    logger.info(f"Component {name} shut down")
                except Exception as e:
                    logger.error(f"Error shutting down component {name}: {e}")
            
            logger.info("Tribal Trust Ledger Oracle shut down successfully")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
        
        finally:
            # Ensure clean exit
            sys.exit(0)


async def main():
    """Main entry point for the Tribal Trust Ledger application."""
    ledger = TribalTrustLedger()
    
    try:
        await ledger.start()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        await ledger.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logger.critical(f"Fatal error: {e}")
        sys.exit(1) 