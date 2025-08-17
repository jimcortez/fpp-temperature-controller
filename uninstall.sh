#!/bin/bash

# FPP Temperature Controller Uninstall Script
# This script removes the temperature controller service and all associated files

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

# Stop and disable service
stop_service() {
    print_status "Stopping and disabling service..."
    
    if systemctl is-active --quiet "$SERVICE_NAME"; then
        systemctl stop "$SERVICE_NAME"
        print_status "Service stopped"
    fi
    
    if systemctl is-enabled --quiet "$SERVICE_NAME"; then
        systemctl disable "$SERVICE_NAME"
        print_status "Service disabled"
    fi
}

# Remove service files
remove_service_files() {
    print_status "Removing service files..."
    
    if [[ -f "$SERVICE_FILE" ]]; then
        rm -f "$SERVICE_FILE"
        print_status "Removed service file: $SERVICE_FILE"
    fi
    
    if [[ -f "$JOURNALD_CONF" ]]; then
        rm -f "$JOURNALD_CONF"
        print_status "Removed journald config: $JOURNALD_CONF"
    fi
    
    # Reload systemd daemon
    systemctl daemon-reload
    print_status "Systemd daemon reloaded"
}

# Remove installation directories
remove_directories() {
    print_status "Removing installation directories..."
    
    if [[ -d "$INSTALL_DIR" ]]; then
        rm -rf "$INSTALL_DIR"
        print_status "Removed installation directory: $INSTALL_DIR"
    fi
    
    if [[ -d "$CONFIG_DIR" ]]; then
        rm -rf "$CONFIG_DIR"
        print_status "Removed configuration directory: $CONFIG_DIR"
    fi
    
    if [[ -d "$LOG_DIR" ]]; then
        rm -rf "$LOG_DIR"
        print_status "Removed log directory: $LOG_DIR"
    fi
}

# Remove service user and group
remove_service_user() {
    print_status "Removing service user and group..."
    
    if getent passwd "$SERVICE_USER" >/dev/null 2>&1; then
        userdel "$SERVICE_USER"
        print_status "Removed user: $SERVICE_USER"
    fi
    
    if getent group "$SERVICE_GROUP" >/dev/null 2>&1; then
        groupdel "$SERVICE_GROUP"
        print_status "Removed group: $SERVICE_GROUP"
    fi
}

# Clean up systemd journal
cleanup_journal() {
    print_status "Cleaning up systemd journal..."
    
    # Remove service logs from journal
    journalctl --vacuum-time=1s --unit="$SERVICE_NAME" >/dev/null 2>&1 || true
    print_status "Journal cleaned up"
}

# Display uninstall summary
show_summary() {
    echo
    echo "=========================================="
    echo "Uninstall Complete!"
    echo "=========================================="
    echo
    echo "Removed:"
    echo "  - Service: $SERVICE_NAME"
    echo "  - Installation directory: $INSTALL_DIR"
    echo "  - Configuration directory: $CONFIG_DIR"
    echo "  - Log directory: $LOG_DIR"
    echo "  - Service user: $SERVICE_USER"
    echo "  - Service group: $SERVICE_GROUP"
    echo
    echo "Note: If you want to reinstall, you can run install.sh again"
    echo
}

# Main uninstall function
main() {
    echo "FPP Temperature Controller Uninstall Script"
    echo "==========================================="
    echo
    
    print_warning "This will completely remove the temperature controller service and all associated files."
    print_warning "All configuration and logs will be lost!"
    echo
    read -p "Are you sure you want to continue? (y/N): " -r response
    echo
    
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        print_status "Uninstall cancelled"
        exit 0
    fi
    
    check_root
    stop_service
    remove_service_files
    remove_directories
    remove_service_user
    cleanup_journal
    show_summary
}

# Run main function
main "$@"
