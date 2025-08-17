#!/usr/bin/env python3
"""
Falcon Player API client for FPP Temperature Controller.

This module handles all communication with the Falcon Player API,
including stubbing for development/testing and real API calls for production.
"""

import time
import logging
import requests
from typing import Dict, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum

from .config import get_config


class APIResponseStatus(Enum):
    """API response status enumeration."""
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"
    AUTH_FAILED = "auth_failed"
    NETWORK_ERROR = "network_error"


@dataclass
class APIResponse:
    """API response data structure."""
    status: APIResponseStatus
    data: Optional[Dict[str, Any]] = None
    message: str = ""
    status_code: Optional[int] = None
    response_time: Optional[float] = None


class FPPAPIError(Exception):
    """Raised when there's an FPP API error."""
    pass


class FPPAPIClient:
    """Falcon Player API client with stubbing support."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize FPP API client.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = get_config(config_path)
        self.logger = logging.getLogger(__name__)
        
        # API configuration
        self.api_config = self.config.get_api_config()
        self.base_url = self.api_config.get('base_url', 'http://localhost:32320')
        self.username = self.api_config.get('username', None)
        self.password = self.api_config.get('password', None)
        self.timeout = self.api_config.get('timeout', 30)
        self.retry_attempts = self.api_config.get('retry_attempts', 3)
        self.retry_delay = self.api_config.get('retry_delay', 5)
        
        # Stubbing configuration
        self.stubbing_config = self.config.get_stubbing_config()
        self.stubbing_enabled = self.config.is_stubbing_enabled()
        
        # Session for HTTP requests
        self.session = requests.Session()
        self.session.auth = (self.username, self.password)
        self.session.timeout = self.timeout
        
        # Track last playlist for restart functionality
        self.last_active_playlist = None
        
        self.logger.info(f"FPP API client initialized for {self.base_url}")
        if self.stubbing_enabled:
            self.logger.info("API stubbing is ENABLED - using fake responses")
        else:
            self.logger.info("API stubbing is DISABLED - using real API calls")
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict[str, Any]] = None,
                     params: Optional[Dict[str, Any]] = None) -> APIResponse:
        """
        Make HTTP request to FPP API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            data: Request data for POST/PUT requests
            params: Query parameters
            
        Returns:
            APIResponse object with response data
        """
        url = f"{self.base_url.rstrip('/')}{endpoint}"
        start_time = time.time()
        
        # Only log non-system-status requests or log all requests if stubbing is enabled
        should_log_request = self.stubbing_enabled or '/api/system/status' not in endpoint
        
        if should_log_request:
            # Log the full request details
            self.logger.info(f"Making FPP API request: {method} {url}")
            if params:
                self.logger.info(f"Request parameters: {params}")
            if data:
                self.logger.info(f"Request payload: {data}")
        
        try:
            if self.stubbing_enabled:
                return self._handle_stubbed_request(method, endpoint, data, params)
            
            # Real API call
            response = self.session.request(
                method=method,
                url=url,
                json=data,
                params=params
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                # Handle both JSON and plain text responses
                response_data = None
                try:
                    if response.content:
                        # Try to parse as JSON first
                        response_data = response.json()
                except ValueError:
                    # If JSON parsing fails, treat as plain text
                    response_data = response.text
                
                return APIResponse(
                    status=APIResponseStatus.SUCCESS,
                    data=response_data,
                    message="Request successful",
                    status_code=response.status_code,
                    response_time=response_time
                )
            elif response.status_code == 401:
                return APIResponse(
                    status=APIResponseStatus.AUTH_FAILED,
                    message="Authentication failed",
                    status_code=response.status_code,
                    response_time=response_time
                )
            else:
                return APIResponse(
                    status=APIResponseStatus.ERROR,
                    message=f"API error: {response.status_code}",
                    status_code=response.status_code,
                    response_time=response_time
                )
                
        except requests.exceptions.Timeout:
            # Always log failures, even for system status calls
            self.logger.warning(f"API request failed (timeout): {method} {url}")
            return APIResponse(
                status=APIResponseStatus.TIMEOUT,
                message="Request timeout",
                response_time=time.time() - start_time
            )
        except requests.exceptions.ConnectionError:
            # Always log failures, even for system status calls
            self.logger.warning(f"API request failed (connection error): {method} {url}")
            return APIResponse(
                status=APIResponseStatus.NETWORK_ERROR,
                message="Connection error",
                response_time=time.time() - start_time
            )
        except Exception as e:
            # Always log failures, even for system status calls
            self.logger.error(f"API request failed (unexpected error): {method} {url} - {str(e)}")
            return APIResponse(
                status=APIResponseStatus.ERROR,
                message=f"Request error: {str(e)}",
                response_time=time.time() - start_time
            )
    
    def _handle_stubbed_request(self, method: str, endpoint: str, 
                               data: Optional[Dict[str, Any]] = None,
                               params: Optional[Dict[str, Any]] = None) -> APIResponse:
        """
        Handle stubbed API requests for development/testing.
        
        Args:
            method: HTTP method
            endpoint: API endpoint path
            data: Request data
            params: Query parameters
            
        Returns:
            Stubbed APIResponse
        """
        stub_endpoints = self.stubbing_config.get('stub_endpoints', {})
        stub_responses = self.stubbing_config.get('stub_responses', {})
        
        # Only log non-system-status requests or log all requests if stubbing is enabled
        should_log_request = self.stubbing_enabled or '/api/system/status' not in endpoint
        
        if should_log_request:
            # Log the stubbed request
            url = f"{self.base_url.rstrip('/')}{endpoint}"
            self.logger.info(f"STUBBED API CALL: {method} {url}")
            if params:
                self.logger.info(f"Stubbed request parameters: {params}")
            if data:
                self.logger.info(f"Stubbed request payload: {data}")
        
        # Determine response based on endpoint
        if 'playlists/stop' in endpoint:
            response_key = 'playlist_stop'
        elif 'playlists/start' in endpoint:
            response_key = 'playlist_start'
        elif 'outputprocessors' in endpoint and 'enable' in endpoint:
            response_key = 'output_processor_enable'
        elif 'outputprocessors' in endpoint and 'disable' in endpoint:
            response_key = 'output_processor_disable'
        elif 'system/status' in endpoint:
            response_key = 'system_status'
        elif 'channel/output/processors' in endpoint:
            response_key = 'output_processors'
        elif 'system/fppd/restart' in endpoint:
            response_key = 'fppd_restart'
        else:
            response_key = 'system_status'  # Default fallback
        
        # Get stubbed response
        stub_response = stub_responses.get(response_key, {
            'success': True,
            'message': f'Stubbed response for {endpoint}'
        })
        
        return APIResponse(
            status=APIResponseStatus.SUCCESS,
            data=stub_response,
            message=f"Stubbed response: {stub_response.get('message', '')}",
            status_code=200,
            response_time=0.001  # Simulate fast response
        )
    
    def _retry_request(self, method: str, endpoint: str, data: Optional[Dict[str, Any]] = None,
                       params: Optional[Dict[str, Any]] = None) -> APIResponse:
        """
        Make API request with retry logic.
        
        Args:
            method: HTTP method
            endpoint: API endpoint path
            data: Request data
            params: Query parameters
            
        Returns:
            APIResponse object
        """
        for attempt in range(self.retry_attempts):
            response = self._make_request(method, endpoint, data, params)
            
            if response.status in [APIResponseStatus.SUCCESS, APIResponseStatus.AUTH_FAILED]:
                return response
            
            if attempt < self.retry_attempts - 1:
                self.logger.warning(f"API request failed (attempt {attempt + 1}/{self.retry_attempts}): "
                                  f"{response.message}. Retrying in {self.retry_delay} seconds...")
                time.sleep(self.retry_delay)
        
        self.logger.error(f"API request failed after {self.retry_attempts} attempts")
        return response
    
    def get_system_status(self) -> APIResponse:
        """
        Get Falcon Player system status.
        
        Returns:
            APIResponse with system status
        """
        return self._retry_request('GET', '/api/system/status')
    
    def get_output_processors(self) -> APIResponse:
        """
        Get current output processor configuration.
        
        Returns:
            APIResponse with output processor configuration
        """
        return self._retry_request('GET', '/api/channel/output/processors')
    
    def update_output_processors(self, processors_config: Dict[str, Any]) -> APIResponse:
        """
        Update output processor configuration.
        
        Args:
            processors_config: New output processor configuration
            
        Returns:
            APIResponse with update result
        """
        self.logger.info("Updating output processor configuration")
        return self._retry_request('POST', '/api/channel/output/processors', data=processors_config)
    
    def restart_fpp(self) -> APIResponse:
        """
        Restart the FPP daemon.
        
        Returns:
            APIResponse with restart result
        """
        self.logger.info("Restarting FPP daemon")
        return self._retry_request('GET', '/api/system/fppd/restart')
    
    def get_temperature_from_status(self) -> Optional[float]:
        """
        Extract temperature from system status response.
        
        Returns:
            Temperature in Fahrenheit, or None if not available
        """
        try:
            response = self.get_system_status()
            if response.status != APIResponseStatus.SUCCESS or not response.data:
                return None
            
            # Look for temperature sensors in the response
            sensors = response.data.get('sensors', [])
            if not sensors:
                return None
            
            # Find temperature sensors and get the highest value
            temperatures = []
            for sensor in sensors:
                if sensor.get('valueType') == 'Temperature':
                    temp_value = sensor.get('value')
                    if temp_value is not None:
                        # FPP API returns temperature in Celsius, convert to Fahrenheit
                        temp_celsius = float(temp_value)
                        temp_fahrenheit = (temp_celsius * 9/5) + 32
                        self.logger.debug(f"Temperature conversion: {temp_celsius:.1f}°C → {temp_fahrenheit:.1f}°F")
                        temperatures.append(temp_fahrenheit)
            
            if temperatures:
                # Return the highest temperature
                return max(temperatures)
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error extracting temperature from status: {e}")
            return None
    
    def stop_all_playlists(self) -> APIResponse:
        """
        Stop all active playlists.
        
        Returns:
            APIResponse with stop result
        """
        # First get current status to remember active playlist
        status_response = self.get_system_status()
        if status_response.status == APIResponseStatus.SUCCESS:
            # In a real implementation, we'd parse the status to find active playlist
            # For now, we'll just log that we're stopping
            self.logger.info("Stopping all playlists")
        
        return self._retry_request('GET', '/api/playlists/stop')
    
    def start_playlist(self, playlist_id: str) -> APIResponse:
        """
        Start a specific playlist.
        
        Args:
            playlist_id: ID of the playlist to start
            
        Returns:
            APIResponse with start result
        """
        self.logger.info(f"Starting playlist: {playlist_id}")
        return self._retry_request('POST', f'/api/playlists/start/{playlist_id}')
    
    def restart_last_playlist(self) -> APIResponse:
        """
        Restart the last active playlist.
        
        Returns:
            APIResponse with restart result
        """
        if not self.last_active_playlist:
            self.logger.warning("No last active playlist to restart")
            return APIResponse(
                status=APIResponseStatus.ERROR,
                message="No last active playlist to restart"
            )
        
        self.logger.info(f"Restarting last active playlist: {self.last_active_playlist}")
        return self.start_playlist(self.last_active_playlist)
    
    def enable_output_processor(self, processor_id: str) -> APIResponse:
        """
        Enable an output processor.
        
        Args:
            processor_id: ID of the output processor to enable
            
        Returns:
            APIResponse with enable result
        """
        self.logger.info(f"Enabling output processor: {processor_id}")
        return self._retry_request('POST', f'/api/outputprocessors/{processor_id}/enable')
    
    def disable_output_processor(self, processor_id: str) -> APIResponse:
        """
        Disable an output processor.
        
        Args:
            processor_id: ID of the output processor to disable
            
        Returns:
            APIResponse with disable result
        """
        self.logger.info(f"Disabling output processor: {processor_id}")
        return self._retry_request('POST', f'/api/outputprocessors/{processor_id}/disable')
    
    def test_connection(self) -> bool:
        """
        Test API connection.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            response = self.get_system_status()
            if response.status == APIResponseStatus.SUCCESS:
                self.logger.info("FPP API connection test successful")
                return True
            else:
                self.logger.error(f"FPP API connection test failed: {response.message}")
                return False
        except Exception as e:
            self.logger.error(f"FPP API connection test error: {e}")
            return False
    
    def update_configuration(self):
        """Reload configuration and update API settings."""
        self.config.reload()
        
        # Update API config
        self.api_config = self.config.get_api_config()
        self.base_url = self.api_config.get('base_url', 'http://localhost:32320')
        self.username = self.api_config.get('username', 'admin')
        self.password = self.api_config.get('password', 'admin')
        self.timeout = self.api_config.get('timeout', 30)
        self.retry_attempts = self.api_config.get('retry_attempts', 3)
        self.retry_delay = self.api_config.get('retry_delay', 5)
        
        # Update stubbing config
        self.stubbing_config = self.config.get_stubbing_config()
        self.stubbing_enabled = self.config.is_stubbing_enabled()
        
        # Update session
        self.session.auth = (self.username, self.password)
        self.session.timeout = self.timeout
        
        self.logger.info("API configuration updated")
    
    def close(self):
        """Close the API client session."""
        if self.session:
            self.session.close()
            self.logger.info("API client session closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
