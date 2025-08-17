#!/usr/bin/env python3
"""
Main application entry point for FPP Temperature Controller.

This module orchestrates all components and provides the main application loop
for temperature monitoring and action execution.
"""

import os
import sys
import time
import signal
import logging
import logging.handlers
from typing import Optional
from pathlib import Path

from .config import get_config, ConfigurationError
from .temperature_monitor import TemperatureMonitor, TemperatureReading, ThresholdEvent
from .action_handler import ActionHandler
from .fpp_client import FPPAPIClient
from .brightness_manager import BrightnessManager


class FPPTemperatureController:
    """Main application class for FPP Temperature Controller."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the temperature controller application.
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.running = False
        self.shutdown_requested = False
        
        # Initialize components
        self.config = None
        self.temperature_monitor = None
        self.action_handler = None
        self.fpp_client = None
        self.brightness_manager = None
        
        # Setup logging
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Setup signal handlers
        self._setup_signal_handlers()
        
        self.logger.info("FPP Temperature Controller initializing...")
    
    def _setup_logging(self):
        """Setup logging configuration."""
        try:
            # Get logging configuration
            config = get_config(self.config_path)
            logging_config = config.get_logging_config()
            
            # Create log directory if it doesn't exist
            log_file = logging_config.get('file', './logs/temperature.log')
            log_dir = os.path.dirname(log_file)
            os.makedirs(log_dir, exist_ok=True)
            
            # Setup logging format
            log_format = logging_config.get('format', 
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            formatter = logging.Formatter(log_format)
            
            # Setup file handler with rotation
            max_size_mb = logging_config.get('max_size_mb', 10)
            backup_count = logging_config.get('backup_count', 5)
            
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=max_size_mb * 1024 * 1024,
                backupCount=backup_count
            )
            file_handler.setFormatter(formatter)
            
            # Setup console handler
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            
            # Setup root logger
            root_logger = logging.getLogger()
            root_logger.setLevel(getattr(logging, logging_config.get('level', 'INFO')))
            root_logger.addHandler(file_handler)
            root_logger.addHandler(console_handler)
            
            # Remove duplicate handlers
            root_logger.handlers = root_logger.handlers[:2]
            
        except Exception as e:
            # Fallback logging setup if configuration fails
            try:
                # Try to create a local logs directory
                local_log_dir = './logs'
                os.makedirs(local_log_dir, exist_ok=True)
                local_log_file = os.path.join(local_log_dir, 'temperature.log')
                
                logging.basicConfig(
                    level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    handlers=[
                        logging.StreamHandler(sys.stdout),
                        logging.FileHandler(local_log_file)
                    ]
                )
                logging.error(f"Failed to setup logging from configuration: {e}")
            except Exception as fallback_error:
                # If even the fallback fails, just use console logging
                logging.basicConfig(
                    level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)]
                )
                logging.error(f"Failed to setup logging from configuration: {e}")
                logging.error(f"Fallback logging also failed: {fallback_error}")
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        signal_name = signal.Signals(signum).name
        self.logger.info(f"Received signal {signal_name}, initiating shutdown...")
        self.shutdown_requested = True
    
    def initialize(self):
        """Initialize all application components."""
        try:
            # Load configuration
            self.config = get_config(self.config_path)
            self.logger.info("Configuration loaded successfully")
            
            # Test FPP API connection
            self.fpp_client = FPPAPIClient(self.config_path)
            if not self.fpp_client.test_connection():
                self.logger.warning("FPP API connection test failed - continuing with stubbed mode if enabled")
            
            # Initialize temperature monitor
            self.temperature_monitor = TemperatureMonitor(self.config_path)
            self.logger.info("Temperature monitor initialized")
            
            # Initialize action handler
            self.action_handler = ActionHandler(self.config_path)
            self.logger.info("Action handler initialized")
            
            # Initialize brightness manager
            self.brightness_manager = BrightnessManager(self.config_path)
            self.logger.info("Brightness manager initialized")

            # Synchronize brightness manager with FPP
            if self.brightness_manager.sync_with_fpp():
                self.logger.info("Brightness manager synchronized with FPP")
            else:
                self.logger.warning("Failed to synchronize brightness manager with FPP")
            
            self.logger.info("All components initialized successfully")
            return True
            
        except ConfigurationError as e:
            self.logger.error(f"Configuration error: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Initialization error: {e}")
            return False
    
    def _temperature_callback(self, reading: TemperatureReading, event: Optional[ThresholdEvent]):
        """
        Callback function for temperature readings and threshold events.
        
        Args:
            reading: Temperature reading data
            event: Threshold event if threshold was crossed
        """
        try:
            # Always check if brightness needs adjustment based on current temperature
            if self.brightness_manager:
                recommended_level = self.brightness_manager.get_recommended_brightness_level(reading.temperature)
                current_level = self.brightness_manager.get_current_brightness_level()
                
                if recommended_level and recommended_level != current_level:
                    self.logger.info(f"Temperature {reading.temperature:.1f}°F requires brightness change: "
                                   f"{current_level.value if current_level else 'None'} → {recommended_level.value}")
                    
                    success = self.brightness_manager.activate_brightness_level(recommended_level)
                    if success:
                        self.logger.info(f"Brightness adjusted to {recommended_level.value} for temperature {reading.temperature:.1f}°F")
                    else:
                        self.logger.warning(f"Failed to adjust brightness to {recommended_level.value}")
                elif recommended_level:
                    self.logger.debug(f"Temperature {reading.temperature:.1f}°F: brightness level {recommended_level.value} is already active")
            
            if event:
                self.logger.info(f"Temperature threshold event: {event.threshold_type} "
                               f"at {reading.temperature:.1f}°F")
                
                # Handle the threshold event
                action_id = self.action_handler.handle_threshold_event(event)
                
                if action_id:
                    self.logger.info(f"Action scheduled with ID: {action_id}")
                else:
                    self.logger.debug("No action scheduled for this event")
            
            # Temperature is now logged in the monitor, no need to log here
            
        except Exception as e:
            self.logger.error(f"Error in temperature callback: {e}")
    
    def run(self):
        """Main application loop."""
        if not self.initialize():
            self.logger.error("Failed to initialize application")
            return 1
        
        self.logger.info("Starting FPP Temperature Controller...")
        self.running = True
        
        try:
            # Start temperature monitoring
            self.temperature_monitor.monitor_temperature(self._temperature_callback)
            
        except KeyboardInterrupt:
            self.logger.info("Received keyboard interrupt")
        except Exception as e:
            self.logger.error(f"Unexpected error in main loop: {e}")
            return 1
        finally:
            self.shutdown()
        
        return 0
    
    def shutdown(self):
        """Gracefully shutdown the application."""
        if not self.running:
            return
        
        self.logger.info("Shutting down FPP Temperature Controller...")
        self.running = False
        
        try:
            # Cleanup action handler
            if self.action_handler:
                self.action_handler.cleanup()
                self.logger.info("Action handler cleaned up")
            
            # Close FPP client
            if self.fpp_client:
                self.fpp_client.close()
                self.logger.info("FPP API client closed")
            
            # Clear any pending actions
            if self.action_handler:
                self.action_handler.clear_completed_actions(max_age_hours=0)
            
            # Close brightness manager
            if self.brightness_manager:
                self.brightness_manager.cleanup()
                self.logger.info("Brightness manager cleaned up")
            
            self.logger.info("Shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")


def main():
    """Main entry point for the application."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="FPP Temperature Controller - Automated temperature-based control for Falcon Player"
    )
    parser.add_argument(
        '--config', '-c',
        help='Path to configuration file (default: /etc/fpp-temp/config.py)',
        default=None
    )
    parser.add_argument(
        '--test-config',
        action='store_true',
        help='Test configuration file and exit'
    )
    parser.add_argument(
        '--test-api',
        action='store_true',
        help='Test FPP API connection and exit'
    )
    parser.add_argument(
        '--test-sensor',
        action='store_true',
        help='Test temperature sensor and exit'
    )
    parser.add_argument(
        '--test-brightness',
        action='store_true',
        help='Test brightness manager and exit'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Set verbose logging if requested
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Create controller instance
    controller = FPPTemperatureController(args.config)
    
    try:
        if args.test_config:
            # Test configuration
            try:
                config = get_config(args.config)
                print("✓ Configuration file is valid")
                print(f"Temperature thresholds: {config.get_threshold_info()}")
                print(f"API stubbing enabled: {config.is_stubbing_enabled()}")
                return 0
            except Exception as e:
                print(f"✗ Configuration error: {e}")
                return 1
        
        elif args.test_api:
            # Test API connection
            try:
                if controller.initialize():
                    if controller.fpp_client.test_connection():
                        print("✓ FPP API connection successful")
                        return 0
                    else:
                        print("✗ FPP API connection failed")
                        return 1
                else:
                    print("✗ Failed to initialize application")
                    return 1
            except Exception as e:
                print(f"✗ API test error: {e}")
                return 1
        
        elif args.test_sensor:
            # Test temperature sensor
            try:
                if controller.initialize():
                    reading = controller.temperature_monitor.read_temperature()
                    print(f"✓ Temperature sensor working: {reading.temperature:.1f}°F")
                    print(f"Source: {reading.source}")
                    return 0
                else:
                    print("✗ Failed to initialize application")
                    return 1
            except Exception as e:
                print(f"✗ Sensor test error: {e}")
                return 1
        
        elif args.test_brightness:
            # Test brightness manager
            try:
                if controller.initialize():
                    if controller.brightness_manager.sync_with_fpp():
                        print("✓ Brightness manager synchronized with FPP")
                        
                        # Test temperature-based brightness selection
                        print("\nTesting temperature-based brightness selection:")
                        test_temps = [90, 100, 110, 120, 130]
                        for temp in test_temps:
                            recommended = controller.brightness_manager.get_recommended_brightness_level(temp)
                            current = controller.brightness_manager.get_current_brightness_level()
                            print(f"  {temp}°F: {recommended.value if recommended else 'None'} "
                                  f"(current: {current.value if current else 'None'})")
                        
                        # Show temperature thresholds
                        thresholds = controller.brightness_manager.get_temperature_thresholds()
                        print(f"\nTemperature thresholds: {thresholds}")
                        
                        return 0
                    else:
                        print("✗ Failed to synchronize brightness manager with FPP")
                        return 1
                else:
                    print("✗ Failed to initialize application")
                    return 1
            except Exception as e:
                print(f"✗ Brightness manager test error: {e}")
                return 1
        
        else:
            # Run the main application
            return controller.run()
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        return 0
    except Exception as e:
        print(f"Application error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
