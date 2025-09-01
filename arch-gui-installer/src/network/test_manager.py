"""
Unit tests for network manager module.
"""

import unittest
import subprocess
from unittest.mock import patch, Mock, MagicMock, call
from pathlib import Path
import sys

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from network.manager import NetworkManager, NetworkConfig, ConnectionResult, NetworkStatus


class TestNetworkManager(unittest.TestCase):
    """Test cases for NetworkManager class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.network_manager = NetworkManager()
    
    @patch('subprocess.run')
    def test_scan_wifi_networks_success(self, mock_run):
        """Test successful WiFi network scanning"""
        # Mock nmcli output
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = """TestNetwork1:WPA2:85:*
TestNetwork2:WPA:70:
OpenNetwork::60:
TestNetwork3:WPA2:90:*"""
        
        networks = self.network_manager.scan_wifi_networks()
        
        self.assertEqual(len(networks), 4)
        
        # Check first network
        self.assertEqual(networks[0]['ssid'], 'TestNetwork1')
        self.assertEqual(networks[0]['security'], 'WPA2')
        self.assertEqual(networks[0]['signal_strength'], 85)
        self.assertTrue(networks[0]['in_use'])
        
        # Check open network
        open_network = next(n for n in networks if n['ssid'] == 'OpenNetwork')
        self.assertEqual(open_network['security'], 'Open')
        self.assertFalse(open_network['in_use'])
    
    @patch('subprocess.run')
    def test_scan_wifi_networks_failure(self, mock_run):
        """Test WiFi network scanning failure"""
        mock_run.return_value.returncode = 1
        mock_run.return_value.stderr = "Device not found"
        
        networks = self.network_manager.scan_wifi_networks()
        
        self.assertEqual(len(networks), 0)
    
    @patch('subprocess.run')
    def test_connect_to_wifi_success(self, mock_run):
        """Test successful WiFi connection"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "Connection activated"
        
        result = self.network_manager.connect_to_wifi("TestNetwork", "password123")
        
        self.assertEqual(result.success, True)
        self.assertEqual(result.connection_name, "TestNetwork")
        self.assertIn("successfully", result.message.lower())
        
        # Verify nmcli was called with correct parameters
        mock_run.assert_called_with([
            'nmcli', 'device', 'wifi', 'connect', 'TestNetwork',
            'password', 'password123'
        ], capture_output=True, text=True, timeout=30)
    
    @patch('subprocess.run')
    def test_connect_to_wifi_failure(self, mock_run):
        """Test WiFi connection failure"""
        mock_run.return_value.returncode = 1
        mock_run.return_value.stderr = "Connection failed: wrong password"
        
        result = self.network_manager.connect_to_wifi("TestNetwork", "wrongpassword")
        
        self.assertEqual(result.success, False)
        self.assertIn("wrong password", result.error_message.lower())
    
    @patch('subprocess.run')
    def test_connect_to_wifi_timeout(self, mock_run):
        """Test WiFi connection timeout"""
        mock_run.side_effect = subprocess.TimeoutExpired(['nmcli'], 30)
        
        result = self.network_manager.connect_to_wifi("TestNetwork", "password123")
        
        self.assertEqual(result.success, False)
        self.assertIn("timeout", result.error_message.lower())
    
    @patch('subprocess.run')
    def test_connect_to_open_wifi(self, mock_run):
        """Test connection to open WiFi network"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "Connection activated"
        
        result = self.network_manager.connect_to_wifi("OpenNetwork", "")
        
        self.assertEqual(result.success, True)
        
        # Verify nmcli was called without password parameter
        mock_run.assert_called_with([
            'nmcli', 'device', 'wifi', 'connect', 'OpenNetwork'
        ], capture_output=True, text=True, timeout=30)
    
    @patch('subprocess.run')
    def test_connect_to_ethernet_success(self, mock_run):
        """Test successful ethernet connection"""
        # Mock device listing
        mock_run.side_effect = [
            # First call: list ethernet devices
            Mock(returncode=0, stdout="eth0:ethernet:connected:Wired connection 1\n"),
            # Second call: connect to ethernet
            Mock(returncode=0, stdout="Connection activated")
        ]
        
        result = self.network_manager.connect_to_ethernet()
        
        self.assertEqual(result.success, True)
        self.assertEqual(result.connection_name, "Wired connection 1")
    
    @patch('subprocess.run')
    def test_connect_to_ethernet_no_device(self, mock_run):
        """Test ethernet connection with no device available"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = ""
        
        result = self.network_manager.connect_to_ethernet()
        
        self.assertEqual(result.success, False)
        self.assertIn("no ethernet", result.error_message.lower())
    
    @patch('subprocess.run')
    def test_validate_internet_connection_success(self, mock_run):
        """Test successful internet connection validation"""
        mock_run.return_value.returncode = 0
        
        is_connected = self.network_manager.validate_internet_connection()
        
        self.assertTrue(is_connected)
        mock_run.assert_called_with([
            'ping', '-c', '3', '-W', '5', '8.8.8.8'
        ], capture_output=True, timeout=15)
    
    @patch('subprocess.run')
    def test_validate_internet_connection_failure(self, mock_run):
        """Test internet connection validation failure"""
        mock_run.return_value.returncode = 1
        
        is_connected = self.network_manager.validate_internet_connection()
        
        self.assertFalse(is_connected)
    
    @patch('subprocess.run')
    def test_validate_internet_connection_timeout(self, mock_run):
        """Test internet connection validation timeout"""
        mock_run.side_effect = subprocess.TimeoutExpired(['ping'], 15)
        
        is_connected = self.network_manager.validate_internet_connection()
        
        self.assertFalse(is_connected)
    
    @patch('subprocess.run')
    def test_get_connection_status_connected(self, mock_run):
        """Test getting connection status when connected"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = """wlan0:wifi:connected:TestNetwork
eth0:ethernet:unavailable:"""
        
        status = self.network_manager.get_connection_status()
        
        self.assertEqual(status.is_connected, True)
        self.assertEqual(status.connection_type, "wifi")
        self.assertEqual(status.device_name, "wlan0")
        self.assertEqual(status.connection_name, "TestNetwork")
    
    @patch('subprocess.run')
    def test_get_connection_status_disconnected(self, mock_run):
        """Test getting connection status when disconnected"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = """wlan0:wifi:disconnected:
eth0:ethernet:unavailable:"""
        
        status = self.network_manager.get_connection_status()
        
        self.assertEqual(status.is_connected, False)
        self.assertEqual(status.connection_type, "none")
        self.assertIsNone(status.device_name)
        self.assertIsNone(status.connection_name)
    
    @patch('subprocess.run')
    def test_disconnect_all_success(self, mock_run):
        """Test successful disconnection of all networks"""
        mock_run.return_value.returncode = 0
        
        result = self.network_manager.disconnect_all()
        
        self.assertTrue(result)
        mock_run.assert_called_with([
            'nmcli', 'networking', 'off'
        ], capture_output=True, text=True)
    
    @patch('subprocess.run')
    def test_disconnect_all_failure(self, mock_run):
        """Test disconnection failure"""
        mock_run.return_value.returncode = 1
        
        result = self.network_manager.disconnect_all()
        
        self.assertFalse(result)
    
    @patch('subprocess.run')
    def test_enable_networking_success(self, mock_run):
        """Test successful network enabling"""
        mock_run.return_value.returncode = 0
        
        result = self.network_manager.enable_networking()
        
        self.assertTrue(result)
        mock_run.assert_called_with([
            'nmcli', 'networking', 'on'
        ], capture_output=True, text=True)
    
    @patch('subprocess.run')
    def test_get_saved_connections(self, mock_run):
        """Test getting saved connections"""
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = """TestNetwork1:wifi:
TestNetwork2:wifi:
Wired connection 1:ethernet:"""
        
        connections = self.network_manager.get_saved_connections()
        
        self.assertEqual(len(connections), 3)
        self.assertEqual(connections[0]['name'], 'TestNetwork1')
        self.assertEqual(connections[0]['type'], 'wifi')
        self.assertEqual(connections[2]['name'], 'Wired connection 1')
        self.assertEqual(connections[2]['type'], 'ethernet')
    
    @patch('subprocess.run')
    def test_delete_connection_success(self, mock_run):
        """Test successful connection deletion"""
        mock_run.return_value.returncode = 0
        
        result = self.network_manager.delete_connection("TestNetwork")
        
        self.assertTrue(result)
        mock_run.assert_called_with([
            'nmcli', 'connection', 'delete', 'TestNetwork'
        ], capture_output=True, text=True)
    
    @patch('subprocess.run')
    def test_delete_connection_failure(self, mock_run):
        """Test connection deletion failure"""
        mock_run.return_value.returncode = 1
        
        result = self.network_manager.delete_connection("NonexistentNetwork")
        
        self.assertFalse(result)
    
    def test_is_valid_ssid(self):
        """Test SSID validation"""
        # Valid SSIDs
        self.assertTrue(self.network_manager.is_valid_ssid("TestNetwork"))
        self.assertTrue(self.network_manager.is_valid_ssid("Network-123"))
        self.assertTrue(self.network_manager.is_valid_ssid("A" * 32))  # Max length
        
        # Invalid SSIDs
        self.assertFalse(self.network_manager.is_valid_ssid(""))  # Empty
        self.assertFalse(self.network_manager.is_valid_ssid("A" * 33))  # Too long
        self.assertFalse(self.network_manager.is_valid_ssid("Test\x00Network"))  # Null byte
    
    def test_is_valid_password(self):
        """Test password validation"""
        # Valid passwords
        self.assertTrue(self.network_manager.is_valid_password("password123"))
        self.assertTrue(self.network_manager.is_valid_password("A" * 63))  # Max length
        self.assertTrue(self.network_manager.is_valid_password("12345678"))  # Min length
        
        # Invalid passwords
        self.assertFalse(self.network_manager.is_valid_password("1234567"))  # Too short
        self.assertFalse(self.network_manager.is_valid_password("A" * 64))  # Too long
        self.assertFalse(self.network_manager.is_valid_password(""))  # Empty


class TestNetworkConfig(unittest.TestCase):
    """Test cases for NetworkConfig dataclass"""
    
    def test_network_config_creation(self):
        """Test NetworkConfig creation"""
        config = NetworkConfig(
            connection_type="wifi",
            ssid="TestNetwork",
            device="wlan0",
            connection_name="TestNetwork",
            is_connected=True
        )
        
        self.assertEqual(config.connection_type, "wifi")
        self.assertEqual(config.ssid, "TestNetwork")
        self.assertEqual(config.device, "wlan0")
        self.assertEqual(config.connection_name, "TestNetwork")
        self.assertTrue(config.is_connected)
    
    def test_network_config_defaults(self):
        """Test NetworkConfig with default values"""
        config = NetworkConfig(
            connection_type="ethernet",
            device="eth0",
            is_connected=True
        )
        
        self.assertIsNone(config.ssid)
        self.assertIsNone(config.connection_name)


class TestConnectionResult(unittest.TestCase):
    """Test cases for ConnectionResult dataclass"""
    
    def test_connection_result_success(self):
        """Test successful ConnectionResult"""
        result = ConnectionResult(
            success=True,
            connection_name="TestNetwork",
            message="Connected successfully"
        )
        
        self.assertTrue(result.success)
        self.assertEqual(result.connection_name, "TestNetwork")
        self.assertEqual(result.message, "Connected successfully")
        self.assertIsNone(result.error_message)
    
    def test_connection_result_failure(self):
        """Test failed ConnectionResult"""
        result = ConnectionResult(
            success=False,
            error_message="Connection failed"
        )
        
        self.assertFalse(result.success)
        self.assertEqual(result.error_message, "Connection failed")
        self.assertIsNone(result.connection_name)
        self.assertIsNone(result.message)


class TestNetworkStatus(unittest.TestCase):
    """Test cases for NetworkStatus dataclass"""
    
    def test_network_status_connected(self):
        """Test NetworkStatus when connected"""
        status = NetworkStatus(
            is_connected=True,
            connection_type="wifi",
            device_name="wlan0",
            connection_name="TestNetwork"
        )
        
        self.assertTrue(status.is_connected)
        self.assertEqual(status.connection_type, "wifi")
        self.assertEqual(status.device_name, "wlan0")
        self.assertEqual(status.connection_name, "TestNetwork")
    
    def test_network_status_disconnected(self):
        """Test NetworkStatus when disconnected"""
        status = NetworkStatus(
            is_connected=False,
            connection_type="none"
        )
        
        self.assertFalse(status.is_connected)
        self.assertEqual(status.connection_type, "none")
        self.assertIsNone(status.device_name)
        self.assertIsNone(status.connection_name)


if __name__ == '__main__':
    unittest.main()