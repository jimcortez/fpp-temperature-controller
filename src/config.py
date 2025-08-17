#!/usr/bin/env python3
"""
Configuration management for FPP Temperature Controller.

This module handles all configuration parameters including temperature thresholds,
Falcon Player API settings, temperature sensor configuration, and logging preferences.
"""

import os
import sys
from typing import Dict, Any, Optional
from pathlib import Path


class ConfigurationError(Exception):
    """Raised when there's a configuration error."""
    pass


class Config:
    """Configuration management class for FPP Temperature Controller."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration.
        
        Args:
            config_path: Path to configuration file. If None, uses default location.
        """
        self.config_path = config_path or "/etc/fpp-temp/config.py"
        self._config = {}
        self._load_config()
    
    def _load_config(self):
        """Load configuration from file."""
        try:
            if not os.path.exists(self.config_path):
                self._create_default_config()
            
            # Load configuration file
            config_globals = {}
            config_locals = {}
            
            with open(self.config_path, 'r') as f:
                exec(f.read(), config_globals, config_locals)
            
            # Extract configuration variables
            self._config = {
                'temperature_thresholds': config_locals.get('TEMPERATURE_THRESHOLDS', {}),
                'fpp_api': config_locals.get('FPP_API', {}),
                'temperature_sensor': config_locals.get('TEMPERATURE_SENSOR', {}),
                'logging': config_locals.get('LOGGING', {}),
                'actions': config_locals.get('ACTIONS', {}),
                'api_stubbing': config_locals.get('API_STUBBING', {}),
                'brightness_processors': config_locals.get('BRIGHTNESS_PROCESSORS', {}),
            }
            
            self._validate_config()
            
        except Exception as e:
            raise ConfigurationError(f"Failed to load configuration: {e}")
    
    def _create_default_config(self):
        """Create default configuration file if it doesn't exist."""
        default_config = '''# FPP Temperature Controller Configuration
# Generated automatically - edit as needed

# Temperature thresholds (in Fahrenheit)
TEMPERATURE_THRESHOLDS = {
    'critical': 130.0,  # Stop everything on FPP
    'warning': 120.0,   # Enable brightness control
    'hysteresis': 5.0,  # Prevent rapid threshold crossing
}

# Falcon Player API settings
FPP_API = {
    'base_url': 'http://192.168.8.35:32320',
    'username': 'admin',
    'password': 'admin',
    'timeout': 30,
    'retry_attempts': 3,
    'retry_delay': 5,
}

# Brightness output processor configuration
BRIGHTNESS_PROCESSORS = {
    'sphere_brightness_25': {
        'description': 'sphere_brightness_25',
        'brightness': 25,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 125.0  # Switch to 25% brightness when temp >= 125°F
    },
    'sphere_brightness_50': {
        'description': 'sphere_brightness_50',
        'brightness': 50,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 115.0  # Switch to 50% brightness when temp >= 115°F
    },
    'sphere_brightness_75': {
        'description': 'sphere_brightness_75',
        'brightness': 75,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 105.0  # Switch to 75% brightness when temp >= 105°F
    },
    'sphere_brightness_100': {
        'description': 'sphere_brightness_100',
        'brightness': 100,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 95.0   # Switch to 100% brightness when temp >= 95°F
    }
}

# Temperature sensor settings
TEMPERATURE_SENSOR = {
    'type': 'fpp_api',  # Use FPP API for temperature readings
    'source': '/api/system/status',
    'polling_interval': 5,
    'unit': 'fahrenheit',
    'fallback_sources': [
        '/sys/class/thermal/thermal_zone0/temp',
        '/sys/class/thermal/thermal_zone1/temp',
        '/sys/class/hwmon/hwmon0/temp1_input',
    ],
}

# Logging configuration
LOGGING = {
    'level': 'INFO',
    'file': './logs/temperature.log',
    'max_size_mb': 10,
    'backup_count': 5,
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
}

# Action configuration
ACTIONS = {
    'critical_rising_delay': 0,      # Immediate execution
    'critical_falling_delay': 10,    # 10 second delay
    'warning_rising_delay': 30,      # 30 second delay
    'warning_falling_delay': 30,     # 30 second delay
    'cooldown_period': 60,           # 60 second cooldown between actions
}

# API stubbing configuration (for development/testing)
API_STUBBING = {
    'enabled': True,  # Set to False for production
    'stub_responses': {
        'playlist_stop': {'success': True, 'message': 'Playlist stopped (stubbed)'},
        'playlist_start': {'success': True, 'message': 'Playlist started (stubbed)'},
        'output_processor_enable': {'success': True, 'message': 'Output processor enabled (stubbed)'},
        'output_processor_disable': {'success': True, 'message': 'Output processor disabled (stubbed)'},
        'system_status': {
            'status': 'running',
            'message': 'System running (stubbed)',
            'sensors': [
                {'label': 'Temp1: ', 'value': 75.0, 'valueType': 'Temperature'},
                {'label': 'Temp2: ', 'value': 78.0, 'valueType': 'Temperature'}
            ]
        },
        'output_processors': {
            'status': 'OK',
            'outputProcessors': [
                {
                    'type': 'Brightness',
                    'active': 0,
                    'description': 'sphere_brightness_100',
                    'start': 1,
                    'count': 10,
                    'brightness': 100,
                    'gamma': 1
                }
            ]
        },
        'fpp_restart': {'success': True, 'message': 'FPP restarted (stubbed)'}
    },
    'stub_endpoints': {
        'playlist_stop': '/api/playlists/stop',
        'playlist_start': '/api/playlists/start/{playlist_id}',
        'output_processor_enable': '/api/outputprocessors/{id}/enable',
        'output_processor_disable': '/api/outputprocessors/{id}/disable',
        'system_status': '/api/system/status',
        'output_processors': '/api/channel/output/processors',
        'fpp_restart': '/api/system/fppd/restart'
    },
}
'''
        
        # Create directory if it doesn't exist
        config_dir = os.path.dirname(self.config_path)
        os.makedirs(config_dir, exist_ok=True)
        
        with open(self.config_path, 'w') as f:
            f.write(default_config)
        
        print(f"Created default configuration file: {self.config_path}")
    
    def _validate_config(self):
        """Validate configuration parameters."""
        required_sections = ['temperature_thresholds', 'fpp_api', 'temperature_sensor', 'logging', 'actions']
        
        for section in required_sections:
            if section not in self._config:
                raise ConfigurationError(f"Missing required configuration section: {section}")
        
        # Validate temperature thresholds
        thresholds = self._config['temperature_thresholds']
        if 'critical' not in thresholds or 'warning' not in thresholds:
            raise ConfigurationError("Missing required temperature thresholds")
        
        if thresholds['critical'] <= thresholds['warning']:
            raise ConfigurationError("Critical temperature must be higher than warning temperature")
        
        # Validate sensor configuration
        sensor = self._config['temperature_sensor']
        if 'type' not in sensor or 'source' not in sensor:
            raise ConfigurationError("Missing required sensor configuration")
        
        # Validate API configuration
        api = self._config['fpp_api']
        if 'base_url' not in api:
            raise ConfigurationError("Missing FPP API base URL")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key.
        
        Args:
            key: Configuration key (e.g., 'temperature_thresholds.critical')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_temperature_threshold(self, threshold_type: str) -> float:
        """
        Get temperature threshold value.
        
        Args:
            threshold_type: Type of threshold ('critical' or 'warning')
            
        Returns:
            Threshold value in Fahrenheit
        """
        return self._config['temperature_thresholds'].get(threshold_type, 0.0)
    
    def get_threshold_info(self) -> Dict[str, float]:
        """Get temperature threshold information."""
        return self._config['temperature_thresholds'].copy()
    
    def get_sensor_config(self) -> Dict[str, Any]:
        """Get temperature sensor configuration."""
        return self._config['temperature_sensor']
    
    def get_api_config(self) -> Dict[str, Any]:
        """Get Falcon Player API configuration."""
        return self._config['fpp_api']
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self._config['logging']
    
    def get_actions_config(self) -> Dict[str, Any]:
        """Get actions configuration."""
        return self._config['actions']
    
    def get_stubbing_config(self) -> Dict[str, Any]:
        """Get API stubbing configuration."""
        return self._config.get('api_stubbing', {})
    
    def get_brightness_processors_config(self) -> Dict[str, Any]:
        """Get brightness output processor configuration."""
        return self._config.get('brightness_processors', {})
    
    def is_stubbing_enabled(self) -> bool:
        """Check if API stubbing is enabled."""
        return self.get_stubbing_config().get('enabled', False)
    
    def reload(self):
        """Reload configuration from file."""
        self._load_config()
    
    def get_all(self) -> Dict[str, Any]:
        """Get all configuration as a dictionary."""
        return self._config.copy()


# Global configuration instance
config = None


def get_config(config_path: Optional[str] = None) -> Config:
    """
    Get global configuration instance.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration instance
    """
    global config
    if config is None:
        config = Config(config_path)
    return config


def reload_config():
    """Reload global configuration."""
    global config
    if config:
        config.reload()
