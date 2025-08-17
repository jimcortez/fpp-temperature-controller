# Test configuration for FPP Temperature Controller
# This file is used for local testing and development

# Temperature thresholds (in Fahrenheit)
TEMPERATURE_THRESHOLDS = {
    'critical': 130.0,  # Stop everything on FPP
    'warning': 120.0,   # Enable brightness control
    'hysteresis': 5.0,  # Prevent rapid threshold crossing
}

# Falcon Player API settings
FPP_API = {
    'base_url': 'http://localhost:32320',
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
    'fallback_sources': [],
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
