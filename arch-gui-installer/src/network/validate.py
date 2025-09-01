#!/usr/bin/env python3
"""Validation script for network configuration components."""

import sys
import os
from unittest.mock import Mock, patch

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_network_manager_import():
    """Test that NetworkManager can be imported."""
    try:
        from network.manager import NetworkManager, NetworkInfo, NetworkType, ConnectionResult
        print("✓ NetworkManager imports successfully")
        return True
    except ImportError as e:
        print(f"✗ NetworkManager import failed: {e}")
        return False

def test_network_manager_creation():
    """Test that NetworkManager can be created with mocked subprocess."""
    try:
        with patch('network.manager.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            from network.manager import NetworkManager
            nm = NetworkManager()
            print("✓ NetworkManager creates successfully")
            return True
    except Exception as e:
        print(f"✗ NetworkManager creation failed: {e}")
        return False

def test_network_manager_methods():
    """Test NetworkManager methods with mocked data."""
    try:
        with patch('network.manager.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            from network.manager import NetworkManager
            nm = NetworkManager()
            
            # Test WiFi device detection
            mock_run.return_value.stdout = "wlan0:wifi\neth0:ethernet\n"
            wifi_devices = nm.get_wifi_devices()
            assert 'wlan0' in wifi_devices
            print("✓ WiFi device detection works")
            
            # Test ethernet device detection
            ethernet_devices = nm.get_ethernet_devices()
            assert 'eth0' in ethernet_devices
            print("✓ Ethernet device detection works")
            
            # Test WiFi scanning
            with patch('network.manager.time.sleep'):  # Mock sleep to speed up test
                mock_run.side_effect = [
                    Mock(returncode=0),  # rescan
                    Mock(stdout="TestNetwork:85:WPA2:wlan0\n", returncode=0)  # list
                ]
                networks = nm.scan_wifi_networks()
                assert len(networks) == 1
                assert networks[0].ssid == "TestNetwork"
                print("✓ WiFi scanning works")
            
            # Test connection
            mock_run.side_effect = [Mock(returncode=0)]
            result = nm.connect_to_wifi("TestNetwork", "password")
            assert result.success
            print("✓ WiFi connection works")
            
            return True
    except Exception as e:
        print(f"✗ NetworkManager methods test failed: {e}")
        return False

def test_gui_imports():
    """Test that GUI components can be imported."""
    try:
        import gi
        gi.require_version('Gtk', '4.0')
        gi.require_version('Adw', '1')
        from gi.repository import Gtk, Adw
        from network.gui import NetworkConfigurationGUI, NetworkListRow, PasswordDialog
        print("✓ GUI components import successfully")
        return True
    except ImportError as e:
        print(f"✗ GUI import failed (this is expected if GTK4 is not available): {e}")
        return False
    except Exception as e:
        print(f"✗ GUI import failed: {e}")
        return False

def test_data_structures():
    """Test data structure creation."""
    try:
        from network.manager import NetworkInfo, NetworkType, ConnectionResult
        
        # Test NetworkInfo
        network = NetworkInfo(
            ssid="TestNetwork",
            signal_strength=85,
            security="WPA2",
            network_type=NetworkType.WIFI,
            device="wlan0"
        )
        assert network.ssid == "TestNetwork"
        print("✓ NetworkInfo data structure works")
        
        # Test ConnectionResult
        result = ConnectionResult(success=True, message="Connected", connection_name="test")
        assert result.success
        assert result.message == "Connected"
        print("✓ ConnectionResult data structure works")
        
        return True
    except Exception as e:
        print(f"✗ Data structures test failed: {e}")
        return False

def main():
    """Run all validation tests."""
    print("Validating network configuration components...")
    print("=" * 50)
    
    tests = [
        test_network_manager_import,
        test_network_manager_creation,
        test_network_manager_methods,
        test_data_structures,
        test_gui_imports,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"Validation Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All network configuration components are working correctly!")
        return 0
    else:
        print("✗ Some components have issues (this may be expected if GTK4 is not available)")
        return 1

if __name__ == '__main__':
    sys.exit(main())