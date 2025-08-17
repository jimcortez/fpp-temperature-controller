# FPP Temperature Controller Configuration
# Sample configuration file - copy to /etc/fpp-temp/config.py and edit as needed
#
# NEW: Temperature-Based Brightness Control
# Each brightness level now has a temperature threshold. When the temperature
# exceeds a threshold, the system automatically switches to the corresponding
# brightness level for immediate thermal response.

# Temperature thresholds (in Fahrenheit)
TEMPERATURE_THRESHOLDS = {
    'critical': 155.0,  # Stop everything on FPP
    'warning': 120.0,   # Enable brightness control
    'hysteresis': 5.0,  # Prevent rapid threshold crossing
}

# Falcon Player API settings
FPP_API = {
    'base_url': 'http://192.168.8.135',
    # 'username': 'admin',
    # 'password': 'admin',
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
        'count': 18366,
        'gamma': 1,
        'temperature_threshold': 125.0  # Switch to 25% brightness when temp >= 125°F
    },
    'sphere_brightness_50': {
        'description': 'sphere_brightness_50',
        'brightness': 50,
        'start': 1,
        'count': 18366,
        'gamma': 1,
        'temperature_threshold': 120.0  # Switch to 50% brightness when temp >= 115°F
    },
    'sphere_brightness_75': {
        'description': 'sphere_brightness_75',
        'brightness': 75,
        'start': 1,
        'count': 18366,
        'gamma': 1,
        'temperature_threshold': 115.0  # Switch to 75% brightness when temp >= 105°F
    },
    'sphere_brightness_100': {
        'description': 'sphere_brightness_100',
        'brightness': 100,
        'start': 1,
        'count': 18366,
        'gamma': 1,
        'temperature_threshold': 110.0   # Switch to 100% brightness when temp >= 95°F
    }
}

# Temperature sensor settings
TEMPERATURE_SENSOR = {
    'type': 'fpp_api',  # Use FPP API for temperature readings
    'source': '/api/system/status',
    'polling_interval': 5,
    'unit': 'fahrenheit',
    'fallback_sources': [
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