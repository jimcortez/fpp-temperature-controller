# FPP Temperature Controller Makefile
# Provides convenient shortcuts for common operations

.PHONY: help install uninstall test demo clean lint format check

# Default target
help:
	@echo "FPP Temperature Controller - Available Commands"
	@echo "=============================================="
	@echo ""
	@echo "Development:"
	@echo "  test        - Run all component tests"
	@echo "  demo        - Run interactive demonstration"
	@echo "  lint        - Check code style (requires flake8)"
	@echo "  format      - Format code (requires black)"
	@echo "  check       - Run all checks (test + lint)"
	@echo ""
	@echo "Installation:"
	@echo "  install     - Install as system service"
	@echo "  uninstall   - Remove system service"
	@echo ""
	@echo "Testing:"
	@echo "  test-config - Test configuration file"
	@echo "  test-api    - Test FPP API connection"
	@echo "  test-sensor - Test temperature sensor"
	@echo "  test-no-psutil - Test application without psutil dependency"
	@echo ""
	@echo "Utilities:"
	@echo "  clean       - Remove temporary files"
	@echo "  help        - Show this help message"

# Development commands
test:
	@echo "Running component tests..."
	python3 test_app.py

demo:
	@echo "Running interactive demonstration..."
	python3 demo.py

lint:
	@echo "Checking code style..."
	@if command -v flake8 >/dev/null 2>&1; then \
		flake8 src/ --max-line-length=100 --ignore=E203,W503; \
	else \
		echo "flake8 not found. Install with: pip install flake8"; \
		exit 1; \
	fi

format:
	@echo "Formatting code..."
	@if command -v black >/dev/null 2>&1; then \
		black src/ --line-length=100; \
	else \
		echo "black not found. Install with: pip install black"; \
		exit 1; \
	fi

check: test lint
	@echo "All checks passed!"

# Installation commands
install:
	@echo "Installing FPP Temperature Controller..."
	sudo ./install.sh

uninstall:
	@echo "Uninstalling FPP Temperature Controller..."
	sudo ./uninstall.sh

# Testing commands
test-config:
	@echo "Testing configuration..."
	python3 -m src.main --test-config

test-api:
	@echo "Testing FPP API connection..."
	python3 -m src.main --test-api

test-sensor:
	@echo "Testing temperature sensor..."
	python3 -m src.main --test-sensor

test-no-psutil:
	@echo "Testing application without psutil dependency..."
	python3 test_no_psutil.py

# Utility commands
clean:
	@echo "Cleaning temporary files..."
	rm -f /tmp/demo_temp.txt /tmp/demo_temp.log
	rm -f /tmp/test_temp.log
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	@echo "Cleanup completed!"

# Service management shortcuts
start:
	@echo "Starting FPP Temperature Controller service..."
	sudo systemctl start fpp-temperature-controller

stop:
	@echo "Stopping FPP Temperature Controller service..."
	sudo systemctl stop fpp-temperature-controller

restart:
	@echo "Restarting FPP Temperature Controller service..."
	sudo systemctl restart fpp-temperature-controller

status:
	@echo "FPP Temperature Controller service status:"
	sudo systemctl status fpp-temperature-controller

logs:
	@echo "Showing FPP Temperature Controller logs:"
	sudo journalctl -u fpp-temperature-controller -f

# Development environment setup
setup-dev:
	@echo "Setting up development environment..."
	python3 -m pip install --user requests
	@echo "Installing optional dependencies..."
	@read -p "Install psutil for advanced system monitoring? (y/N): " response; \
	if [[ "$$response" =~ ^[Yy]$ ]]; then \
		python3 -m pip install --user psutil; \
		echo "psutil installed successfully"; \
	else \
		echo "Skipping psutil - basic functionality will work fine"; \
	fi
	@echo "Development environment setup completed!"

# Quick validation
validate: test-config test-api test-sensor
	@echo "All validation tests passed!"

# Show current project status
status-dev:
	@echo "FPP Temperature Controller - Development Status"
	@echo "=============================================="
	@echo "Python version: $(shell python3 --version)"
	@echo "Required dependencies: $(shell python3 -c 'import requests; print("✓ requests")' 2>/dev/null || echo "✗ requests")"
	@echo "Optional dependencies: $(shell python3 -c 'import psutil; print("✓ psutil")' 2>/dev/null || echo "✗ psutil (optional)")"
	@echo "Source files: $(shell find src/ -name "*.py" | wc -l) Python files"
	@echo "Configuration: $(shell if [ -f /etc/fpp-temp/config.py ]; then echo "✓ Installed"; else echo "✗ Not installed"; fi)"
	@echo "Service: $(shell if systemctl is-active --quiet fpp-temperature-controller 2>/dev/null; then echo "✓ Running"; else echo "✗ Not running"; fi)"
