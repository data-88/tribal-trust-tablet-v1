#!/usr/bin/env python3
"""
Test Script for Tribal Trust Ledger
Tests all system components to ensure they're working correctly.
"""

import asyncio
import sys
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.core.config_manager import ConfigManager
from src.core.data_manager import DataManager
from src.core.display_manager import DisplayManager
from src.core.led_manager import LEDManager
from src.core.heartbeat_manager import HeartbeatManager
from src.core.s3_manager import S3Manager
from src.core.thermal_printer import ThermalPrinter
from src.core.emergency_manager import EmergencyManager
from src.utils.scheduler import TaskScheduler


class SystemTester:
    """Test all system components."""
    
    def __init__(self):
        """Initialize the system tester."""
        self.config = None
        self.components = {}
        self.test_results = {}
        
    async def run_all_tests(self):
        """Run all system tests."""
        print("🚀 Starting Tribal Trust Ledger System Tests")
        print("=" * 50)
        
        try:
            # Test configuration
            await self.test_configuration()
            
            # Test core components
            await self.test_core_components()
            
            # Test data collection
            await self.test_data_collection()
            
            # Test display functionality
            await self.test_display()
            
            # Test LED functionality
            await self.test_leds()
            
            # Test emergency system
            await self.test_emergency_system()
            
            # Test scheduler
            await self.test_scheduler()
            
            # Display results
            self.display_results()
            
        except Exception as e:
            print(f"❌ Test suite failed: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            # Cleanup
            await self.cleanup()
    
    async def test_configuration(self):
        """Test configuration loading."""
        print("\n📋 Testing Configuration...")
        
        try:
            self.config = ConfigManager()
            print("✅ Configuration loaded successfully")
            
            # Test config values
            hardware_config = self.config.get_section('hardware')
            if hardware_config:
                print(f"✅ Hardware configuration: {len(hardware_config)} sections")
            else:
                print("⚠️  No hardware configuration found")
            
            self.test_results['configuration'] = 'PASS'
            
        except Exception as e:
            print(f"❌ Configuration test failed: {e}")
            self.test_results['configuration'] = 'FAIL'
    
    async def test_core_components(self):
        """Test core component initialization."""
        print("\n🔧 Testing Core Components...")
        
        components_to_test = [
            ('data_manager', DataManager),
            ('display_manager', DisplayManager),
            ('led_manager', LEDManager),
            ('heartbeat_manager', HeartbeatManager),
            ('s3_manager', S3Manager),
            ('thermal_printer', ThermalPrinter),
            ('emergency_manager', EmergencyManager),
        ]
        
        for name, component_class in components_to_test:
            try:
                if self.config:
                    component = component_class(self.config)
                    self.components[name] = component
                    print(f"✅ {name}: Initialized successfully")
                    self.test_results[name] = 'PASS'
                else:
                    print(f"⚠️  {name}: Skipped (no config)")
                    self.test_results[name] = 'SKIP'
                    
            except Exception as e:
                print(f"❌ {name}: Initialization failed - {e}")
                self.test_results[name] = 'FAIL'
    
    async def test_data_collection(self):
        """Test data collection functionality."""
        print("\n📊 Testing Data Collection...")
        
        if 'data_manager' not in self.components:
            print("⚠️  Data manager not available")
            self.test_results['data_collection'] = 'SKIP'
            return
        
        try:
            data_manager = self.components['data_manager']
            
            # Start data manager
            await data_manager.start()
            print("✅ Data manager started")
            
            # Test data collection
            await data_manager._collect_all_data()
            print("✅ Data collection completed")
            
            # Get all data
            all_data = data_manager.get_all_data()
            print(f"✅ Retrieved {len(all_data)} data types")
            
            # Test specific data types
            power_data = data_manager.get_power_reliability()
            if power_data:
                print(f"✅ Power reliability: {power_data.reliability_percentage:.1f}%")
            
            delivery_data = data_manager.get_delivery_trust()
            if delivery_data:
                print(f"✅ Delivery trust: {delivery_data.trust_score:.1f}%")
            
            currency_data = data_manager.get_currency_rates()
            if currency_data:
                print(f"✅ Currency rates: USD-ZAR {currency_data.usd_zar_rate:.2f}")
            
            self.test_results['data_collection'] = 'PASS'
            
        except Exception as e:
            print(f"❌ Data collection test failed: {e}")
            self.test_results['data_collection'] = 'FAIL'
    
    async def test_display(self):
        """Test display functionality."""
        print("\n🖥️  Testing Display...")
        
        if 'display_manager' not in self.components:
            print("⚠️  Display manager not available")
            self.test_results['display'] = 'SKIP'
            return
        
        try:
            display_manager = self.components['display_manager']
            
            # Test display info
            display_info = display_manager.get_display_info()
            print(f"✅ Display info: {display_info}")
            
            # Test startup screen creation
            startup_image = display_manager._create_startup_image()
            if startup_image:
                print("✅ Startup screen created successfully")
            
            # Test main display creation
            if 'data_manager' in self.components:
                main_image = display_manager._create_main_display_image(
                    self.components['data_manager']
                )
                if main_image:
                    print("✅ Main display created successfully")
            
            self.test_results['display'] = 'PASS'
            
        except Exception as e:
            print(f"❌ Display test failed: {e}")
            self.test_results['display'] = 'FAIL'
    
    async def test_leds(self):
        """Test LED functionality."""
        print("\n💡 Testing LEDs...")
        
        if 'led_manager' not in self.components:
            print("⚠️  LED manager not available")
            self.test_results['leds'] = 'SKIP'
            return
        
        try:
            led_manager = self.components['led_manager']
            
            # Test LED info
            led_info = led_manager.get_led_info()
            print(f"✅ LED info: {led_info}")
            
            # Test LED states
            led_states = led_manager.get_led_states()
            print(f"✅ LED states: {led_states}")
            
            # Test LED operations (simulation mode)
            await led_manager.turn_on_data_update_led()
            await asyncio.sleep(0.1)
            await led_manager.turn_off_data_update_led()
            print("✅ LED operations tested")
            
            self.test_results['leds'] = 'PASS'
            
        except Exception as e:
            print(f"❌ LED test failed: {e}")
            self.test_results['leds'] = 'FAIL'
    
    async def test_emergency_system(self):
        """Test emergency system functionality."""
        print("\n🚨 Testing Emergency System...")
        
        if 'emergency_manager' not in self.components:
            print("⚠️  Emergency manager not available")
            self.test_results['emergency_system'] = 'SKIP'
            return
        
        try:
            emergency_manager = self.components['emergency_manager']
            
            # Test emergency status
            emergency_status = emergency_manager.get_emergency_status()
            print(f"✅ Emergency status: {emergency_status}")
            
            # Test emergency info
            emergency_info = emergency_manager.get_emergency_info()
            print(f"✅ Emergency info: {len(emergency_info)} sections")
            
            # Test emergency summary
            emergency_summary = emergency_manager.get_emergency_summary()
            print(f"✅ Emergency summary: {emergency_summary}")
            
            self.test_results['emergency_system'] = 'PASS'
            
        except Exception as e:
            print(f"❌ Emergency system test failed: {e}")
            self.test_results['emergency_system'] = 'FAIL'
    
    async def test_scheduler(self):
        """Test task scheduler."""
        print("\n⏰ Testing Task Scheduler...")
        
        try:
            if self.components:
                scheduler = TaskScheduler(self.components)
                print("✅ Scheduler created successfully")
                
                # Test scheduler info
                scheduler_info = scheduler.get_scheduler_info()
                print(f"✅ Scheduler info: {scheduler_info}")
                
                # Test task status
                task_status = scheduler.get_all_task_status()
                print(f"✅ Task status: {len(task_status)} tasks")
                
                self.test_results['scheduler'] = 'PASS'
            else:
                print("⚠️  No components available for scheduler test")
                self.test_results['scheduler'] = 'SKIP'
                
        except Exception as e:
            print(f"❌ Scheduler test failed: {e}")
            self.test_results['scheduler'] = 'FAIL'
    
    def display_results(self):
        """Display test results summary."""
        print("\n" + "=" * 50)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 50)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result == 'PASS')
        failed_tests = sum(1 for result in self.test_results.values() if result == 'FAIL')
        skipped_tests = sum(1 for result in self.test_results.values() if result == 'SKIP')
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests} ✅")
        print(f"Failed: {failed_tests} ❌")
        print(f"Skipped: {skipped_tests} ⚠️")
        
        print("\nDetailed Results:")
        for test_name, result in self.test_results.items():
            status_icon = "✅" if result == 'PASS' else "❌" if result == 'FAIL' else "⚠️"
            print(f"  {test_name}: {status_icon} {result}")
        
        if failed_tests == 0:
            print("\n🎉 All tests passed! System is ready for deployment.")
        else:
            print(f"\n⚠️  {failed_tests} test(s) failed. Please review the issues above.")
    
    async def cleanup(self):
        """Clean up test resources."""
        print("\n🧹 Cleaning up...")
        
        try:
            # Shutdown components
            for name, component in self.components.items():
                if hasattr(component, 'shutdown'):
                    try:
                        await component.shutdown()
                        print(f"✅ {name}: Shutdown complete")
                    except Exception as e:
                        print(f"⚠️  {name}: Shutdown failed - {e}")
            
            print("✅ Cleanup completed")
            
        except Exception as e:
            print(f"⚠️  Cleanup failed: {e}")


async def main():
    """Main test function."""
    tester = SystemTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⏹️  Tests interrupted by user")
    except Exception as e:
        print(f"\n\n💥 Test suite crashed: {e}")
        import traceback
        traceback.print_exc() 