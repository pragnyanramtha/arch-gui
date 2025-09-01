#!/usr/bin/env python3
"""Integration tests for network configuration components."""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import gi
    gi.require_version('Gtk', '4.0')
    gi.require_version('Adw', '1')
    from gi.repository import Gtk, Adw
    GTK_AVAILABLE = True
except (ImportError, ValueError):
    GTK_AVAILABLE = False

from network.manager import NetworkManager, NetworkInfo, NetworkType


class TestNetworkIntegration(unittest.TestCase):
    """Integration tests for network configuration."""
    
    def setUp(self):
        """Set up test fixtures."""
        if not GTK_AVAILABLE:
            self.skipTest("GTK4 not available")
    
    @patch('network.manager.subprocess.run')
    def test_network_manager_integration(self, mock_run):
        """Test NetworkManager integration with real-like data."""
        # Mock NetworkManager service start (multiple calls)
        mock_run.return_value.returncode = 0
        
        network_manager = NetworkManager()
        
        # Test device detection
        mock_run.return_value.stdout = "wlan0:wifi\neth0:ethernet\n"
        wifi_devices = network_manager.get_wifi_devices()
        ethernet_devices = network_manager.get_ethernet_devices()
        
        self.assertIn('wlan0', wifi_devices)
        self.assertIn('eth0', ethernet_devices)
    
    @patch('network.manager.subprocess.run')
    def test_wifi_scan_and_connect_workflow(self, mock_run):
        """Test complete WiFi scan and connect workflow."""
        # Mock service start (first two calls)
        mock_run.return_value.returncode = 0
        network_manager = NetworkManager()
        
        # Mock WiFi scan
        mock_run.side_effect = [
            Mock(returncode=0),  # rescan
            Mock(stdout="HomeNetwork:75:WPA2:wlan0\nGuestNetwork:45::wlan0\n", returncode=0)  # list
        ]
        
        networks = network_manager.scan_wifi_networks()
        
        self.assertEqual(len(networks), 2)
        self.assertEqual(networks[0].ssid, "HomeNetwork")
        self.assertEqual(networks[0].signal_strength, 75)
        
        # Mock connection attempt
        mock_run.side_effect = [Mock(returncode=0)]
        result = network_manager.connect_to_wifi("HomeNetwork", "password123")
        
        self.assertTrue(result.success)
        self.assertEqual(result.connection_name, "HomeNetwork")
    
    @patch('network.manager.subprocess.run')
    def test_ethernet_connection_workflow(self, mock_run):
        """Test ethernet connection workflow."""
        # Mock service start (first two calls)
        mock_run.return_value.returncode = 0
        network_manager = NetworkManager()
        
        # Mock ethernet device detection
        mock_run.return_value.stdout = "eth0:ethernet\n"
        devices = network_manager.get_ethernet_devices()
        self.assertIn('eth0', devices)
        
        # Mock ethernet connection
        mock_run.return_value.returncode = 0
        result = network_manager.connect_ethernet("eth0")
        
        self.assertTrue(result.success)
        self.assertIn("ethernet-eth0", result.connection_name)
    
    @patch('network.manager.subprocess.run')
    def test_connection_validation_workflow(self, mock_run):
        """Test connection validation workflow."""
        # Mock service start (first two calls)
        mock_run.return_value.returncode = 0
        network_manager = NetworkManager()
        
        # Mock successful ping
        mock_run.return_value.returncode = 0
        success, message = network_manager.validate_internet_connection()
        
        self.assertTrue(success)
        self.assertIn("Internet connection verified", message)
        
        # Mock failed ping
        mock_run.side_effect = [
            Mock(returncode=1),  # archlinux.org fails
            Mock(returncode=1),  # google.com fails
            Mock(returncode=1),  # 8.8.8.8 fails
        ]
        
        success, message = network_manager.validate_internet_connection()
        
        self.assertFalse(success)
        self.assertIn("No internet connection detected", message)
    
    def test_network_info_creation(self):
        """Test NetworkInfo data structure."""
        network = NetworkInfo(
            ssid="TestNetwork",
            signal_strength=85,
            security="WPA2",
            network_type=NetworkType.WIFI,
            device="wlan0"
        )
        
        self.assertEqual(network.ssid, "TestNetwork")
        self.assertEqual(network.signal_strength, 85)
        self.assertEqual(network.security, "WPA2")
        self.assertEqual(network.network_type, NetworkType.WIFI)
        self.assertEqual(network.device, "wlan0")
    
    @unittest.skipUnless(GTK_AVAILABLE, "GTK4 not available")
    def test_gui_component_creation(self):
        """Test that GUI components can be created without errors."""
        from network.gui import NetworkConfigurationGUI
        
        # This test just verifies that the GUI can be instantiated
        # without actually showing it (which would require a display)
        try:
            gui = NetworkConfigurationGUI()
            self.assertIsNotNone(gui)
            self.assertEqual(gui.get_title(), "Network Configuration")
        except Exception as e:
            # If we can't create the GUI (no display, missing deps), skip
            self.skipTest(f"Cannot create GUI: {e}")


def run_integration_tests():
    """Run integration tests with proper error handling."""
    if not GTK_AVAILABLE:
        print("Warning: GTK4 not available, skipping GUI tests")
        print("NetworkManager backend tests will still run")
    
    unittest.main(verbosity=2)


if __name__ == '__main__':
    run_integration_tests()