"""
LED Manager for Tribal Trust Ledger
Controls LED indicators for data updates, errors, and heartbeat status.
"""

import asyncio
import time
from typing import Dict, Any, Optional
from loguru import logger

from src.core.config_manager import ConfigManager


class LEDManager:
    """Manages LED indicators for the Tribal Trust Ledger system."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize the LED manager.
        
        Args:
            config: Configuration manager instance
        """
        self.config = config
        self.led_config = config.get_section('hardware').get('leds', {})
        
        # LED pin assignments
        self.data_update_pin = self.led_config.get('data_update_pin', 18)
        self.error_pin = self.led_config.get('error_pin', 23)
        self.heartbeat_pin = self.led_config.get('heartbeat_pin', 24)
        
        # GPIO interface
        self.gpio = None
        self._initialize_gpio()
        
        # LED states
        self.led_states = {
            'data_update': False,
            'error': False,
            'heartbeat': False
        }
        
        # Blinking tasks
        self.blink_tasks = {}
        
        logger.info("LED Manager initialized")
    
    def _initialize_gpio(self):
        """Initialize GPIO interface for LED control."""
        try:
            import RPi.GPIO as GPIO
            
            # Set GPIO mode
            GPIO.setmode(GPIO.BCM)
            
            # Setup LED pins as outputs
            GPIO.setup(self.data_update_pin, GPIO.OUT)
            GPIO.setup(self.error_pin, GPIO.OUT)
            GPIO.setup(self.heartbeat_pin, GPIO.OUT)
            
            # Initialize LEDs to off state
            GPIO.output(self.data_update_pin, GPIO.LOW)
            GPIO.output(self.error_pin, GPIO.LOW)
            GPIO.output(self.heartbeat_pin, GPIO.LOW)
            
            self.gpio = GPIO
            logger.info("GPIO initialized for LED control")
            
        except ImportError:
            logger.warning("RPi.GPIO not available, using simulation mode")
            self.gpio = None
        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")
            self.gpio = None
    
    async def start(self):
        """Start the LED manager."""
        logger.info("Starting LED Manager...")
        
        # Start heartbeat LED
        await self.start_heartbeat_led()
        
        logger.info("LED Manager started successfully")
    
    async def shutdown(self):
        """Shutdown the LED manager."""
        logger.info("Shutting down LED Manager...")
        
        # Stop all blinking tasks
        for task in self.blink_tasks.values():
            if not task.done():
                task.cancel()
        
        # Turn off all LEDs
        await self.turn_off_all_leds()
        
        # Cleanup GPIO
        if self.gpio:
            try:
                self.gpio.cleanup()
                logger.info("GPIO cleaned up")
            except Exception as e:
                logger.error(f"Failed to cleanup GPIO: {e}")
    
    def _set_led(self, pin: int, state: bool):
        """Set LED state."""
        if not self.gpio:
            # Simulation mode
            logger.debug(f"LED {pin} {'ON' if state else 'OFF'} (simulation)")
            return
        
        try:
            self.gpio.output(pin, self.gpio.HIGH if state else self.gpio.LOW)
        except Exception as e:
            logger.error(f"Failed to set LED {pin}: {e}")
    
    async def turn_on_data_update_led(self):
        """Turn on the data update LED."""
        self._set_led(self.data_update_pin, True)
        self.led_states['data_update'] = True
        logger.debug("Data update LED turned ON")
    
    async def turn_off_data_update_led(self):
        """Turn off the data update LED."""
        self._set_led(self.data_update_pin, False)
        self.led_states['data_update'] = False
        logger.debug("Data update LED turned OFF")
    
    async def turn_on_error_led(self):
        """Turn on the error LED."""
        self._set_led(self.error_pin, True)
        self.led_states['error'] = True
        logger.debug("Error LED turned ON")
    
    async def turn_off_error_led(self):
        """Turn off the error LED."""
        self._set_led(self.error_pin, False)
        self.led_states['error'] = False
        logger.debug("Error LED turned OFF")
    
    async def turn_on_heartbeat_led(self):
        """Turn on the heartbeat LED."""
        self._set_led(self.heartbeat_pin, True)
        self.led_states['heartbeat'] = True
        logger.debug("Heartbeat LED turned ON")
    
    async def turn_off_heartbeat_led(self):
        """Turn off the heartbeat LED."""
        self._set_led(self.heartbeat_pin, False)
        self.led_states['heartbeat'] = False
        logger.debug("Heartbeat LED turned OFF")
    
    async def turn_off_all_leds(self):
        """Turn off all LEDs."""
        await self.turn_off_data_update_led()
        await self.turn_off_error_led()
        await self.turn_off_heartbeat_led()
        logger.debug("All LEDs turned OFF")
    
    async def flash_data_update_led(self, duration: float = 0.5):
        """Flash the data update LED briefly."""
        try:
            await self.turn_on_data_update_led()
            await asyncio.sleep(duration)
            await self.turn_off_data_update_led()
            logger.debug("Data update LED flashed")
        except Exception as e:
            logger.error(f"Failed to flash data update LED: {e}")
    
    async def flash_error_led(self, duration: float = 0.5):
        """Flash the error LED briefly."""
        try:
            await self.turn_on_error_led()
            await asyncio.sleep(duration)
            await self.turn_off_error_led()
            logger.debug("Error LED flashed")
        except Exception as e:
            logger.error(f"Failed to flash error LED: {e}")
    
    async def flash_heartbeat_led(self, duration: float = 0.5):
        """Flash the heartbeat LED briefly."""
        try:
            await self.turn_on_heartbeat_led()
            await asyncio.sleep(duration)
            await self.turn_off_heartbeat_led()
            logger.debug("Heartbeat LED flashed")
        except Exception as e:
            logger.error(f"Failed to flash heartbeat LED: {e}")
    
    async def start_heartbeat_led(self):
        """Start the heartbeat LED blinking pattern."""
        if 'heartbeat' in self.blink_tasks and not self.blink_tasks['heartbeat'].done():
            return
        
        self.blink_tasks['heartbeat'] = asyncio.create_task(self._heartbeat_blink_task())
        logger.info("Heartbeat LED blinking started")
    
    async def stop_heartbeat_led(self):
        """Stop the heartbeat LED blinking."""
        if 'heartbeat' in self.blink_tasks:
            task = self.blink_tasks['heartbeat']
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            logger.info("Heartbeat LED blinking stopped")
    
    async def _heartbeat_blink_task(self):
        """Task for blinking heartbeat LED."""
        try:
            while True:
                await self.turn_on_heartbeat_led()
                await asyncio.sleep(1.0)
                await self.turn_off_heartbeat_led()
                await asyncio.sleep(1.0)
        except asyncio.CancelledError:
            # Task was cancelled, clean up
            await self.turn_off_heartbeat_led()
            raise
        except Exception as e:
            logger.error(f"Heartbeat LED task error: {e}")
            await self.turn_off_heartbeat_led()
    
    async def start_error_blinking(self, frequency: float = 2.0):
        """Start error LED blinking at specified frequency."""
        if 'error' in self.blink_tasks and not self.blink_tasks['error'].done():
            return
        
        self.blink_tasks['error'] = asyncio.create_task(self._error_blink_task(frequency))
        logger.info(f"Error LED blinking started at {frequency} Hz")
    
    async def stop_error_blinking(self):
        """Stop error LED blinking."""
        if 'error' in self.blink_tasks:
            task = self.blink_tasks['error']
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            logger.info("Error LED blinking stopped")
    
    async def _error_blink_task(self, frequency: float):
        """Task for blinking error LED."""
        try:
            interval = 1.0 / frequency
            while True:
                await self.turn_on_error_led()
                await asyncio.sleep(interval / 2)
                await self.turn_off_error_led()
                await asyncio.sleep(interval / 2)
        except asyncio.CancelledError:
            # Task was cancelled, clean up
            await self.turn_off_error_led()
            raise
        except Exception as e:
            logger.error(f"Error LED task error: {e}")
            await self.turn_off_error_led()
    
    async def start_data_update_blinking(self, frequency: float = 5.0):
        """Start data update LED blinking at specified frequency."""
        if 'data_update' in self.blink_tasks and not self.blink_tasks['data_update'].done():
            return
        
        self.blink_tasks['data_update'] = asyncio.create_task(self._data_update_blink_task(frequency))
        logger.info(f"Data update LED blinking started at {frequency} Hz")
    
    async def stop_data_update_blinking(self):
        """Stop data update LED blinking."""
        if 'data_update' in self.blink_tasks:
            task = self.blink_tasks['data_update']
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            logger.info("Data update LED blinking stopped")
    
    async def _data_update_blink_task(self, frequency: float):
        """Task for blinking data update LED."""
        try:
            interval = 1.0 / frequency
            while True:
                await self.turn_on_data_update_led()
                await asyncio.sleep(interval / 2)
                await self.turn_off_data_update_led()
                await asyncio.sleep(interval / 2)
        except asyncio.CancelledError:
            # Task was cancelled, clean up
            await self.turn_off_data_update_led()
            raise
        except Exception as e:
            logger.error(f"Data update LED task error: {e}")
            await self.turn_off_data_update_led()
    
    async def indicate_data_update(self):
        """Indicate that data has been updated."""
        await self.flash_data_update_led(0.3)
    
    async def indicate_error(self, start_blinking: bool = True):
        """Indicate an error condition."""
        if start_blinking:
            await self.start_error_blinking()
        else:
            await self.flash_error_led()
    
    async def clear_error(self):
        """Clear error indication."""
        await self.stop_error_blinking()
        await self.turn_off_error_led()
    
    async def indicate_system_startup(self):
        """Indicate system startup with LED pattern."""
        try:
            # Turn on all LEDs briefly
            await self.turn_on_data_update_led()
            await self.turn_on_error_led()
            await self.turn_on_heartbeat_led()
            
            await asyncio.sleep(1.0)
            
            # Turn off data and error LEDs, keep heartbeat
            await self.turn_off_data_update_led()
            await self.turn_off_error_led()
            
            logger.info("System startup LED pattern completed")
            
        except Exception as e:
            logger.error(f"Failed to show startup LED pattern: {e}")
    
    async def indicate_system_shutdown(self):
        """Indicate system shutdown with LED pattern."""
        try:
            # Flash all LEDs rapidly
            for _ in range(5):
                await self.turn_on_data_update_led()
                await self.turn_on_error_led()
                await asyncio.sleep(0.1)
                await self.turn_off_data_update_led()
                await self.turn_off_error_led()
                await asyncio.sleep(0.1)
            
            # Turn off all LEDs
            await self.turn_off_all_leds()
            
            logger.info("System shutdown LED pattern completed")
            
        except Exception as e:
            logger.error(f"Failed to show shutdown LED pattern: {e}")
    
    def get_led_states(self) -> Dict[str, bool]:
        """Get current LED states."""
        return self.led_states.copy()
    
    def get_led_info(self) -> Dict[str, Any]:
        """Get LED system information."""
        return {
            'gpio_available': self.gpio is not None,
            'pins': {
                'data_update': self.data_update_pin,
                'error': self.error_pin,
                'heartbeat': self.heartbeat_pin
            },
            'states': self.led_states,
            'active_tasks': {
                name: not task.done() 
                for name, task in self.blink_tasks.items()
            }
        } 