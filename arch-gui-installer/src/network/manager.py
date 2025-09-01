"""NetworkManager backend for network configuration."""

import subprocess
import json
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

# Import error handling
try:
    from ..error_handling import NetworkError, get_logger
except ImportError:
    # Fallback for different import structure
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'error_handling'))
    from exceptions import NetworkError
    from logger import get_logger


class NetworkType(Enum):
    WIFI = "wifi"
    ETHERNET = "ethernet"


class ConnectionStatus(Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    FAILED = "failed"


@dataclass
class NetworkInfo:
    """Information about an available network."""
    ssid: str
    signal_strength: int
    security: str
    network_type: NetworkType
    device: str


@dataclass
class ConnectionResult:
    """Result of a connection attempt."""
    success: bool
    message: str
    connection_name: Optional[str] = None


class NetworkManager:
    """NetworkManager backend for network operations."""
    
    def __init__(self):
        self.logger = get_logger()
        self._ensure_networkmanager_running()
    
    def _ensure_networkmanager_running(self) -> None:
        """Ensure NetworkManager service is running."""
        try:
            # Start NetworkManager service
            result = subprocess.run(['systemctl', 'start', 'NetworkManager'], 
                                  check=True, capture_output=True, text=True, timeout=30)
            self.logger.info("NetworkManager service started successfully")
            
            # Enable NetworkManager service
            subprocess.run(['systemctl', 'enable', 'NetworkManager'], 
                         check=True, capture_output=True, text=True, timeout=10)
            self.logger.info("NetworkManager service enabled")
            
        except subprocess.CalledProcessError as e:
            error_msg = f"Failed to start NetworkManager service: {e.stderr if e.stderr else str(e)}"
            self.logger.error(error_msg)
            raise NetworkError(
                message=error_msg,
                network_type="service",
                recoverable=True,
                details={'exit_code': e.returncode, 'stderr': e.stderr}
            )
        except subprocess.TimeoutExpired:
            error_msg = "NetworkManager service start timed out"
            self.logger.error(error_msg)
            raise NetworkError(
                message=error_msg,
                network_type="service",
                recoverable=True
            )
    
    def get_wifi_devices(self) -> List[str]:
        """Get list of WiFi devices."""
        try:
            result = subprocess.run(['nmcli', '-t', '-f', 'DEVICE,TYPE', 'device'], 
                                  capture_output=True, text=True, check=True)
            devices = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    device, device_type = line.split(':')
                    if device_type == 'wifi':
                        devices.append(device)
            return devices
        except subprocess.CalledProcessError:
            return []
    
    def get_ethernet_devices(self) -> List[str]:
        """Get list of ethernet devices."""
        try:
            result = subprocess.run(['nmcli', '-t', '-f', 'DEVICE,TYPE', 'device'], 
                                  capture_output=True, text=True, check=True)
            devices = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    device, device_type = line.split(':')
                    if device_type == 'ethernet':
                        devices.append(device)
            return devices
        except subprocess.CalledProcessError:
            return []
    
    def scan_wifi_networks(self, device: Optional[str] = None) -> List[NetworkInfo]:
        """Scan for available WiFi networks."""
        try:
            # Trigger a fresh scan
            if device:
                subprocess.run(['nmcli', 'device', 'wifi', 'rescan', 'ifname', device], 
                             capture_output=True)
            else:
                subprocess.run(['nmcli', 'device', 'wifi', 'rescan'], 
                             capture_output=True)
            
            # Wait a moment for scan to complete
            time.sleep(2)
            
            # Get scan results
            cmd = ['nmcli', '-t', '-f', 'SSID,SIGNAL,SECURITY,DEVICE', 'device', 'wifi', 'list']
            if device:
                cmd.extend(['ifname', device])
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            networks = []
            seen_ssids = set()
            
            for line in result.stdout.strip().split('\n'):
                if line and ':' in line:
                    parts = line.split(':')
                    if len(parts) >= 4:
                        ssid = parts[0].strip()
                        signal = parts[1].strip()
                        security = parts[2].strip()
                        device_name = parts[3].strip()
                        
                        # Skip empty SSIDs and duplicates
                        if ssid and ssid not in seen_ssids:
                            seen_ssids.add(ssid)
                            try:
                                signal_strength = int(signal) if signal else 0
                            except ValueError:
                                signal_strength = 0
                            
                            networks.append(NetworkInfo(
                                ssid=ssid,
                                signal_strength=signal_strength,
                                security=security,
                                network_type=NetworkType.WIFI,
                                device=device_name
                            ))
            
            # Sort by signal strength (strongest first)
            networks.sort(key=lambda x: x.signal_strength, reverse=True)
            return networks
            
        except subprocess.CalledProcessError as e:
            print(f"Error scanning WiFi networks: {e}")
            return []
    
    def get_ethernet_status(self) -> Dict[str, str]:
        """Get status of ethernet connections."""
        try:
            result = subprocess.run(['nmcli', '-t', '-f', 'DEVICE,STATE', 'device', 'status'], 
                                  capture_output=True, text=True, check=True)
            
            ethernet_status = {}
            for line in result.stdout.strip().split('\n'):
                if line and ':' in line:
                    device, state = line.split(':', 1)
                    # Check if it's an ethernet device
                    device_type_result = subprocess.run(
                        ['nmcli', '-t', '-f', 'TYPE', 'device', 'show', device], 
                        capture_output=True, text=True
                    )
                    if device_type_result.returncode == 0 and 'ethernet' in device_type_result.stdout:
                        ethernet_status[device] = state
            
            return ethernet_status
        except subprocess.CalledProcessError:
            return {}
    
    def connect_to_wifi(self, ssid: str, password: Optional[str] = None, device: Optional[str] = None) -> ConnectionResult:
        """Connect to a WiFi network."""
        try:
            self.logger.info(f"Attempting to connect to WiFi network: {ssid}")
            
            cmd = ['nmcli', 'device', 'wifi', 'connect', ssid]
            
            if password:
                cmd.extend(['password', password])
            
            if device:
                cmd.extend(['ifname', device])
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=60)
            
            self.logger.info(f"Successfully connected to WiFi network: {ssid}")
            return ConnectionResult(
                success=True,
                message=f"Successfully connected to {ssid}",
                connection_name=ssid
            )
            
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.strip() if e.stderr else str(e)
            self.logger.error(f"Failed to connect to WiFi {ssid}: {error_msg}")
            
            # Create detailed error for error handler
            wifi_error = NetworkError(
                message=f"WiFi connection failed: {error_msg}",
                network_type="wifi",
                device=device,
                recoverable=True,
                details={
                    'ssid': ssid,
                    'exit_code': e.returncode,
                    'stderr': e.stderr,
                    'command': ' '.join(cmd[:-1] + ['[password hidden]'] if password else cmd)
                }
            )
            
            return ConnectionResult(
                success=False,
                message=f"Failed to connect to {ssid}: {error_msg}"
            )
            
        except subprocess.TimeoutExpired:
            error_msg = f"WiFi connection to {ssid} timed out"
            self.logger.error(error_msg)
            
            return ConnectionResult(
                success=False,
                message=error_msg
            )
    
    def connect_ethernet(self, device: str) -> ConnectionResult:
        """Connect to ethernet on specified device."""
        try:
            # Try to bring up the ethernet connection
            subprocess.run(['nmcli', 'device', 'connect', device], 
                         capture_output=True, text=True, check=True)
            
            return ConnectionResult(
                success=True,
                message=f"Successfully connected ethernet on {device}",
                connection_name=f"ethernet-{device}"
            )
            
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.strip() if e.stderr else str(e)
            return ConnectionResult(
                success=False,
                message=f"Failed to connect ethernet on {device}: {error_msg}"
            )
    
    def disconnect_device(self, device: str) -> bool:
        """Disconnect a network device."""
        try:
            subprocess.run(['nmcli', 'device', 'disconnect', device], 
                         capture_output=True, text=True, check=True)
            return True
        except subprocess.CalledProcessError:
            return False
    
    def get_connection_status(self) -> Dict[str, str]:
        """Get current connection status for all devices."""
        try:
            result = subprocess.run(['nmcli', '-t', '-f', 'DEVICE,STATE,CONNECTION', 'device', 'status'], 
                                  capture_output=True, text=True, check=True)
            
            status = {}
            for line in result.stdout.strip().split('\n'):
                if line and ':' in line:
                    parts = line.split(':')
                    if len(parts) >= 3:
                        device = parts[0]
                        state = parts[1]
                        connection = parts[2] if parts[2] != '--' else None
                        status[device] = {
                            'state': state,
                            'connection': connection
                        }
            
            return status
        except subprocess.CalledProcessError:
            return {}
    
    def validate_internet_connection(self, timeout: int = 10) -> Tuple[bool, str]:
        """Test internet connectivity."""
        test_hosts = [
            'archlinux.org',
            'google.com', 
            '8.8.8.8'
        ]
        
        self.logger.info("Testing internet connectivity")
        
        for host in test_hosts:
            try:
                self.logger.debug(f"Testing connectivity to {host}")
                result = subprocess.run(['ping', '-c', '1', '-W', str(timeout), host], 
                                      capture_output=True, text=True, timeout=timeout + 5)
                if result.returncode == 0:
                    self.logger.info(f"Internet connectivity verified via {host}")
                    return True, f"Internet connection verified (reached {host})"
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
                self.logger.debug(f"Failed to reach {host}: {e}")
                continue
        
        error_msg = "No internet connection detected"
        self.logger.warning(error_msg)
        
        # Create network error for potential recovery
        connectivity_error = NetworkError(
            message=error_msg,
            network_type="internet",
            recoverable=True,
            details={
                'tested_hosts': test_hosts,
                'timeout': timeout
            }
        )
        
        return False, error_msg
    
    def get_active_connections(self) -> List[Dict[str, str]]:
        """Get list of active network connections."""
        try:
            result = subprocess.run(['nmcli', '-t', '-f', 'NAME,TYPE,DEVICE', 'connection', 'show', '--active'], 
                                  capture_output=True, text=True, check=True)
            
            connections = []
            for line in result.stdout.strip().split('\n'):
                if line and ':' in line:
                    parts = line.split(':')
                    if len(parts) >= 3:
                        connections.append({
                            'name': parts[0],
                            'type': parts[1],
                            'device': parts[2]
                        })
            
            return connections
        except subprocess.CalledProcessError:
            return []