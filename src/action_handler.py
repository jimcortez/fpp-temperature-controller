#!/usr/bin/env python3
"""
Action handler for FPP Temperature Controller.

This module handles the execution of temperature-based actions,
including timing, delays, and cooldown periods.
"""

import time
import logging
import threading
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum

from .config import get_config
from .fpp_client import FPPAPIClient, APIResponseStatus
from .temperature_monitor import ThresholdState, ThresholdEvent
from .brightness_manager import BrightnessManager


class ActionStatus(Enum):
    """Action execution status enumeration."""
    PENDING = "pending"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ActionResult:
    """Action execution result data structure."""
    action_type: str
    status: ActionStatus
    message: str
    execution_time: float
    api_response: Optional[Any] = None
    error: Optional[str] = None


class ActionHandler:
    """Handles execution of temperature-based actions."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize action handler.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = get_config(config_path)
        self.logger = logging.getLogger(__name__)
        
        # FPP API client
        self.fpp_client = FPPAPIClient(config_path)
        
        # Brightness manager for temperature-based brightness control
        self.brightness_manager = BrightnessManager(config_path)
        
        # Action configuration
        self.actions_config = self.config.get_actions_config()
        self.critical_rising_delay = self.actions_config.get('critical_rising_delay', 0)
        self.critical_falling_delay = self.actions_config.get('critical_falling_delay', 10)
        self.warning_rising_delay = self.actions_config.get('warning_rising_delay', 30)
        self.warning_falling_delay = self.actions_config.get('warning_falling_delay', 30)
        self.cooldown_period = self.actions_config.get('cooldown_period', 60)
        
        # Action tracking
        self.pending_actions = {}
        self.last_action_time = 0.0
        self.action_lock = threading.Lock()
        
        self.logger.info("Action handler initialized")
        self.logger.info(f"Action delays: critical_rising={self.critical_rising_delay}s, "
                        f"critical_falling={self.critical_falling_delay}s, "
                        f"warning_rising={self.warning_rising_delay}s, "
                        f"warning_falling={self.warning_falling_delay}s")
    
    def handle_threshold_event(self, event: ThresholdEvent) -> Optional[str]:
        """
        Handle a temperature threshold event by scheduling appropriate actions.
        
        Args:
            event: Threshold crossing event
            
        Returns:
            Action ID if action was scheduled, None otherwise
        """
        if not event:
            return None
        
        # Check cooldown period
        if self._is_in_cooldown():
            self.logger.info(f"Cooldown period active, ignoring threshold event: {event.threshold_type}")
            return None
        
        # Determine action type and delay
        action_type, delay = self._get_action_info(event)
        
        if not action_type:
            self.logger.debug(f"No action required for threshold event: {event.threshold_type}")
            return None
        
        # Schedule action
        action_id = self._schedule_action(action_type, delay, event)
        
        if action_id:
            self.logger.info(f"Scheduled action '{action_type}' for threshold event '{event.threshold_type}' "
                           f"with {delay}s delay (ID: {action_id})")
        
        return action_id
    
    def _get_action_info(self, event: ThresholdEvent) -> tuple[Optional[str], int]:
        """
        Determine action type and delay for a threshold event.
        
        Args:
            event: Threshold crossing event
            
        Returns:
            Tuple of (action_type, delay_seconds)
        """
        if event.state == ThresholdState.CRITICAL_RISING:
            return 'stop_all_playlists', self.critical_rising_delay
        elif event.state == ThresholdState.CRITICAL_FALLING:
            return 'restart_last_playlist', self.critical_falling_delay
        elif event.state == ThresholdState.WARNING_RISING:
            return 'enable_output_processor', self.warning_rising_delay
        elif event.state == ThresholdState.WARNING_FALLING:
            return 'disable_output_processor', self.warning_falling_delay
        else:
            return None, 0
    
    def _schedule_action(self, action_type: str, delay: int, event: ThresholdEvent) -> str:
        """
        Schedule an action for execution.
        
        Args:
            action_type: Type of action to execute
            delay: Delay in seconds before execution
            event: Threshold event that triggered the action
            
        Returns:
            Unique action ID
        """
        action_id = f"{action_type}_{int(time.time())}_{event.timestamp}"
        
        with self.action_lock:
            self.pending_actions[action_id] = {
                'type': action_type,
                'delay': delay,
                'event': event,
                'scheduled_time': time.time(),
                'status': ActionStatus.PENDING
            }
        
        # Schedule execution
        if delay == 0:
            # Execute immediately
            self._execute_action(action_id)
        else:
            # Schedule for later
            timer = threading.Timer(delay, self._execute_action, args=[action_id])
            timer.daemon = True
            timer.start()
            
            # Store timer reference for potential cancellation
            with self.action_lock:
                if action_id in self.pending_actions:
                    self.pending_actions[action_id]['timer'] = timer
        
        return action_id
    
    def _execute_action(self, action_id: str):
        """
        Execute a scheduled action.
        
        Args:
            action_id: ID of the action to execute
        """
        with self.action_lock:
            if action_id not in self.pending_actions:
                return
            
            action_info = self.pending_actions[action_id]
            action_info['status'] = ActionStatus.EXECUTING
            action_info['execution_start'] = time.time()
        
        self.logger.info(f"Executing action: {action_info['type']}")
        
        try:
            # Execute the action
            result = self._perform_action(action_info['type'], action_info['event'])
            
            # Update action status
            with self.action_lock:
                if action_id in self.pending_actions:
                    self.pending_actions[action_id]['status'] = ActionStatus.COMPLETED
                    self.pending_actions[action_id]['result'] = result
                    self.pending_actions[action_id]['execution_end'] = time.time()
            
            # Update last action time for cooldown
            self.last_action_time = time.time()
            
            self.logger.info(f"Action '{action_info['type']}' completed: {result.message}")
            
        except Exception as e:
            self.logger.error(f"Action '{action_info['type']}' failed: {e}")
            
            # Update action status
            with self.action_lock:
                if action_id in self.pending_actions:
                    self.pending_actions[action_id]['status'] = ActionStatus.FAILED
                    self.pending_actions[action_id]['error'] = str(e)
                    self.pending_actions[action_id]['execution_end'] = time.time()
    
    def _perform_action(self, action_type: str, event: ThresholdEvent) -> ActionResult:
        """
        Perform a specific action.
        
        Args:
            action_type: Type of action to perform
            event: Threshold event that triggered the action
            
        Returns:
            ActionResult with execution details
        """
        start_time = time.time()
        
        try:
            if action_type == 'stop_all_playlists':
                return self._stop_all_playlists(start_time)
            elif action_type == 'restart_last_playlist':
                return self._restart_last_playlist(start_time)
            elif action_type == 'enable_output_processor':
                return self._enable_output_processor(start_time)
            elif action_type == 'disable_output_processor':
                return self._disable_output_processor(start_time)
            else:
                raise ValueError(f"Unknown action type: {action_type}")
                
        except Exception as e:
            execution_time = time.time() - start_time
            return ActionResult(
                action_type=action_type,
                status=ActionStatus.FAILED,
                message=f"Action execution failed: {str(e)}",
                execution_time=execution_time,
                error=str(e)
            )
    
    def _stop_all_playlists(self, start_time: float) -> ActionResult:
        """Stop all active playlists."""
        response = self.fpp_client.stop_all_playlists()
        execution_time = time.time() - start_time
        
        if response.status == APIResponseStatus.SUCCESS:
            return ActionResult(
                action_type='stop_all_playlists',
                status=ActionStatus.COMPLETED,
                message="All playlists stopped successfully",
                execution_time=execution_time,
                api_response=response
            )
        else:
            return ActionResult(
                action_type='stop_all_playlists',
                status=ActionStatus.FAILED,
                message=f"Failed to stop playlists: {response.message}",
                execution_time=execution_time,
                api_response=response,
                error=response.message
            )
    
    def _restart_last_playlist(self, start_time: float) -> ActionResult:
        """Restart the last active playlist."""
        response = self.fpp_client.restart_last_playlist()
        execution_time = time.time() - start_time
        
        if response.status == APIResponseStatus.SUCCESS:
            return ActionResult(
                action_type='restart_last_playlist',
                status=ActionStatus.COMPLETED,
                message="Last playlist restarted successfully",
                execution_time=execution_time,
                api_response=response
            )
        else:
            return ActionResult(
                action_type='restart_last_playlist',
                status=ActionStatus.FAILED,
                message=f"Failed to restart playlist: {response.message}",
                execution_time=execution_time,
                api_response=response,
                error=response.message
            )
    
    def _enable_output_processor(self, start_time: float) -> ActionResult:
        """Enable the output processor for brightness control based on temperature."""
        try:
            # Get current temperature to determine appropriate brightness level
            current_temp = self.fpp_client.get_temperature_from_status()
            if current_temp is None:
                raise Exception("Unable to get current temperature")
            
            # Select appropriate brightness level for current temperature
            selected_level = self.brightness_manager.select_brightness_for_temperature(current_temp)
            
            if selected_level:
                # Activate the selected brightness level
                success = self.brightness_manager.activate_brightness_level(selected_level)
                
                if success:
                    return ActionResult(
                        action_type='enable_output_processor',
                        status=ActionStatus.COMPLETED,
                        message=f"Brightness level {selected_level.value} activated successfully for temperature {current_temp:.1f}°F",
                        execution_time=time.time() - start_time
                    )
                else:
                    return ActionResult(
                        action_type='enable_output_processor',
                        status=ActionStatus.FAILED,
                        message=f"Failed to activate brightness level {selected_level.value}",
                        execution_time=time.time() - start_time,
                        error="Brightness activation failed"
                    )
            else:
                return ActionResult(
                    action_type='enable_output_processor',
                    status=ActionStatus.COMPLETED,
                    message="No brightness level change needed",
                    execution_time=time.time() - start_time
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            return ActionResult(
                action_type='enable_output_processor',
                status=ActionStatus.FAILED,
                message=f"Failed to enable output processor: {str(e)}",
                execution_time=execution_time,
                error=str(e)
            )
    
    def _disable_output_processor(self, start_time: float) -> ActionResult:
        """Disable the output processor for brightness control based on temperature."""
        try:
            # Get current temperature to determine appropriate brightness level
            current_temp = self.fpp_client.get_temperature_from_status()
            if current_temp is None:
                raise Exception("Unable to get current temperature")
            
            # Select appropriate brightness level for current temperature
            selected_level = self.brightness_manager.select_brightness_for_temperature(current_temp)
            
            if selected_level:
                # Activate the selected brightness level
                success = self.brightness_manager.activate_brightness_level(selected_level)
                
                if success:
                    return ActionResult(
                        action_type='disable_output_processor',
                        status=ActionStatus.COMPLETED,
                        message=f"Brightness level {selected_level.value} activated successfully for temperature {current_temp:.1f}°F",
                        execution_time=time.time() - start_time
                    )
                else:
                    return ActionResult(
                        action_type='disable_output_processor',
                        status=ActionStatus.FAILED,
                        message=f"Failed to activate brightness level {selected_level.value}",
                        execution_time=time.time() - start_time,
                        error="Brightness activation failed"
                    )
            else:
                return ActionResult(
                    action_type='disable_output_processor',
                    status=ActionStatus.COMPLETED,
                    message="No brightness level change needed",
                    execution_time=time.time() - start_time
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            return ActionResult(
                action_type='disable_output_processor',
                status=ActionStatus.FAILED,
                message=f"Failed to disable output processor: {str(e)}",
                execution_time=execution_time,
                error=str(e)
            )
    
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
    
    def cancel_action(self, action_id: str) -> bool:
        """
        Cancel a pending action.
        
        Args:
            action_id: ID of the action to cancel
            
        Returns:
            True if action was cancelled, False otherwise
        """
        with self.action_lock:
            if action_id not in self.pending_actions:
                return False
            
            action_info = self.pending_actions[action_id]
            
            if action_info['status'] == ActionStatus.PENDING:
                # Cancel timer if it exists
                if 'timer' in action_info:
                    action_info['timer'].cancel()
                
                action_info['status'] = ActionStatus.CANCELLED
                self.logger.info(f"Cancelled pending action: {action_id}")
                return True
            else:
                self.logger.warning(f"Cannot cancel action {action_id}: status is {action_info['status']}")
                return False
    
    def get_action_status(self, action_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a specific action.
        
        Args:
            action_id: ID of the action
            
        Returns:
            Action information dictionary or None if not found
        """
        with self.action_lock:
            return self.pending_actions.get(action_id)
    
    def get_all_actions(self) -> Dict[str, Dict[str, Any]]:
        """
        Get status of all actions.
        
        Returns:
            Dictionary of all actions with their status
        """
        with self.action_lock:
            return self.pending_actions.copy()
    
    def clear_completed_actions(self, max_age_hours: int = 24):
        """
        Clear completed actions older than specified age.
        
        Args:
            max_age_hours: Maximum age in hours for completed actions
        """
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600
        
        with self.action_lock:
            actions_to_remove = []
            
            for action_id, action_info in self.pending_actions.items():
                if action_info['status'] in [ActionStatus.COMPLETED, ActionStatus.FAILED, ActionStatus.CANCELLED]:
                    # Check if action is old enough to remove
                    if 'execution_end' in action_info:
                        age = current_time - action_info['execution_end']
                    else:
                        age = current_time - action_info['scheduled_time']
                    
                    if age > max_age_seconds:
                        actions_to_remove.append(action_id)
            
            # Remove old actions
            for action_id in actions_to_remove:
                del self.pending_actions[action_id]
            
            if actions_to_remove:
                self.logger.info(f"Cleared {len(actions_to_remove)} old completed actions")
    
    def update_configuration(self):
        """Reload configuration and update action settings."""
        self.config.reload()
        
        # Update action configuration
        self.actions_config = self.config.get_actions_config()
        self.critical_rising_delay = self.actions_config.get('critical_rising_delay', 0)
        self.critical_falling_delay = self.actions_config.get('critical_falling_delay', 10)
        self.warning_rising_delay = self.actions_config.get('warning_rising_delay', 30)
        self.warning_falling_delay = self.actions_config.get('warning_falling_delay', 30)
        self.cooldown_period = self.actions_config.get('cooldown_period', 60)
        
        # Update output processor ID
        self.brightness_manager.update_configuration()
        
        # Update FPP client configuration
        self.fpp_client.update_configuration()
        
        self.logger.info("Action handler configuration updated")
    
    def cleanup(self):
        """Clean up resources and cancel pending actions."""
        with self.action_lock:
            # Cancel all pending timers
            for action_info in self.pending_actions.values():
                if 'timer' in action_info and action_info['status'] == ActionStatus.PENDING:
                    action_info['timer'].cancel()
            
            # Clear all actions
            self.pending_actions.clear()
        
        # Close FPP client and brightness manager
        self.fpp_client.close()
        self.brightness_manager.cleanup()
        
        self.logger.info("Action handler cleaned up")
