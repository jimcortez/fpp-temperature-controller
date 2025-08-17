#!/usr/bin/env python3
"""
Brightness manager for FPP Temperature Controller.

This module manages the brightness output processors based on temperature thresholds,
ensuring only one processor is active at a time and implementing the temperature-based
brightness selection logic.
"""

import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum

from .config import get_config
from .fpp_client import FPPAPIClient, APIResponseStatus


class BrightnessLevel(Enum):
    """Brightness level enumeration."""
    LEVEL_25 = "sphere_brightness_25"
    LEVEL_50 = "sphere_brightness_50"
    LEVEL_75 = "sphere_brightness_75"
    LEVEL_100 = "sphere_brightness_100"


@dataclass
class BrightnessProcessor:
    """Brightness processor configuration."""
    name: str
    description: str
    brightness: int
    start: int
    count: int
    gamma: float
    temperature_threshold: float
    active: bool = False


class BrightnessManager:
    """Manages brightness output processors based on temperature."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize brightness manager.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = get_config(config_path)
        self.logger = logging.getLogger(__name__)
        
        # FPP API client
        self.fpp_client = FPPAPIClient(config_path)
        
        # Brightness processor configuration
        self.processors_config = self.config.get_brightness_processors_config()
        self.processors = self._initialize_processors()
        
        # Current active processor
        self.current_active_processor = None
        
        # Brightness level order (from highest to lowest)
        self.brightness_levels = [
            BrightnessLevel.LEVEL_100,
            BrightnessLevel.LEVEL_75,
            BrightnessLevel.LEVEL_50,
            BrightnessLevel.LEVEL_25
        ]
        
        self.logger.info("Brightness manager initialized")
        self.logger.info(f"Available processors: {list(self.processors.keys())}")
    
    def _initialize_processors(self) -> Dict[str, BrightnessProcessor]:
        """Initialize brightness processors from configuration."""
        processors = {}
        
        for name, config in self.processors_config.items():
            processor = BrightnessProcessor(
                name=name,
                description=config.get('description', name),
                brightness=config.get('brightness', 100),
                start=config.get('start', 1),
                count=config.get('count', 10),
                gamma=config.get('gamma', 1.0),
                temperature_threshold=config.get('temperature_threshold', 0.0) # Initialize new field
            )
            processors[name] = processor
        
        return processors
    
    def get_current_brightness_level(self) -> Optional[BrightnessLevel]:
        """
        Get the currently active brightness level.
        
        Returns:
            Current brightness level or None if none active
        """
        return self.current_active_processor
    
    def get_processor_config(self, level: BrightnessLevel) -> Optional[BrightnessProcessor]:
        """
        Get processor configuration for a specific brightness level.
        
        Args:
            level: Brightness level
            
        Returns:
            Processor configuration or None if not found
        """
        return self.processors.get(level.value)
    
    def select_brightness_for_temperature(self, temperature: float) -> Optional[BrightnessLevel]:
        """
        Select appropriate brightness level based on current temperature.
        
        Args:
            temperature: Current temperature in Fahrenheit
            
        Returns:
            Selected brightness level or None if no change needed
        """
        current_level = self.get_current_brightness_level()
        
        # Find the appropriate brightness level for the current temperature
        selected_level = self._select_brightness_by_temperature(temperature)
        
        # Only return a level if it's different from the current one
        if selected_level and selected_level != current_level:
            return selected_level
        
        return None
    
    def _select_brightness_by_temperature(self, temperature: float) -> Optional[BrightnessLevel]:
        """
        Select brightness level based on temperature thresholds.
        
        Args:
            temperature: Current temperature in Fahrenheit
            
        Returns:
            Brightness level that should be active for the given temperature
        """
        # Sort processors by temperature threshold (highest to lowest)
        # This ensures we select the appropriate brightness for the temperature
        sorted_processors = sorted(
            self.processors.items(),
            key=lambda x: x[1].temperature_threshold,
            reverse=True  # Highest threshold first
        )
        
        # Find the first processor whose threshold is exceeded by the current temperature
        for level_name, processor in sorted_processors:
            if temperature >= processor.temperature_threshold:
                # Find the corresponding BrightnessLevel enum value
                for level in self.brightness_levels:
                    if level.value == level_name:
                        return level
        
        # If no threshold is exceeded, default to the highest brightness (lowest threshold)
        return BrightnessLevel.LEVEL_100
    
    def activate_brightness_level(self, level: BrightnessLevel) -> bool:
        """
        Activate a specific brightness level.
        
        Args:
            level: Brightness level to activate
            
        Returns:
            True if activation successful, False otherwise
        """
        if level == self.current_active_processor:
            self.logger.debug(f"Brightness level {level.value} is already active")
            return True
        
        self.logger.info(f"Activating brightness level: {level.value}")
        
        try:
            # Create new output processor configuration
            new_config = self._create_output_processor_config(level)
            
            # Update output processors
            response = self.fpp_client.update_output_processors(new_config)
            
            if response.status == APIResponseStatus.SUCCESS:
                # Restart FPP to apply changes
                restart_response = self.fpp_client.restart_fpp()
                
                if restart_response.status == APIResponseStatus.SUCCESS:
                    # Update current active processor
                    self.current_active_processor = level
                    self.logger.info(f"Successfully activated brightness level: {level.value}")
                    return True
                else:
                    self.logger.error(f"Failed to restart FPP: {restart_response.message}")
                    return False
            else:
                self.logger.error(f"Failed to update output processors: {response.message}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error activating brightness level {level.value}: {e}")
            return False
    
    def _create_output_processor_config(self, active_level: BrightnessLevel) -> Dict[str, Any]:
        """
        Create output processor configuration with only the specified level active.
        
        Args:
            active_level: Brightness level to make active
            
        Returns:
            Output processor configuration dictionary
        """
        output_processors = []
        
        for level in self.brightness_levels:
            processor = self.processors[level.value]
            
            # Create processor config
            processor_config = {
                'type': 'Brightness',
                'active': 1 if level == active_level else 0,
                'description': processor.description,
                'start': processor.start,
                'count': processor.count,
                'brightness': processor.brightness,
                'gamma': processor.gamma,
                'temperature_threshold': processor.temperature_threshold # Include new field
            }
            
            output_processors.append(processor_config)
        
        return {
            'outputProcessors': output_processors
        }
    
    def sync_with_fpp(self) -> bool:
        """
        Synchronize current state with FPP output processor configuration.
        
        Returns:
            True if sync successful, False otherwise
        """
        try:
            response = self.fpp_client.get_output_processors()
            
            if response.status != APIResponseStatus.SUCCESS:
                self.logger.error(f"Failed to get output processors: {response.message}")
                return False
            
            # Find active processor
            active_processor = None
            if response.data and 'outputProcessors' in response.data:
                for processor in response.data['outputProcessors']:
                    if processor.get('active') == 1 and processor.get('type') == 'Brightness':
                        active_processor = processor
                        break
            
            if active_processor:
                # Find matching brightness level
                for level in self.brightness_levels:
                    processor = self.processors[level.value]
                    if (processor.description == active_processor.get('description') and
                        processor.brightness == active_processor.get('brightness')):
                        self.current_active_processor = level
                        self.logger.info(f"Synced with FPP: active brightness level is {level.value}")
                        return True
            
            # No active processor found, set to highest level
            self.current_active_processor = BrightnessLevel.LEVEL_100
            self.logger.info("No active processor found, defaulting to highest brightness level")
            return True
            
        except Exception as e:
            self.logger.error(f"Error syncing with FPP: {e}")
            return False
    
    def get_recommended_brightness_level(self, temperature: float) -> Optional[BrightnessLevel]:
        """
        Get the recommended brightness level for a given temperature without activating it.
        
        Args:
            temperature: Current temperature in Fahrenheit
            
        Returns:
            Recommended brightness level or None if no change needed
        """
        return self._select_brightness_by_temperature(temperature)
    
    def get_temperature_thresholds(self) -> Dict[str, float]:
        """
        Get temperature thresholds for all brightness levels.
        
        Returns:
            Dictionary mapping brightness level names to their temperature thresholds
        """
        return {
            level.value: self.processors[level.value].temperature_threshold
            for level in self.brightness_levels
            if level.value in self.processors
        }
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current brightness manager status.
        
        Returns:
            Status dictionary
        """
        return {
            'current_level': self.current_active_processor.value if self.current_active_processor else None,
            'available_levels': [level.value for level in self.brightness_levels],
            'temperature_thresholds': self.get_temperature_thresholds(),
            'processors': {
                name: {
                    'description': proc.description,
                    'brightness': proc.brightness,
                    'active': proc.active,
                    'temperature_threshold': proc.temperature_threshold
                }
                for name, proc in self.processors.items()
            }
        }
    
    def update_configuration(self):
        """Reload configuration and update processor settings."""
        self.config.reload()
        
        # Update processor configuration
        self.processors_config = self.config.get_brightness_processors_config()
        self.processors = self._initialize_processors()
        
        # Update FPP client configuration
        self.fpp_client.update_configuration()
        
        self.logger.info("Brightness manager configuration updated")
    
    def cleanup(self):
        """Clean up resources."""
        self.fpp_client.close()
        self.logger.info("Brightness manager cleaned up")
