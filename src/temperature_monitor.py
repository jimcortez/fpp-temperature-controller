#!/usr/bin/env python3
"""
Temperature monitoring for FPP Temperature Controller.

This module handles temperature sensor reading, threshold detection,
and provides temperature data to the main application.
"""

import os
import time
import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

from .config import get_config


class TemperatureUnit(Enum):
    """Temperature unit enumeration."""
    CELSIUS = "celsius"
    FAHRENHEIT = "fahrenheit"


class ThresholdState(Enum):
    """Threshold crossing state enumeration."""
    NORMAL = "normal"
    WARNING_RISING = "warning_rising"
    WARNING_FALLING = "warning_falling"
    CRITICAL_RISING = "critical_rising"
    CRITICAL_FALLING = "critical_falling"


@dataclass
class TemperatureReading:
    """Temperature reading data structure."""
    temperature: float
    unit: TemperatureUnit
    timestamp: float
    source: str
    raw_value: Optional[str] = None


@dataclass
class ThresholdEvent:
    """Threshold crossing event data structure."""
    threshold_type: str
    state: ThresholdState
    temperature: float
    timestamp: float
    previous_state: ThresholdState
    hysteresis_applied: bool = False


class TemperatureSensorError(Exception):
    """Raised when there's a temperature sensor error."""
    pass


class TemperatureMonitor:
    """Temperature monitoring and threshold detection class."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize temperature monitor.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = get_config(config_path)
        self.logger = logging.getLogger(__name__)
        
        # Temperature state tracking
        self.current_temperature = 0.0
        self.previous_temperature = None  # Track previous temperature for logging
        self.current_state = ThresholdState.NORMAL
        self.last_threshold_event = None
        self.last_action_time = 0.0
        
        # Sensor configuration
        self.sensor_config = self.config.get_sensor_config()
        self.sensor_type = self.sensor_config.get('type', 'linux_thermal')
        self.primary_source = self.sensor_config.get('source')
        self.fallback_sources = self.sensor_config.get('fallback_sources', [])
        self.polling_interval = self.sensor_config.get('polling_interval', 5)
        self.unit = TemperatureUnit(self.sensor_config.get('unit', 'fahrenheit'))
        
        # FPP API client for API-based temperature reading
        self.fpp_client = None
        if self.sensor_type == 'fpp_api':
            try:
                from .fpp_client import FPPAPIClient
                self.fpp_client = FPPAPIClient(config_path)
                self.logger.info("FPP API client initialized for temperature reading")
            except ImportError:
                self.logger.warning("FPP API client not available, falling back to local sensors")
                self.sensor_type = 'linux_thermal'
        
        # Threshold configuration
        self.thresholds = self.config.get('temperature_thresholds', {})
        self.critical_threshold = self.thresholds.get('critical', 130.0)
        self.warning_threshold = self.thresholds.get('warning', 120.0)
        self.hysteresis = self.thresholds.get('hysteresis', 5.0)
        
        # Actions configuration
        self.actions_config = self.config.get_actions_config()
        self.cooldown_period = self.actions_config.get('cooldown_period', 60)
        
        self.logger.info(f"Temperature monitor initialized with sensor type: {self.sensor_type}")
        self.logger.info(f"Temperature thresholds: critical={self.critical_threshold}°F, "
                        f"warning={self.warning_threshold}°F, "
                        f"hysteresis={self.hysteresis}°F")
    
    def read_temperature(self) -> TemperatureReading:
        """
        Read temperature from the configured sensor source.
        
        Returns:
            TemperatureReading object with current temperature data
            
        Raises:
            TemperatureSensorError: If temperature cannot be read from any source
        """
        if self.fpp_client:
            try:
                temperature = self.fpp_client.get_temperature_from_status()
                if temperature is not None:
                    return TemperatureReading(
                        temperature=temperature,
                        unit=TemperatureUnit.FAHRENHEIT,  # FPP API returns Celsius, converted to Fahrenheit
                        timestamp=time.time(),
                        source="FPP API (/api/system/status)",
                        raw_value=str(temperature)
                    )
                else:
                    raise TemperatureSensorError("No temperature data available from FPP API")
            except Exception as e:
                raise TemperatureSensorError(f"Failed to read temperature from FPP API: {e}")
        else:
            # Try primary source first
            try:
                return self._read_from_source(self.primary_source)
            except TemperatureSensorError as e:
                self.logger.warning(f"Failed to read from primary source {self.primary_source}: {e}")
                
                # Try fallback sources
                for fallback_source in self.fallback_sources:
                    try:
                        return self._read_from_source(fallback_source)
                    except TemperatureSensorError as e2:
                        self.logger.warning(f"Failed to read from fallback source {fallback_source}: {e2}")
                
                # All sources failed
                raise TemperatureSensorError(f"Failed to read temperature from all sources: {e}")
    
    def _read_from_source(self, source: str) -> TemperatureReading:
        """
        Read temperature from a specific source.
        
        Args:
            source: Path to temperature source file
            
        Returns:
            TemperatureReading object
            
        Raises:
            TemperatureSensorError: If temperature cannot be read
        """
        try:
            if not os.path.exists(source):
                raise TemperatureSensorError(f"Source file does not exist: {source}")
            
            with open(source, 'r') as f:
                raw_value = f.read().strip()
            
            if not raw_value:
                raise TemperatureSensorError(f"Empty temperature value from {source}")
            
            # Parse temperature value (usually in millidegrees Celsius)
            try:
                temp_celsius = float(raw_value) / 1000.0
            except ValueError:
                # Try direct value if not in millidegrees
                temp_celsius = float(raw_value)
            
            # Convert to Fahrenheit if needed
            if self.unit == TemperatureUnit.FAHRENHEIT:
                temperature = (temp_celsius * 9/5) + 32
            else:
                temperature = temp_celsius
            
            return TemperatureReading(
                temperature=temperature,
                unit=self.unit,
                timestamp=time.time(),
                source=source,
                raw_value=raw_value
            )
            
        except (IOError, OSError) as e:
            raise TemperatureSensorError(f"IO error reading {source}: {e}")
        except ValueError as e:
            raise TemperatureSensorError(f"Invalid temperature value from {source}: {e}")
    
    def check_thresholds(self, temperature: float) -> Optional[ThresholdEvent]:
        """
        Check if temperature crosses any thresholds.
        
        Args:
            temperature: Current temperature reading
            
        Returns:
            ThresholdEvent if threshold crossed, None otherwise
        """
        previous_state = self.current_state
        new_state = self._determine_state(temperature)
        
        # Check if state changed
        if new_state != previous_state:
            # Apply hysteresis to prevent rapid oscillations
            if self._should_apply_hysteresis(previous_state, new_state, temperature):
                self.logger.debug(f"Hysteresis applied: preventing state change from {previous_state} to {new_state}")
                return None
            
            # Check cooldown period
            if self._is_in_cooldown():
                self.logger.debug(f"Cooldown period active: ignoring threshold event")
                return None
            
            # Create threshold event
            event = ThresholdEvent(
                threshold_type=self._get_threshold_type(new_state),
                state=new_state,
                temperature=temperature,
                timestamp=time.time(),
                previous_state=previous_state,
                hysteresis_applied=False
            )
            
            # Update state and timing
            self.current_state = new_state
            self.last_threshold_event = event
            self.last_action_time = time.time()
            
            self.logger.info(f"Threshold crossed: {previous_state} -> {new_state} "
                           f"at {temperature:.1f}°F")
            
            return event
        
        return None
    
    def _determine_state(self, temperature: float) -> ThresholdState:
        """
        Determine the current threshold state based on temperature.
        
        Args:
            temperature: Current temperature reading
            
        Returns:
            ThresholdState enumeration value
        """
        if temperature >= self.critical_threshold:
            return ThresholdState.CRITICAL_RISING
        elif temperature >= self.warning_threshold:
            return ThresholdState.WARNING_RISING
        elif temperature <= (self.warning_threshold - self.hysteresis):
            if self.current_state in [ThresholdState.WARNING_RISING, ThresholdState.CRITICAL_RISING]:
                return ThresholdState.WARNING_FALLING
            else:
                return ThresholdState.NORMAL
        elif temperature <= (self.critical_threshold - self.hysteresis):
            if self.current_state == ThresholdState.CRITICAL_RISING:
                return ThresholdState.CRITICAL_FALLING
            else:
                return ThresholdState.WARNING_FALLING
        else:
            return ThresholdState.NORMAL
    
    def _should_apply_hysteresis(self, previous_state: ThresholdState, 
                                new_state: ThresholdState, temperature: float) -> bool:
        """
        Determine if hysteresis should be applied to prevent rapid state changes.
        
        Args:
            previous_state: Previous threshold state
            new_state: New threshold state
            temperature: Current temperature reading
            
        Returns:
            True if hysteresis should be applied
        """
        # Only apply hysteresis for falling transitions
        if new_state in [ThresholdState.WARNING_FALLING, ThresholdState.CRITICAL_FALLING]:
            if previous_state in [ThresholdState.WARNING_RISING, ThresholdState.CRITICAL_RISING]:
                # Check if temperature is still above the threshold minus hysteresis
                if new_state == ThresholdState.WARNING_FALLING:
                    return temperature > (self.warning_threshold - self.hysteresis)
                elif new_state == ThresholdState.CRITICAL_FALLING:
                    return temperature > (self.critical_threshold - self.hysteresis)
        
        return False
    
    def _get_threshold_type(self, state: ThresholdState) -> str:
        """
        Get threshold type string from state.
        
        Args:
            state: Threshold state
            
        Returns:
            Threshold type string
        """
        if state == ThresholdState.CRITICAL_RISING:
            return "critical_rising"
        elif state == ThresholdState.CRITICAL_FALLING:
            return "critical_falling"
        elif state == ThresholdState.WARNING_RISING:
            return "warning_rising"
        elif state == ThresholdState.WARNING_FALLING:
            return "warning_falling"
        else:
            return "normal"
    
    def _is_in_cooldown(self) -> bool:
        """
        Check if system is in cooldown period.
        
        Returns:
            True if cooldown period is active
        """
        if self.last_action_time == 0:
            return False
        
        time_since_last_action = time.time() - self.last_action_time
        return time_since_last_action < self.cooldown_period
    
    def get_current_state(self) -> ThresholdState:
        """Get current threshold state."""
        return self.current_state
    
    def get_current_temperature(self) -> float:
        """Get current temperature reading."""
        return self.current_temperature
    
    def get_threshold_info(self) -> Dict[str, float]:
        """Get threshold information."""
        return {
            'critical': self.critical_threshold,
            'warning': self.warning_threshold,
            'hysteresis': self.hysteresis,
            'current': self.current_temperature
        }
    
    def update_configuration(self):
        """Reload configuration and update thresholds."""
        self.config.reload()
        
        # Update thresholds
        self.thresholds = self.config.get('temperature_thresholds', {})
        self.critical_threshold = self.thresholds.get('critical', 130.0)
        self.warning_threshold = self.thresholds.get('warning', 120.0)
        self.hysteresis = self.thresholds.get('hysteresis', 5.0)
        
        # Update sensor config
        self.sensor_config = self.config.get_sensor_config()
        self.sensor_type = self.sensor_config.get('type', 'linux_thermal')
        self.primary_source = self.sensor_config.get('source')
        self.fallback_sources = self.sensor_config.get('fallback_sources', [])
        self.polling_interval = self.sensor_config.get('polling_interval', 5)
        
        # Update actions config
        self.actions_config = self.config.get_actions_config()
        self.cooldown_period = self.actions_config.get('cooldown_period', 60)
        
        self.logger.info("Configuration updated")
    
    def monitor_temperature(self, callback=None):
        """
        Start continuous temperature monitoring.
        
        Args:
            callback: Optional callback function to call with temperature readings
        """
        self.logger.info("Starting temperature monitoring...")
        
        try:
            while True:
                try:
                    # Read temperature
                    reading = self.read_temperature()
                    
                    # Log temperature change
                    if self.previous_temperature is not None:
                        temp_change = reading.temperature - self.previous_temperature
                        change_symbol = "+" if temp_change >= 0 else ""
                        self.logger.info(f"Temperature: {self.previous_temperature:.1f}°F → {reading.temperature:.1f}°F "
                                       f"({change_symbol}{temp_change:.1f}°F) from {reading.source}")
                    else:
                        self.logger.info(f"Temperature: {reading.temperature:.1f}°F (initial reading) from {reading.source}")
                    
                    # Update temperature tracking
                    self.previous_temperature = self.current_temperature
                    self.current_temperature = reading.temperature
                    
                    # Check thresholds
                    event = self.check_thresholds(reading.temperature)
                    
                    # Call callback if provided
                    if callback and callable(callback):
                        callback(reading, event)
                    
                    # Wait for next reading
                    time.sleep(self.polling_interval)
                    
                except TemperatureSensorError as e:
                    self.logger.error(f"Temperature reading error: {e}")
                    time.sleep(self.polling_interval)
                    
        except KeyboardInterrupt:
            self.logger.info("Temperature monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Unexpected error in temperature monitoring: {e}")
            raise
