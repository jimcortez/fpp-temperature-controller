#!/usr/bin/env python3
"""
Test script for the new temperature-based brightness system.

This script demonstrates how brightness levels are selected based on temperature thresholds
instead of the previous time-based approach.
"""

import sys
import os
import tempfile

# Add the src directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.brightness_manager import BrightnessManager
from src.config import get_config


def create_test_config():
    """Create a temporary test configuration file."""
    config_content = '''# Test configuration for temperature-based brightness system
TEMPERATURE_THRESHOLDS = {
    'critical': 130.0,
    'warning': 120.0,
    'hysteresis': 5.0,
}

FPP_API = {
    'base_url': 'http://localhost:32320',
    'username': 'admin',
    'password': 'admin',
    'timeout': 30,
    'retry_attempts': 3,
    'retry_delay': 5,
}

BRIGHTNESS_PROCESSORS = {
    'sphere_brightness_25': {
        'description': 'sphere_brightness_25',
        'brightness': 25,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 125.0
    },
    'sphere_brightness_50': {
        'description': 'sphere_brightness_50',
        'brightness': 50,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 115.0
    },
    'sphere_brightness_75': {
        'description': 'sphere_brightness_75',
        'brightness': 75,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 105.0
    },
    'sphere_brightness_100': {
        'description': 'sphere_brightness_100',
        'brightness': 100,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 95.0
    }
}

TEMPERATURE_SENSOR = {
    'type': 'fpp_api',
    'source': '/api/system/status',
    'polling_interval': 5,
    'unit': 'fahrenheit',
    'fallback_sources': [],
}

LOGGING = {
    'level': 'INFO',
    'file': './logs/temperature.log',
    'max_size_mb': 10,
    'backup_count': 5,
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
}

ACTIONS = {
    'critical_rising_delay': 0,
    'critical_falling_delay': 10,
    'warning_rising_delay': 30,
    'warning_falling_delay': 30,
    'cooldown_period': 60,
}

API_STUBBING = {
    'enabled': True,
    'stub_responses': {},
    'stub_endpoints': {},
}
'''
    
    # Create temporary file
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False)
    temp_file.write(config_content)
    temp_file.close()
    
    return temp_file.name


def test_temperature_brightness():
    """Test the temperature-based brightness selection system."""
    print("Testing Temperature-Based Brightness System")
    print("=" * 50)
    
    config_file = None
    try:
        # Create test configuration
        config_file = create_test_config()
        print(f"Created test configuration: {config_file}")
        
        # Initialize brightness manager with test config
        brightness_manager = BrightnessManager(config_file)
        
        # Get temperature thresholds
        thresholds = brightness_manager.get_temperature_thresholds()
        print(f"Temperature thresholds: {thresholds}")
        print()
        
        # Test different temperatures
        test_temperatures = [85, 90, 95, 100, 105, 110, 115, 120, 125, 130, 135]
        
        print("Temperature → Brightness Level Mapping:")
        print("-" * 40)
        
        for temp in test_temperatures:
            recommended = brightness_manager.get_recommended_brightness_level(temp)
            if recommended:
                processor = brightness_manager.get_processor_config(recommended)
                brightness_value = processor.brightness if processor else 0
                print(f"{temp:3}°F → {recommended.value:<20} ({brightness_value:3}%)")
            else:
                print(f"{temp:3}°F → {'None':<20} (  0%)")
        
        print()
        
        # Test brightness changes
        print("Testing brightness changes:")
        print("-" * 30)
        
        current_temp = 95
        print(f"Starting at {current_temp}°F")
        
        for temp in [100, 110, 120, 130]:
            recommended = brightness_manager.get_recommended_brightness_level(temp)
            if recommended:
                processor = brightness_manager.get_processor_config(recommended)
                brightness_value = processor.brightness if processor else 0
                print(f"Temperature {temp}°F → Brightness {brightness_value}% ({recommended.value})")
        
        print()
        print("✓ Temperature-based brightness system test completed successfully!")
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # Clean up test configuration file
        if config_file and os.path.exists(config_file):
            try:
                os.unlink(config_file)
                print(f"Cleaned up test configuration: {config_file}")
            except:
                pass
    
    return True


if __name__ == "__main__":
    success = test_temperature_brightness()
    sys.exit(0 if success else 1)
