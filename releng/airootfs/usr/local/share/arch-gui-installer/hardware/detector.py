"""Hardware detection module for USB speed and display manager selection."""

import os
import re
import subprocess
import logging
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass

# Import error handling
try:
    from ..error_handling import HardwareError, get_logger
except ImportError:
    # Fallback for different import structure
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'error_handling'))
    from exceptions import HardwareError
    from logger import get_logger


class USBSpeed(Enum):
    """USB interface speed classifications."""
    USB_1_0 = "1.0"
    USB_1_1 = "1.1" 
    USB_2_0 = "2.0"
    USB_3_0 = "3.0"
    USB_3_1 = "3.1"
    USB_3_2 = "3.2"
    UNKNOWN = "unknown"


class DisplayManager(Enum):
    """Available display managers."""
    SWAY = "sway"
    HYPRLAND = "hyprland"


@dataclass
class HardwareInfo:
    """Hardware information container."""
    storage_speed: USBSpeed
    memory_gb: int
    cpu_cores: int
    recommended_display_manager: DisplayManager
    boot_device: Optional[str] = None
    boot_device_path: Optional[str] = None


class HardwareDetector:
    """Detects hardware capabilities and selects appropriate display manager."""
    
    def __init__(self):
        self.logger = get_logger()
        
    def detect_usb_speed(self) -> USBSpeed:
        """
        Detect USB interface speed by analyzing /sys/block and boot device.
        
        Returns:
            USBSpeed: Detected USB speed or UNKNOWN if detection fails
        """
        try:
            self.logger.info("Starting USB speed detection")
            
            boot_device = self._get_boot_device()
            if not boot_device:
                self.logger.warning("Could not determine boot device")
                # Create hardware error for potential recovery
                raise HardwareError(
                    message="Could not determine boot device for USB speed detection",
                    hardware_component="usb_storage",
                    recoverable=True,
                    details={'detection_method': 'boot_device_analysis'}
                )
                
            usb_speed = self._analyze_device_speed(boot_device)
            self.logger.info(f"Detected USB speed: {usb_speed.value} for device {boot_device}")
            return usb_speed
            
        except HardwareError:
            # Re-raise hardware errors
            raise
        except Exception as e:
            self.logger.error(f"Error detecting USB speed: {e}")
            raise HardwareError(
                message=f"USB speed detection failed: {str(e)}",
                hardware_component="usb_storage",
                recoverable=True,
                original_exception=e,
                details={'detection_method': 'system_analysis'}
            )
    
    def _get_boot_device(self) -> Optional[str]:
        """
        Determine the boot device by checking /proc/cmdline and /sys/block.
        
        Returns:
            Optional[str]: Boot device name (e.g., 'sda', 'sdb') or None
        """
        try:
            # Check /proc/cmdline for boot device hints
            with open('/proc/cmdline', 'r') as f:
                cmdline = f.read().strip()
            
            # Look for root= parameter or archiso boot parameters
            if 'archisodevice=' in cmdline:
                # Extract device from archiso parameter
                match = re.search(r'archisodevice=([^\s]+)', cmdline)
                if match:
                    device_path = match.group(1)
                    return os.path.basename(device_path)
            
            # Fallback: find USB storage devices in /sys/block
            usb_devices = []
            sys_block = Path('/sys/block')
            
            if sys_block.exists():
                for device in sys_block.iterdir():
                    if device.is_dir():
                        device_name = device.name
                        # Check if device is removable (typical for USB drives)
                        removable_path = device / 'removable'
                        if removable_path.exists():
                            try:
                                with open(removable_path, 'r') as f:
                                    if f.read().strip() == '1':
                                        usb_devices.append(device_name)
                            except (IOError, OSError):
                                continue
            
            # Return the first USB device found, or None
            return usb_devices[0] if usb_devices else None
            
        except Exception as e:
            self.logger.error(f"Error getting boot device: {e}")
            return None
    
    def _analyze_device_speed(self, device_name: str) -> USBSpeed:
        """
        Analyze device speed by checking USB subsystem information.
        
        Args:
            device_name: Device name (e.g., 'sda', 'sdb')
            
        Returns:
            USBSpeed: Detected USB speed
        """
        try:
            device_path = Path(f'/sys/block/{device_name}')
            if not device_path.exists():
                return USBSpeed.UNKNOWN
            
            # Try to find USB speed information by traversing device hierarchy
            current_path = device_path
            while current_path != Path('/sys'):
                # Look for USB speed file
                speed_file = current_path / 'speed'
                if speed_file.exists():
                    try:
                        with open(speed_file, 'r') as f:
                            speed_value = f.read().strip()
                            return self._parse_usb_speed(speed_value)
                    except (IOError, OSError):
                        pass
                
                # Look for USB version in uevent or other files
                uevent_file = current_path / 'uevent'
                if uevent_file.exists():
                    try:
                        with open(uevent_file, 'r') as f:
                            content = f.read()
                            if 'USB' in content:
                                # Try to extract USB version from uevent
                                usb_speed = self._extract_usb_version_from_uevent(content)
                                if usb_speed != USBSpeed.UNKNOWN:
                                    return usb_speed
                    except (IOError, OSError):
                        pass
                
                # Move up the device hierarchy
                current_path = current_path.parent
            
            # Fallback: use lsusb if available
            return self._detect_usb_speed_via_lsusb(device_name)
            
        except Exception as e:
            self.logger.error(f"Error analyzing device speed for {device_name}: {e}")
            return USBSpeed.UNKNOWN
    
    def _parse_usb_speed(self, speed_value: str) -> USBSpeed:
        """
        Parse USB speed value from sysfs.
        
        Args:
            speed_value: Speed value string from sysfs
            
        Returns:
            USBSpeed: Parsed USB speed
        """
        speed_value = speed_value.lower().strip()
        
        # Speed values in Mbps
        if speed_value in ['1.5', '12']:
            return USBSpeed.USB_1_1
        elif speed_value in ['480']:
            return USBSpeed.USB_2_0
        elif speed_value in ['5000']:
            return USBSpeed.USB_3_0
        elif speed_value in ['10000']:
            return USBSpeed.USB_3_1
        elif speed_value in ['20000']:
            return USBSpeed.USB_3_2
        else:
            # Try to parse numeric values
            try:
                speed_num = float(speed_value)
                if speed_num <= 12:
                    return USBSpeed.USB_1_1
                elif speed_num <= 480:
                    return USBSpeed.USB_2_0
                elif speed_num <= 5000:
                    return USBSpeed.USB_3_0
                elif speed_num <= 10000:
                    return USBSpeed.USB_3_1
                else:
                    return USBSpeed.USB_3_2
            except ValueError:
                return USBSpeed.UNKNOWN
    
    def _extract_usb_version_from_uevent(self, uevent_content: str) -> USBSpeed:
        """
        Extract USB version from uevent file content.
        
        Args:
            uevent_content: Content of uevent file
            
        Returns:
            USBSpeed: Extracted USB speed or UNKNOWN
        """
        # Look for USB version patterns
        if re.search(r'USB.*3\.[0-9]', uevent_content, re.IGNORECASE):
            return USBSpeed.USB_3_0
        elif re.search(r'USB.*2\.0', uevent_content, re.IGNORECASE):
            return USBSpeed.USB_2_0
        elif re.search(r'USB.*1\.[0-9]', uevent_content, re.IGNORECASE):
            return USBSpeed.USB_1_1
        
        return USBSpeed.UNKNOWN
    
    def _detect_usb_speed_via_lsusb(self, device_name: str) -> USBSpeed:
        """
        Fallback method to detect USB speed using lsusb command.
        
        Args:
            device_name: Device name
            
        Returns:
            USBSpeed: Detected USB speed or UNKNOWN
        """
        try:
            # Run lsusb -t to get USB tree with speeds
            result = subprocess.run(['lsusb', '-t'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                output = result.stdout
                
                # Look for speed indicators in lsusb output
                if '5000M' in output or 'Super' in output:
                    return USBSpeed.USB_3_0
                elif '480M' in output or 'Hi-Speed' in output:
                    return USBSpeed.USB_2_0
                elif '12M' in output or 'Full-Speed' in output:
                    return USBSpeed.USB_1_1
                elif '1.5M' in output or 'Low-Speed' in output:
                    return USBSpeed.USB_1_0
            
        except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError):
            self.logger.warning("lsusb command failed or not available")
        
        return USBSpeed.UNKNOWN
    
    def auto_select_display_manager(self, usb_speed: Optional[USBSpeed] = None) -> DisplayManager:
        """
        Automatically select display manager based on USB speed.
        According to design: sway for USB 2.0 and below, consistent experience.
        
        Args:
            usb_speed: USB speed (if None, will detect automatically)
            
        Returns:
            DisplayManager: Selected display manager
        """
        if usb_speed is None:
            usb_speed = self.detect_usb_speed()
        
        # According to design document: use sway for consistent experience
        # regardless of USB speed (simplified approach)
        self.logger.info(f"Selected display manager: {DisplayManager.SWAY.value} "
                        f"for USB speed: {usb_speed.value}")
        return DisplayManager.SWAY
    
    def get_hardware_info(self) -> HardwareInfo:
        """
        Get comprehensive hardware information.
        
        Returns:
            HardwareInfo: Complete hardware information
        """
        try:
            self.logger.info("Gathering comprehensive hardware information")
            
            # Detect USB speed with error handling
            try:
                usb_speed = self.detect_usb_speed()
            except HardwareError as e:
                self.logger.warning(f"USB speed detection failed, using fallback: {e}")
                usb_speed = USBSpeed.USB_2_0  # Conservative fallback
            
            display_manager = self.auto_select_display_manager(usb_speed)
            
            # Get additional system info with error handling
            memory_gb = self._get_memory_info()
            cpu_cores = self._get_cpu_cores()
            
            try:
                boot_device = self._get_boot_device()
            except Exception as e:
                self.logger.warning(f"Boot device detection failed: {e}")
                boot_device = None
            
            hardware_info = HardwareInfo(
                storage_speed=usb_speed,
                memory_gb=memory_gb,
                cpu_cores=cpu_cores,
                recommended_display_manager=display_manager,
                boot_device=boot_device,
                boot_device_path=f"/dev/{boot_device}" if boot_device else None
            )
            
            self.logger.info("Hardware information gathered successfully", {
                'usb_speed': usb_speed.value,
                'memory_gb': memory_gb,
                'cpu_cores': cpu_cores,
                'display_manager': display_manager.value,
                'boot_device': boot_device
            })
            
            return hardware_info
            
        except Exception as e:
            self.logger.error(f"Failed to gather hardware information: {e}")
            raise HardwareError(
                message=f"Hardware information gathering failed: {str(e)}",
                hardware_component="system",
                recoverable=True,
                original_exception=e
            )
    
    def _get_memory_info(self) -> int:
        """Get total system memory in GB."""
        try:
            with open('/proc/meminfo', 'r') as f:
                for line in f:
                    if line.startswith('MemTotal:'):
                        # Extract memory in kB and convert to GB
                        mem_kb = int(line.split()[1])
                        return max(1, mem_kb // (1024 * 1024))  # Convert to GB, minimum 1
        except (IOError, OSError, ValueError):
            pass
        
        return 2  # Default fallback
    
    def _get_cpu_cores(self) -> int:
        """Get number of CPU cores."""
        try:
            with open('/proc/cpuinfo', 'r') as f:
                cores = len([line for line in f if line.startswith('processor')])
                return max(1, cores)
        except (IOError, OSError):
            pass
        
        return 2  # Default fallback
    
    def is_error_proof_mode(self) -> bool:
        """
        Check if system should run in error-proof mode.
        According to design: Always True for simplified approach.
        
        Returns:
            bool: Always True
        """
        return True