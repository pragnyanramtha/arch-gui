#!/usr/bin/env python3
"""
Integration test for error handling system with installer components.

Tests the complete error handling flow including network manager,
hardware detector, and configuration generator integration.
"""

import sys
import os
import tempfile
from unittest.mock import Mock, patch

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from error_handling import (
    setup_error_handling, setup_logging, get_logger,
    NetworkError, HardwareError, ConfigurationError
)


def test_network_manager_integration():
    """Test error handling integration with network manager"""
    print("Testing NetworkManager integration...")
    
    try:
        from network.manager import NetworkManager
        
        # Create network manager
        nm = NetworkManager()
        
        # Test WiFi connection with invalid network
        result = nm.connect_to_wifi("nonexistent-network", "password")
        
        if not result.success:
            print("✓ NetworkManager properly handles connection failures")
        else:
            print("⚠ NetworkManager didn't fail as expected (might be real network)")
        
        # Test internet connectivity
        has_internet, message = nm.validate_internet_connection(timeout=2)
        print(f"✓ Internet connectivity test: {has_internet} - {message}")
        
    except Exception as e:
        print(f"✗ NetworkManager integration test failed: {e}")
        return False
    
    return True


def test_hardware_detector_integration():
    """Test error handling integration with hardware detector"""
    print("Testing HardwareDetector integration...")
    
    try:
        from hardware.detector import HardwareDetector
        
        # Create hardware detector
        detector = HardwareDetector()
        
        # Test hardware info gathering
        hardware_info = detector.get_hardware_info()
        
        print(f"✓ Hardware detection completed:")
        print(f"  - USB Speed: {hardware_info.storage_speed.value}")
        print(f"  - Memory: {hardware_info.memory_gb}GB")
        print(f"  - CPU Cores: {hardware_info.cpu_cores}")
        print(f"  - Display Manager: {hardware_info.recommended_display_manager.value}")
        
    except Exception as e:
        print(f"✗ HardwareDetector integration test failed: {e}")
        return False
    
    return True


def test_config_generator_integration():
    """Test error handling integration with config generator"""
    print("Testing ConfigGenerator integration...")
    
    try:
        from config.generator import ConfigGenerator
        from config.models import GUIConfig, HardwareInfo, NetworkConfig, PartitionConfig, UserConfig, DesktopConfig
        from hardware.detector import USBSpeed, DisplayManager
        
        # Create mock configuration
        hardware_info = HardwareInfo(
            storage_speed=USBSpeed.USB_3_0,
            memory_gb=8,
            cpu_cores=4,
            recommended_display_manager=DisplayManager.SWAY,
            boot_device="sda"
        )
        
        network_config = NetworkConfig(
            is_connected=True,
            connection_type="wifi",
            interface="wlan0"
        )
        
        partition_config = PartitionConfig(
            selected_disk="sda",
            partition_scheme="auto",
            filesystem="ext4",
            enable_encryption=False
        )
        
        user_config = UserConfig(
            username="testuser",
            password_hash="$6$test$hash",
            is_admin=True
        )
        
        desktop_config = DesktopConfig(
            enable_end4_rice=False,
            additional_packages=[]
        )
        
        gui_config = GUIConfig(
            hardware=hardware_info,
            network=network_config,
            partitions=partition_config,
            user=user_config,
            desktop=desktop_config
        )
        
        # Test config generation
        generator = ConfigGenerator()
        config = generator.generate_archinstall_config(gui_config)
        
        print("✓ Configuration generation completed")
        print(f"  - Config sections: {list(config.get('config', {}).keys())}")
        
        # Test validation
        is_valid, errors = generator.validate_archinstall_config(config)
        if is_valid:
            print("✓ Generated configuration is valid")
        else:
            print(f"⚠ Configuration validation issues: {errors}")
        
    except Exception as e:
        print(f"✗ ConfigGenerator integration test failed: {e}")
        return False
    
    return True


def test_error_flow_simulation():
    """Test complete error handling flow"""
    print("Testing complete error handling flow...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        # Set up error handling system
        logger = setup_logging(log_dir=temp_dir)
        error_handler = setup_error_handling(parent_window=None)
        error_handler.suppress_dialogs(True)  # Suppress dialogs for testing
        
        # Simulate various error scenarios
        test_errors = [
            NetworkError(
                message="WiFi connection timeout",
                network_type="wifi",
                device="wlan0"
            ),
            HardwareError(
                message="USB speed detection failed",
                hardware_component="usb_storage"
            ),
            ConfigurationError(
                message="Invalid disk configuration",
                config_section="disk_config",
                validation_errors=["Missing disk path"]
            )
        ]
        
        for error in test_errors:
            print(f"  Testing error flow for: {type(error).__name__}")
            
            # Handle error through error handler
            recovery_success = error_handler.handle_error(
                error,
                context={'test': True, 'error_type': type(error).__name__},
                show_dialog=False,
                auto_recover=True
            )
            
            print(f"    Recovery attempted: {recovery_success}")
        
        # Check that logs were created
        log_files = logger.get_log_files()
        for log_type, log_path in log_files.items():
            if log_path.exists():
                print(f"  ✓ {log_type} log created: {log_path.name}")
            else:
                print(f"  ✗ {log_type} log missing")
        
        # Get error statistics
        stats = error_handler.get_error_statistics()
        print(f"  ✓ Error statistics: {stats['recovery_stats']['total_attempts']} recovery attempts")
    
    return True


def test_gui_integration():
    """Test GUI component integration (mock)"""
    print("Testing GUI integration (mocked)...")
    
    try:
        # Mock GTK components since we can't run GUI in test
        with patch('gi.repository.Gtk'), patch('gi.repository.Adw'):
            from gui.screens.base_screen import BaseScreen
            
            # Create mock screen manager
            mock_screen_manager = Mock()
            mock_screen_manager.window = Mock()
            mock_screen_manager.error_handler = setup_error_handling(parent_window=None)
            
            # Create mock screen
            class TestScreen(BaseScreen):
                def get_screen_id(self):
                    return "test"
                
                def create_content(self):
                    return Mock()
            
            screen = TestScreen(mock_screen_manager, {})
            
            # Test error handling in screen
            test_error = NetworkError("Test GUI error")
            screen.handle_error(test_error, {'gui_test': True})
            
            print("✓ GUI integration test completed (mocked)")
            
    except Exception as e:
        print(f"✗ GUI integration test failed: {e}")
        return False
    
    return True


def main():
    """Run all integration tests"""
    print("Starting error handling integration tests...\n")
    
    test_results = []
    
    try:
        # Run individual component tests
        test_results.append(("NetworkManager", test_network_manager_integration()))
        test_results.append(("HardwareDetector", test_hardware_detector_integration()))
        test_results.append(("ConfigGenerator", test_config_generator_integration()))
        test_results.append(("Error Flow", test_error_flow_simulation()))
        test_results.append(("GUI Integration", test_gui_integration()))
        
        # Print results summary
        print("\n" + "="*50)
        print("INTEGRATION TEST RESULTS")
        print("="*50)
        
        passed = 0
        total = len(test_results)
        
        for test_name, result in test_results:
            status = "PASS" if result else "FAIL"
            print(f"{test_name:20} : {status}")
            if result:
                passed += 1
        
        print("="*50)
        print(f"Tests passed: {passed}/{total}")
        
        if passed == total:
            print("All integration tests passed! ✓")
            return 0
        else:
            print("Some integration tests failed! ✗")
            return 1
            
    except Exception as e:
        print(f"Integration test suite failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())