# FPP Temperature Controller

A Python-based temperature monitoring and control system designed to run on Raspberry Pi 4 hardware, providing automated temperature-based actions for Falcon Player LED software management.

## Features

- **Real-time Temperature Monitoring**: Reads temperature from standard Linux thermal sensors
- **Configurable Thresholds**: Set custom temperature thresholds with hysteresis support
- **Automated Actions**: Automatically control Falcon Player based on temperature conditions
- **System Integration**: Runs as a systemd service with journald logging
- **Minimal Dependencies**: Built with Python standard library and minimal external packages
- **Optional psutil**: Can use psutil for advanced system monitoring if available

## Temperature Thresholds and Actions

### Critical Temperature (130°F)
- **Rising Action**: Stop all Falcon Player operations immediately
- **Falling Action**: Restart the previously active playlist
- **Priority**: Highest - immediate execution

### Warning Temperature (120°F)
- **Rising Action**: Enable preconfigured output processor for brightness control
- **Falling Action**: Disable the output processor
- **Priority**: High - execute within 30 seconds

## Temperature-Based Brightness Control

The system now includes intelligent brightness control that automatically adjusts LED brightness based on temperature thresholds rather than time-based transitions.

### How It Works

Instead of moving between brightness levels sequentially over time, each brightness level is now mapped to a specific temperature threshold:

- **100% Brightness**: Active when temperature < 95°F (default)
- **75% Brightness**: Active when temperature ≥ 95°F
- **50% Brightness**: Active when temperature ≥ 105°F  
- **25% Brightness**: Active when temperature ≥ 115°F

The system continuously monitors temperature and automatically switches to the appropriate brightness level when thresholds are crossed, providing immediate thermal response.

### Configuration

Configure brightness thresholds in `/etc/fpp-temp/config.py`:

```python
BRIGHTNESS_PROCESSORS = {
    'sphere_brightness_25': {
        'description': 'sphere_brightness_25',
        'brightness': 25,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 125.0  # Switch to 25% at 125°F
    },
    'sphere_brightness_50': {
        'description': 'sphere_brightness_50',
        'brightness': 50,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 115.0  # Switch to 50% at 115°F
    },
    'sphere_brightness_75': {
        'description': 'sphere_brightness_75',
        'brightness': 75,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 105.0  # Switch to 75% at 105°F
    },
    'sphere_brightness_100': {
        'description': 'sphere_brightness_100',
        'brightness': 100,
        'start': 1,
        'count': 10,
        'gamma': 1,
        'temperature_threshold': 95.0   # Switch to 100% at 95°F
    }
}
```

### Testing Brightness Control

Test the temperature-based brightness system:

```bash
# Test brightness manager
python3 -m src.main --test-brightness

# Run the standalone test script
python3 test_temperature_brightness.py
```

## System Requirements

- **Hardware**: Raspberry Pi 4 (any variant)
- **OS**: Raspberry Pi OS (Debian-based Linux)
- **Python**: Python 3.11
- **Memory**: 2GB RAM minimum
- **Storage**: 8GB minimum (16GB+ recommended)
- **Network**: Ethernet or WiFi for REST API calls

## Installation

### Quick Install

1. **Clone or download** this repository to your Raspberry Pi
2. **Make the install script executable**:
   ```bash
   chmod +x install.sh
   ```
3. **Run the installation script as root**:
   ```bash
   sudo ./install.sh
   ```

The installation script will ask if you want to install `psutil` as an optional dependency. This package provides advanced system monitoring capabilities but is not required for basic temperature control functionality.

### Manual Installation

If you prefer to install manually:

1. **Install Python 3.11**:
   ```bash
   sudo apt update
   sudo apt install python3.11 python3-pip python3-venv
   ```

2. **Create service user**:
   ```bash
   sudo groupadd fpp-temp
   sudo useradd -r -g fpp-temp -s /bin/false -d /opt/fpp-temperature-controller fpp-temp
   ```

3. **Create directories**:
   ```bash
   sudo mkdir -p /opt/fpp-temperature-controller
   sudo mkdir -p /etc/fpp-temp
   sudo mkdir -p /var/log/fpp-temp
   sudo chown fpp-temp:fpp-temp /opt/fpp-temperature-controller /etc/fpp-temp /var/log/fpp-temp
   ```

4. **Copy service files**:
   ```bash
   sudo cp fpp-temperature-controller.service /etc/systemd/system/
   sudo cp fpp-temperature-controller.journald.conf /etc/systemd/journald.conf.d/
   sudo systemctl daemon-reload
   ```

5. **Install Python dependencies**:
   ```bash
   cd /opt/fpp-temperature-controller
   python3.11 -m venv venv
   source venv/bin/activate
   pip install requests
   
   # Optional: Install psutil for advanced system monitoring
   # Note: psutil is not required for basic functionality
   pip install psutil
   ```

## Configuration

### Configuration File

The main configuration file is located at `/etc/fpp-temp/config.py`. Edit this file to customize:

- Temperature thresholds
- Falcon Player API settings
- Temperature sensor configuration
- Logging preferences
- Action timing settings

### Example Configuration

```python
# Temperature thresholds (in Fahrenheit)
TEMPERATURE_THRESHOLDS = {
    'critical': 130.0,  # Stop everything on FPP
    'warning': 120.0,   # Enable brightness control
}

# Falcon Player API settings
FPP_API = {
    'base_url': 'http://localhost:32320',
    'username': 'your_username',
    'password': 'your_password',
    'timeout': 30,
    'retry_attempts': 3,
}

# Temperature sensor settings
TEMPERATURE_SENSOR = {
    'type': 'linux_thermal',
    'source': '/sys/class/thermal/thermal_zone0/temp',
    'polling_interval': 5,
    'unit': 'fahrenheit',
}
```

### Temperature Sensor Configuration

The system supports several temperature sensor types:

- **Linux Thermal** (`linux_thermal`): Standard Linux thermal zones
- **GPIO** (`gpio`): Direct GPIO sensor access
- **File** (`file`): Read temperature from a file

Common thermal zone locations:
- `/sys/class/thermal/thermal_zone0/temp` (CPU)
- `/sys/class/thermal/thermal_zone1/temp` (GPU)
- `/sys/class/hwmon/hwmon0/temp1_input` (Hardware monitor)

## Usage

### Service Management

**Start the service**:
```bash
sudo systemctl start fpp-temperature-controller
```

**Stop the service**:
```bash
sudo systemctl stop fpp-temperature-controller
```

**Enable auto-start on boot**:
```bash
sudo systemctl enable fpp-temperature-controller
```

**Check service status**:
```bash
sudo systemctl status fpp-temperature-controller
```

**View service logs**:
```bash
sudo journalctl -u fpp-temperature-controller -f
```

### Monitoring

**View real-time logs**:
```bash
sudo journalctl -u fpp-temperature-controller -f
```

**View temperature log file**:
```bash
sudo tail -f /var/log/fpp-temp/temperature.log
```

**Check system journal**:
```bash
sudo journalctl -u fpp-temperature-controller --since "1 hour ago"
```

## Dependencies

### Required Dependencies
- **requests**: HTTP client for REST API calls to Falcon Player
- **Python Standard Library**: All other functionality

### Optional Dependencies
- **psutil**: Provides advanced system monitoring capabilities
  - When available: Enhanced system resource monitoring
  - When not available: Falls back to REST API and local sensor temperature reading
  - The application works identically in both cases for temperature control

## Falcon Player Integration

### API Endpoints

The system interacts with Falcon Player through these REST API endpoints:

- **Playlist Control**: `/api/playlists/` (start/stop playlists)
- **Output Processors**: `/api/outputprocessors/` (enable/disable processors)
- **System Status**: `/api/system/status` (check FPP status)

### Authentication

Configure your Falcon Player API credentials in `/etc/fpp-temp/config.py`:

```python
FPP_API = {
    'base_url': 'http://your-fpp-ip:32320',
    'username': 'your_api_username',
    'password': 'your_api_password',
}
```

## Troubleshooting

### Common Issues

1. **Service won't start**:
   - Check Python 3.11 is installed: `python3.11 --version`
   - Verify configuration file syntax: `python3.11 -m py_compile /etc/fpp-temp/config.py`
   - Check service logs: `sudo journalctl -u fpp-temperature-controller -n 50`

2. **Temperature not reading**:
   - Verify sensor path exists: `ls -la /sys/class/thermal/`
   - Check sensor permissions: `sudo chmod 644 /sys/class/thermal/thermal_zone0/temp`
   - Test manual reading: `cat /sys/class/thermal/thermal_zone0/temp`

3. **FPP API connection failed**:
   - Verify FPP is running and accessible
   - Check network connectivity: `ping your-fpp-ip`
   - Verify API credentials and permissions
   - Test API manually: `curl -u username:password http://fpp-ip:32320/api/system/status`

### Debug Mode

Enable debug logging by editing `/etc/fpp-temp/config.py`:

```python
LOGGING = {
    'level': 'DEBUG',  # Change from 'INFO' to 'DEBUG'
    # ... other settings
}
```

Then restart the service:
```bash
sudo systemctl restart fpp-temperature-controller
```

## Security Considerations

- The service runs as a non-root user (`fpp-temp`)
- Configuration files have restricted permissions (640)
- API credentials are stored in configuration files
- Consider using environment variables for sensitive data
- Network access is limited to necessary API endpoints

## Performance

- **CPU Usage**: Typically < 5% under normal operation
- **Memory Usage**: < 50MB
- **Temperature Polling**: Every 5 seconds (configurable)
- **API Response Time**: < 30 seconds for actions

## Development

### Project Structure

```
fpp-temperature-controller/
├── requirements.md          # Detailed requirements document
├── install.sh              # Installation script
├── fpp-temperature-controller.service  # Systemd service file
├── fpp-temperature-controller.journald.conf  # Journald configuration
├── README.md               # This file
├── requirements.txt        # Python dependencies
├── test_app.py            # Component testing script
├── demo.py                # Interactive demonstration script
├── test_temperature_brightness.py  # Temperature brightness test script
└── src/                    # Source code
    ├── __init__.py         # Package initialization
    ├── main.py             # Main application entry point
    ├── temperature_monitor.py  # Temperature monitoring logic
    ├── fpp_client.py       # Falcon Player API client
    ├── action_handler.py   # Action execution logic
    ├── brightness_manager.py  # Temperature-based brightness control
    └── config.py           # Configuration management
```

### Testing and Development

#### Component Testing
Test individual components without full installation:
```bash
python3 test_app.py
```

#### Interactive Demo
Run a demonstration of the application:
```bash
python3 demo.py
```

#### Manual Testing
Test specific functionality:
```bash
# Test configuration
python3 -m src.main --test-config

# Test API connection
python3 -m src.main --test-api

# Test temperature sensor
python3 -m src.main --test-sensor

# Test brightness manager
python3 -m src.main --test-brightness

# Run with verbose logging
python3 -m src.main --verbose
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly on Raspberry Pi hardware
5. Submit a pull request

## License

[Add your license information here]

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Review service logs: `sudo journalctl -u fpp-temperature-controller`
3. Check the configuration file syntax
4. Verify system requirements are met

## Changelog

### Version 1.1.0
- **NEW**: Temperature-based brightness control system
- **NEW**: Each brightness level now has configurable temperature thresholds
- **NEW**: Continuous brightness adjustment based on real-time temperature
- **NEW**: Eliminated time-based brightness transitions
- **IMPROVED**: More responsive thermal management
- **IMPROVED**: Better logging and monitoring of brightness changes

### Version 1.0.0
- Initial release
- Complete Python application implementation
- Temperature monitoring with threshold detection and hysteresis
- Falcon Player API integration with stubbing support
- Automated action execution with configurable delays
- Systemd service integration
- Journald logging support
- Comprehensive testing and demo scripts
- Configuration management with validation
- Error handling and recovery mechanisms