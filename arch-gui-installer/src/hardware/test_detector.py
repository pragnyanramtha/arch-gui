"""Unit tests for hardware detection module."""

import unittest
import tempfile
import os
from unittest.mock import patch, mock_open, MagicMock
from pathlib import Path

from .detector import HardwareDetector, USBSpeed, DisplayManager, HardwareInfo


class TestHardwareDetector(unittest.TestCase):
    """Test cases for HardwareDetector class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.detector = HardwareDetector()
    
    def test_parse_usb_speed_values(self):
        """Test USB speed parsing from various input values."""
        # Test known speed values
        self.assertEqual(self.detector._parse_usb_speed("1.5"), USBSpeed.USB_1_1)
        self.assertEqual(self.detector._parse_usb_speed("12"), USBSpeed.USB_1_1)
        self.assertEqual(self.detector._parse_usb_speed("480"), USBSpeed.USB_2_0)
        self.assertEqual(self.detector._parse_usb_speed("5000"), USBSpeed.USB_3_0)
        self.assertEqual(self.detector._parse_usb_speed("10000"), USBSpeed.USB_3_1)
        self.assertEqual(self.detector._parse_usb_speed("20000"), USBSpeed.USB_3_2)
        
        # Test numeric ranges
        self.assertEqual(self.detector._parse_usb_speed("10"), USBSpeed.USB_1_1)
        self.assertEqual(self.detector._parse_usb_speed("400"), USBSpeed.USB_2_0)
        self.assertEqual(self.detector._parse_usb_speed("4000"), USBSpeed.USB_3_0)
        self.assertEqual(self.detector._parse_usb_speed("8000"), USBSpeed.USB_3_1)
        self.assertEqual(self.detector._parse_usb_speed("25000"), USBSpeed.USB_3_2)
        
        # Test invalid values
        self.assertEqual(self.detector._parse_usb_speed("invalid"), USBSpeed.UNKNOWN)
        self.assertEqual(self.detector._parse_usb_speed(""), USBSpeed.UNKNOWN)
    
    def test_extract_usb_version_from_uevent(self):
        """Test USB version extraction from uevent content."""
        # Test USB 3.0 detection
        uevent_usb3 = "DRIVER=usb\nPRODUCT=usb3.0\nTYPE=storage"
        self.assertEqual(
            self.detector._extract_usb_version_from_uevent(uevent_usb3),
            USBSpeed.USB_3_0
        )
        
        # Test USB 2.0 detection
        uevent_usb2 = "DRIVER=usb\nPRODUCT=usb2.0\nTYPE=storage"
        self.assertEqual(
            self.detector._extract_usb_version_from_uevent(uevent_usb2),
            USBSpeed.USB_2_0
        )
        
        # Test USB 1.1 detection
        uevent_usb1 = "DRIVER=usb\nPRODUCT=usb1.1\nTYPE=storage"
        self.assertEqual(
            self.detector._extract_usb_version_from_uevent(uevent_usb1),
            USBSpeed.USB_1_1
        )
        
        # Test no USB info
        uevent_no_usb = "DRIVER=sata\nPRODUCT=disk\nTYPE=storage"
        self.assertEqual(
            self.detector._extract_usb_version_from_uevent(uevent_no_usb),
            USBSpeed.UNKNOWN
        )
    
    @patch('builtins.open', new_callable=mock_open, read_data='/dev/sda1 rw archisodevice=/dev/sdb')
    def test_get_boot_device_from_cmdline(self, mock_file):
        """Test boot device detection from /proc/cmdline."""
        result = self.detector._get_boot_device()
        self.assertEqual(result, 'sdb')
        mock_file.assert_called_with('/proc/cmdline', 'r')
    
    @patch('builtins.open', new_callable=mock_open, read_data='root=/dev/sda1 rw')
    @patch('pathlib.Path.exists')
    @patch('pathlib.Path.iterdir')
    def test_get_boot_device_fallback_to_removable(self, mock_iterdir, mock_exists, mock_file):
        """Test fallback to removable device detection."""
        # Mock /sys/block directory structure
        mock_device = MagicMock()
        mock_device.name = 'sdb'
        mock_device.is_dir.return_value = True
        mock_iterdir.return_value = [mock_device]
        
        # Mock removable file
        mock_exists.return_value = True
        
        with patch('builtins.open', mock_open(read_data='1')):
            result = self.detector._get_boot_device()
            self.assertEqual(result, 'sdb')
    
    @patch('subprocess.run')
    def test_detect_usb_speed_via_lsusb(self, mock_run):
        """Test USB speed detection via lsusb command."""
        # Test USB 3.0 detection
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "Bus 001 Device 002: ID 1234:5678 USB 3.0 Device 5000M"
        
        result = self.detector._detect_usb_speed_via_lsusb('sdb')
        self.assertEqual(result, USBSpeed.USB_3_0)
        
        # Test USB 2.0 detection
        mock_run.return_value.stdout = "Bus 001 Device 002: ID 1234:5678 Hi-Speed USB Device 480M"
        result = self.detector._detect_usb_speed_via_lsusb('sdb')
        self.assertEqual(result, USBSpeed.USB_2_0)
        
        # Test command failure
        mock_run.return_value.returncode = 1
        result = self.detector._detect_usb_speed_via_lsusb('sdb')
        self.assertEqual(result, USBSpeed.UNKNOWN)
    
    def test_auto_select_display_manager(self):
        """Test automatic display manager selection."""
        # Test with USB 2.0 - should select sway
        result = self.detector.auto_select_display_manager(USBSpeed.USB_2_0)
        self.assertEqual(result, DisplayManager.SWAY)
        
        # Test with USB 3.0 - should still select sway (consistent experience)
        result = self.detector.auto_select_display_manager(USBSpeed.USB_3_0)
        self.assertEqual(result, DisplayManager.SWAY)
        
        # Test with unknown speed - should select sway
        result = self.detector.auto_select_display_manager(USBSpeed.UNKNOWN)
        self.assertEqual(result, DisplayManager.SWAY)
    
    @patch('builtins.open', new_callable=mock_open, read_data='MemTotal:        8388608 kB')
    def test_get_memory_info(self, mock_file):
        """Test memory information detection."""
        result = self.detector._get_memory_info()
        self.assertEqual(result, 8)  # 8388608 kB = 8 GB
        mock_file.assert_called_with('/proc/meminfo', 'r')
    
    @patch('builtins.open', new_callable=mock_open, 
           read_data='processor\t: 0\nprocessor\t: 1\nprocessor\t: 2\nprocessor\t: 3\n')
    def test_get_cpu_cores(self, mock_file):
        """Test CPU core count detection."""
        result = self.detector._get_cpu_cores()
        self.assertEqual(result, 4)
        mock_file.assert_called_with('/proc/cpuinfo', 'r')
    
    def test_is_error_proof_mode(self):
        """Test error-proof mode detection."""
        # Should always return True according to design
        result = self.detector.is_error_proof_mode()
        self.assertTrue(result)
    
    @patch.object(HardwareDetector, 'detect_usb_speed')
    @patch.object(HardwareDetector, '_get_memory_info')
    @patch.object(HardwareDetector, '_get_cpu_cores')
    @patch.object(HardwareDetector, '_get_boot_device')
    def test_get_hardware_info(self, mock_boot_device, mock_cpu_cores, 
                              mock_memory, mock_usb_speed):
        """Test comprehensive hardware information gathering."""
        # Mock return values
        mock_usb_speed.return_value = USBSpeed.USB_3_0
        mock_memory.return_value = 8
        mock_cpu_cores.return_value = 4
        mock_boot_device.return_value = 'sdb'
        
        result = self.detector.get_hardware_info()
        
        self.assertIsInstance(result, HardwareInfo)
        self.assertEqual(result.storage_speed, USBSpeed.USB_3_0)
        self.assertEqual(result.memory_gb, 8)
        self.assertEqual(result.cpu_cores, 4)
        self.assertEqual(result.recommended_display_manager, DisplayManager.SWAY)
        self.assertEqual(result.boot_device, 'sdb')
        self.assertEqual(result.boot_device_path, '/dev/sdb')
    
    @patch.object(HardwareDetector, '_get_boot_device')
    def test_detect_usb_speed_no_boot_device(self, mock_boot_device):
        """Test USB speed detection when boot device cannot be determined."""
        mock_boot_device.return_value = None
        
        result = self.detector.detect_usb_speed()
        self.assertEqual(result, USBSpeed.UNKNOWN)
    
    @patch.object(HardwareDetector, '_get_boot_device')
    @patch('pathlib.Path.exists')
    def test_detect_usb_speed_device_not_found(self, mock_exists, mock_boot_device):
        """Test USB speed detection when device path doesn't exist."""
        mock_boot_device.return_value = 'sdb'
        mock_exists.return_value = False
        
        result = self.detector.detect_usb_speed()
        self.assertEqual(result, USBSpeed.UNKNOWN)
    
    @patch.object(HardwareDetector, '_get_boot_device')
    @patch('pathlib.Path.exists')
    @patch('builtins.open', side_effect=IOError("Permission denied"))
    def test_detect_usb_speed_io_error(self, mock_open, mock_exists, mock_boot_device):
        """Test USB speed detection with I/O errors."""
        mock_boot_device.return_value = 'sdb'
        mock_exists.return_value = True
        
        result = self.detector.detect_usb_speed()
        self.assertEqual(result, USBSpeed.UNKNOWN)


class TestUSBSpeedEnum(unittest.TestCase):
    """Test cases for USBSpeed enum."""
    
    def test_usb_speed_values(self):
        """Test USB speed enum values."""
        self.assertEqual(USBSpeed.USB_1_0.value, "1.0")
        self.assertEqual(USBSpeed.USB_1_1.value, "1.1")
        self.assertEqual(USBSpeed.USB_2_0.value, "2.0")
        self.assertEqual(USBSpeed.USB_3_0.value, "3.0")
        self.assertEqual(USBSpeed.USB_3_1.value, "3.1")
        self.assertEqual(USBSpeed.USB_3_2.value, "3.2")
        self.assertEqual(USBSpeed.UNKNOWN.value, "unknown")


class TestDisplayManagerEnum(unittest.TestCase):
    """Test cases for DisplayManager enum."""
    
    def test_display_manager_values(self):
        """Test DisplayManager enum values."""
        self.assertEqual(DisplayManager.SWAY.value, "sway")
        self.assertEqual(DisplayManager.HYPRLAND.value, "hyprland")


class TestHardwareInfo(unittest.TestCase):
    """Test cases for HardwareInfo dataclass."""
    
    def test_hardware_info_creation(self):
        """Test HardwareInfo dataclass creation."""
        info = HardwareInfo(
            storage_speed=USBSpeed.USB_3_0,
            memory_gb=8,
            cpu_cores=4,
            recommended_display_manager=DisplayManager.SWAY,
            boot_device='sdb',
            boot_device_path='/dev/sdb'
        )
        
        self.assertEqual(info.storage_speed, USBSpeed.USB_3_0)
        self.assertEqual(info.memory_gb, 8)
        self.assertEqual(info.cpu_cores, 4)
        self.assertEqual(info.recommended_display_manager, DisplayManager.SWAY)
        self.assertEqual(info.boot_device, 'sdb')
        self.assertEqual(info.boot_device_path, '/dev/sdb')
    
    def test_hardware_info_defaults(self):
        """Test HardwareInfo with default values."""
        info = HardwareInfo(
            storage_speed=USBSpeed.USB_2_0,
            memory_gb=4,
            cpu_cores=2,
            recommended_display_manager=DisplayManager.SWAY
        )
        
        self.assertIsNone(info.boot_device)
        self.assertIsNone(info.boot_device_path)


if __name__ == '__main__':
    unittest.main()