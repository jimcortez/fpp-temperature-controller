#!/bin/bash

# FPP Temperature Controller Installation Script
# This script installs the temperature controller as a systemd service

set -e

# Configuration
SERVICE_NAME="fpp-temperature-controller"
SERVICE_USER="fpp-temp"
SERVICE_GROUP="fpp-temp"
INSTALL_DIR="/opt/fpp-temperature-controller"
CONFIG_DIR="/etc/fpp-temp"
LOG_DIR="/var/log/fpp-temp"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
JOURNALD_CONF="/etc/systemd/journald.conf.d/${SERVICE_NAME}.conf"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root"
        exit 1
    fi
}

# Check system requirements
check_requirements() {
    print_status "Checking system requirements..."
    
    # Check Python version
    if ! command -v python3.11 &> /dev/null; then
        print_error "Python 3.11 is required but not installed"
        print_status "Please install Python 3.11 first:"
        print_status "  sudo apt update && sudo apt install python3.11"
        exit 1
    fi
    
    # Check if running on Raspberry Pi
    if ! grep -q "Raspberry Pi" /proc/cpuinfo 2>/dev/null; then
        print_warning "This script is designed for Raspberry Pi. Continue anyway? (y/N)"
        read -r response
        if [[ ! "$response" =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
    
    print_status "System requirements check passed"
}

# Create service user and group
create_service_user() {
    print_status "Creating service user and group..."
    
    if ! getent group "$SERVICE_GROUP" >/dev/null 2>&1; then
        groupadd "$SERVICE_GROUP"
        print_status "Created group: $SERVICE_GROUP"
    fi
    
    if ! getent passwd "$SERVICE_USER" >/dev/null 2>&1; then
        useradd -r -g "$SERVICE_GROUP" -s /bin/false -d "$INSTALL_DIR" "$SERVICE_USER"
        print_status "Created user: $SERVICE_USER"
    fi
}

# Create directories
create_directories() {
    print_status "Creating installation directories..."
    
    mkdir -p "$INSTALL_DIR"
    mkdir -p "$CONFIG_DIR"
    mkdir -p "$LOG_DIR"
    
    # Set ownership
    chown "$SERVICE_USER:$SERVICE_GROUP" "$INSTALL_DIR"
    chown "$SERVICE_USER:$SERVICE_GROUP" "$CONFIG_DIR"
    chown "$SERVICE_USER:$SERVICE_GROUP" "$LOG_DIR"
    
    # Set permissions
    chmod 755 "$INSTALL_DIR"
    chmod 750 "$CONFIG_DIR"
    chmod 755 "$LOG_DIR"
    
    print_status "Directories created and permissions set"
}

# Install Python dependencies
install_dependencies() {
    print_status "Installing Python dependencies..."
    
    # Install system packages
    apt update
    apt install -y python3-pip python3-venv
    
    # Create virtual environment
    python3.11 -m venv "$INSTALL_DIR/venv"
    
    # Activate virtual environment and install packages
    source "$INSTALL_DIR/venv/bin/activate"
    pip install --upgrade pip
    
    # Install required dependencies
    pip install requests
    
    # Ask about optional dependencies
    print_status "Installing optional dependencies..."
    print_warning "psutil is an optional dependency for advanced system monitoring"
    print_status "The application will work without it, using REST API and local sensors instead"
    read -p "Install psutil for advanced system monitoring? (y/N): " -r response
    if [[ "$response" =~ ^[Yy]$ ]]; then
        pip install psutil
        print_status "psutil installed successfully"
    else
        print_status "Skipping psutil installation - basic functionality will work fine"
    fi
    
    print_status "Python dependencies installed"
}

# Install service files
install_service_files() {
    print_status "Installing systemd service file..."
    
    # Copy service file
    cp fpp-temperature-controller.service "$SERVICE_FILE"
    
    # Update paths in service file
    sed -i "s|/opt/fpp-temperature-controller|$INSTALL_DIR|g" "$SERVICE_FILE"
    sed -i "s|/etc/fpp-temp|$CONFIG_DIR|g" "$SERVICE_FILE"
    
    # Set proper permissions
    chmod 644 "$SERVICE_FILE"
    
    print_status "Systemd service file installed"
}

# Install journald configuration
install_journald_config() {
    print_status "Installing journald configuration..."
    
    # Create journald config directory if it doesn't exist
    mkdir -p /etc/systemd/journald.conf.d
    
    # Copy journald configuration
    cp fpp-temperature-controller.journald.conf "$JOURNALD_CONF"
    
    # Set proper permissions
    chmod 644 "$JOURNALD_CONF"
    
    print_status "Journald configuration installed"
}

# Create configuration template
create_config_template() {
    print_status "Creating configuration template..."
    
    cat > "$CONFIG_DIR/config.py" << 'EOF'
# FPP Temperature Controller Configuration
# Modify these settings according to your environment

# Temperature thresholds (in Fahrenheit)
TEMPERATURE_THRESHOLDS = {
    'critical': 130.0,  # Stop everything on FPP
    'warning': 120.0,   # Enable brightness control
}

# Hysteresis settings (prevents rapid threshold crossing)
HYSTERESIS = {
    'critical': 5.0,    # Must drop 5°F below 130°F to restart
    'warning': 3.0,     # Must drop 3°F below 120°F to disable processor
}

# Falcon Player API settings
FPP_API = {
    'base_url': 'http://localhost:32320',  # Default FPP API URL
    'username': 'your_username',           # FPP API username
    'password': 'your_password',           # FPP API password
    'timeout': 30,                         # API timeout in seconds
    'retry_attempts': 3,                   # Number of retry attempts
}

# Temperature sensor settings
TEMPERATURE_SENSOR = {
    'type': 'linux_thermal',               # 'linux_thermal', 'gpio', or 'file'
    'source': '/sys/class/thermal/thermal_zone0/temp',  # Default thermal zone
    'polling_interval': 5,                 # Polling interval in seconds
    'unit': 'fahrenheit',                  # 'fahrenheit' or 'celsius'
}

# Logging settings
LOGGING = {
    'level': 'INFO',                       # DEBUG, INFO, WARNING, ERROR, CRITICAL
    'file': '/var/log/fpp-temp/temperature.log',
    'max_size': 10 * 1024 * 1024,         # 10MB
    'backup_count': 5,
}

# Action settings
ACTIONS = {
    'enable_delay': 30,                    # Delay before enabling output processor (seconds)
    'disable_delay': 10,                   # Delay before disabling output processor (seconds)
    'playlist_restart_delay': 5,           # Delay before restarting playlist (seconds)
}
EOF
    
    # Set proper ownership and permissions
    chown "$SERVICE_USER:$SERVICE_GROUP" "$CONFIG_DIR/config.py"
    chmod 640 "$CONFIG_DIR/config.py"
    
    print_status "Configuration template created at $CONFIG_DIR/config.py"
}

# Enable and start service
enable_service() {
    print_status "Enabling and starting service..."
    
    # Reload systemd daemon
    systemctl daemon-reload
    
    # Reload journald configuration
    systemctl reload systemd-journald
    
    # Enable service
    systemctl enable "$SERVICE_NAME"
    
    # Start service
    systemctl start "$SERVICE_NAME"
    
    # Check service status
    if systemctl is-active --quiet "$SERVICE_NAME"; then
        print_status "Service started successfully"
    else
        print_error "Service failed to start"
        systemctl status "$SERVICE_NAME"
        exit 1
    fi
}

# Display installation summary
show_summary() {
    echo
    echo "=========================================="
    echo "Installation Complete!"
    echo "=========================================="
    echo
    echo "Service Name: $SERVICE_NAME"
    echo "Installation Directory: $INSTALL_DIR"
    echo "Configuration Directory: $CONFIG_DIR"
    echo "Log Directory: $LOG_DIR"
    echo
    echo "Next Steps:"
    echo "1. Edit configuration file: $CONFIG_DIR/config.py"
    echo "2. Update Falcon Player API credentials"
    echo "3. Configure temperature sensor settings"
    echo "4. Restart service: sudo systemctl restart $SERVICE_NAME"
    echo
    echo "Useful Commands:"
    echo "  Check service status: sudo systemctl status $SERVICE_NAME"
    echo "  View logs: sudo journalctl -u $SERVICE_NAME -f"
    echo "  Stop service: sudo systemctl stop $SERVICE_NAME"
    echo "  Disable service: sudo systemctl disable $SERVICE_NAME"
    echo
    echo "Configuration file location: $CONFIG_DIR/config.py"
    echo "Service file location: $SERVICE_FILE"
    echo "Journald config: $JOURNALD_CONF"
    echo
}

# Main installation function
main() {
    echo "FPP Temperature Controller Installation Script"
    echo "============================================="
    echo
    
    check_root
    check_requirements
    create_service_user
    create_directories
    install_dependencies
    install_service_files
    install_journald_config
    create_config_template
    enable_service
    show_summary
}

# Run main function
main "$@"
