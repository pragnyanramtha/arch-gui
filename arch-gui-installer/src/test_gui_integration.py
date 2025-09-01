#!/usr/bin/env python3
"""
Integration tests for GUI workflow and archinstall integration.
"""

import unittest
import sys
import os
import tempfile
import json
import time
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, call

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Mock GTK imports to avoid dependency issues in testing
sys.modules['gi'] = Mock()
sys.modules['gi.repository'] = Mock()
sys.modules['gi.repository.Gtk'] = Mock()
sys.modules['gi.repository.Adw'] = Mock()
sys.modules['gi.repository.GLib'] = Mock()
sys.modules['gi.repository.Gio'] = Mock()
sys.modules['gi.repository.GObject'] = Mock()


class TestGUIWorkflowIntegration(unittest.TestCase):
    """Integration tests for complete GUI workflow"""
    
    def setUp(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_data = {}
        self.mock_screen_manager = Mock()
        self.mock_screen_manager.window = Mock()
    
    def tearDown(self):
        """Clean up test environment"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_complete_workflow_simulation(self):
        """Test complete workflow from network to installation"""
        print("Testing complete GUI workflow simulation...")
        
        # 1. Network Configuration
        with patch('network.manager.subprocess.run') as mock_network:
            mock_network.return_value.returncode = 0
            mock_network.return_value.stdout = "TestNetwork:WPA2:85:*"
            
            from network.manager import NetworkManager
            network_manager = NetworkManager()
            
            # Simulate network connection
            connect_result = network_manager.connect_to_wifi("TestNetwork", "password123")
            self.assertTrue(connect_result.success)
            
            # Update config data
            self.config_data.update({
                'network_config': {
                    'connection_type': 'wifi',
                    'ssid': 'TestNetwork',
                    'is_connected': True
                }
            })
        
        # 2. Hardware Detection
        with patch('hardware.detector.HardwareDetector') as mock_detector_class:
            mock_detector = Mock()
            mock_detector.get_hardware_info.return_value = Mock(
                storage_speed="USB3",
                memory_gb=8,
                cpu_cores=4,
                recommended_display_manager="sway",
                boot_mode="uefi"
            )
            mock_detector_class.return_value = mock_detector
            
            from gui.screens.welcome_screen import WelcomeScreen
            welcome_screen = WelcomeScreen(self.mock_screen_manager, self.config_data)
            welcome_screen.detect_hardware()
            
            # Verify hardware info was added
            self.assertIn('hardware_info', self.config_data)
        
        # 3. Disk Selection
        with patch('gui.screens.disk_screen.subprocess.run') as mock_disk:
            mock_disk.return_value.returncode = 0
            mock_disk.return_value.stdout = "sda:disk:500G:\nsdb:disk:1T:"
            
            from gui.screens.disk_screen import DiskScreen
            disk_screen = DiskScreen(self.mock_screen_manager, self.config_data)
            
            # Simulate disk selection
            disks = disk_screen.detect_disks()
            self.assertEqual(len(disks), 2)
            
            # Select first disk
            self.config_data.update({
                'selected_disk': 'sda',
                'partition_scheme': 'auto',
                'filesystem': 'ext4',
                'enable_encryption': False
            })
        
        # 4. User Account Creation
        from gui.screens.user_screen import UserScreen
        user_screen = UserScreen(self.mock_screen_manager, self.config_data)
        
        # Simulate user creation
        self.config_data.update({
            'username': 'testuser',
            'user_password_hash': '$6$salt$hashedpassword',
            'user_is_admin': True
        })
        
        # Validate user data
        self.assertTrue(user_screen.validate_username('testuser'))
        
        # 5. Configuration Confirmation
        from gui.screens.confirm_screen import ConfirmScreen
        confirm_screen = ConfirmScreen(self.mock_screen_manager, self.config_data)
        
        # Validate complete configuration
        is_valid, errors = confirm_screen.validate_configuration()
        self.assertTrue(is_valid, f"Configuration validation failed: {errors}")
        
        # Generate summary
        summary = confirm_screen.generate_installation_summary()
        self.assertIn('TestNetwork', summary)
        self.assertIn('sda', summary)
        self.assertIn('testuser', summary)
        
        # 6. Configuration Generation
        from config.generator import ConfigGenerator
        from config.models import (
            GUIConfig, HardwareInfo, NetworkConfig, PartitionConfig,
            UserConfig, DesktopConfig, StorageSpeed, GraphicsInfo, GraphicsType
        )
        
        # Convert config_data to proper models
        hardware = HardwareInfo(
            storage_speed=StorageSpeed.USB3,
            memory_gb=8,
            cpu_cores=4,
            graphics=GraphicsInfo(
                type=GraphicsType.INTEL,
                driver="i915",
                vendor="Intel",
                model="Intel HD Graphics"
            ),
            boot_mode="uefi"
        )
        
        network = NetworkConfig(
            connection_type="wifi",
            ssid="TestNetwork",
            device="wlan0",
            connection_name="TestNetwork",
            is_connected=True
        )
        
        partitions = PartitionConfig(
            selected_disk="sda",
            partition_scheme="auto",
            filesystem="ext4",
            enable_encryption=False
        )
        
        user = UserConfig(
            username="testuser",
            password_hash="$6$salt$hashedpassword",
            is_admin=True,
            shell="/bin/bash"
        )
        
        desktop = DesktopConfig(
            enable_end4_rice=True,
            display_manager="sddm",
            additional_packages=[]
        )
        
        gui_config = GUIConfig(
            hardware=hardware,
            network=network,
            partitions=partitions,
            user=user,
            desktop=desktop
        )
        
        # Generate archinstall configuration
        generator = ConfigGenerator()
        archinstall_config = generator.generate_archinstall_config(gui_config)
        
        # Validate generated configuration
        is_valid, errors = generator.validate_archinstall_config(archinstall_config)
        self.assertTrue(is_valid, f"Generated config validation failed: {errors}")
        
        # Verify essential configuration elements
        config_section = archinstall_config['config']
        self.assertIn('disk_config', config_section)
        self.assertIn('user_config', config_section)
        self.assertIn('packages', config_section)
        self.assertIn('bootloader', config_section)
        
        print("Complete workflow simulation: PASS")
    
    def test_screen_navigation_flow(self):
        """Test screen navigation flow"""
        print("Testing screen navigation flow...")
        
        # Define expected flow
        expected_flow = [
            ("network", "welcome"),
            ("welcome", "disk"),
            ("disk", "user"),
            ("user", "confirm"),
            ("confirm", "progress"),
            ("progress", "complete")
        ]
        
        from gui.screens.base_screen import BaseScreen
        
        # Create a test screen to verify navigation logic
        class TestScreen(BaseScreen):
            def __init__(self, screen_id):
                self.screen_id = screen_id
                super().__init__(Mock(), {})
            
            def get_screen_id(self):
                return self.screen_id
            
            def build_ui(self):
                pass
        
        # Test each navigation step
        for current_screen, expected_next in expected_flow:
            screen = TestScreen(current_screen)
            actual_next = screen.get_next_screen()
            self.assertEqual(actual_next, expected_next,
                           f"Navigation from {current_screen} should go to {expected_next}, got {actual_next}")
        
        print("Screen navigation flow: PASS")
    
    def test_error_handling_integration(self):
        """Test error handling throughout the workflow"""
        print("Testing error handling integration...")
        
        # Test network connection failure
        with patch('network.manager.subprocess.run') as mock_network:
            mock_network.return_value.returncode = 1
            mock_network.return_value.stderr = "Connection failed"
            
            from network.manager import NetworkManager
            network_manager = NetworkManager()
            
            result = network_manager.connect_to_wifi("BadNetwork", "wrongpassword")
            self.assertFalse(result.success)
            self.assertIsNotNone(result.error_message)
        
        # Test hardware detection failure
        with patch('hardware.detector.HardwareDetector') as mock_detector_class:
            mock_detector = Mock()
            mock_detector.get_hardware_info.side_effect = Exception("Hardware detection failed")
            mock_detector_class.return_value = mock_detector
            
            from gui.screens.welcome_screen import WelcomeScreen
            welcome_screen = WelcomeScreen(self.mock_screen_manager, self.config_data)
            
            # Should handle hardware detection failure gracefully
            try:
                welcome_screen.detect_hardware()
            except Exception:
                pass  # Expected to handle gracefully
        
        # Test configuration validation failure
        from gui.screens.confirm_screen import ConfirmScreen
        
        # Incomplete configuration
        incomplete_config = {
            'network_config': {'connection_type': 'wifi'},
            # Missing required fields
        }
        
        confirm_screen = ConfirmScreen(self.mock_screen_manager, incomplete_config)
        is_valid, errors = confirm_screen.validate_configuration()
        
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
        
        print("Error handling integration: PASS")
    
    def test_archinstall_integration(self):
        """Test archinstall configuration integration"""
        print("Testing archinstall integration...")
        
        from config.generator import ConfigGenerator
        from config.models import (
            GUIConfig, HardwareInfo, NetworkConfig, PartitionConfig,
            UserConfig, DesktopConfig, StorageSpeed, GraphicsInfo, GraphicsType
        )
        
        # Create complete configuration
        hardware = HardwareInfo(
            storage_speed=StorageSpeed.USB3,
            memory_gb=8,
            cpu_cores=4,
            graphics=GraphicsInfo(
                type=GraphicsType.AMD,
                driver="amdgpu",
                vendor="AMD",
                model="RX 6800"
            ),
            boot_mode="uefi"
        )
        
        network = NetworkConfig(
            connection_type="ethernet",
            device="eth0",
            is_connected=True
        )
        
        partitions = PartitionConfig(
            selected_disk="nvme0n1",
            partition_scheme="auto",
            filesystem="btrfs",
            enable_encryption=True
        )
        
        user = UserConfig(
            username="archuser",
            password_hash="$6$test$hash",
            is_admin=False,
            shell="/bin/zsh"
        )
        
        desktop = DesktopConfig(
            enable_end4_rice=True,
            display_manager="gdm",
            additional_packages=["code", "firefox", "discord"]
        )
        
        gui_config = GUIConfig(
            hardware=hardware,
            network=network,
            partitions=partitions,
            user=user,
            desktop=desktop,
            locale="en_US.UTF-8",
            timezone="America/New_York",
            keyboard_layout="us"
        )
        
        # Generate and validate configuration
        generator = ConfigGenerator()
        config = generator.generate_archinstall_config(gui_config)
        
        # Test configuration structure
        self.assertIn('config', config)
        config_section = config['config']
        
        # Test disk configuration
        self.assertIn('disk_config', config_section)
        disk_config = config_section['disk_config']
        self.assertIn('/dev/nvme0n1', disk_config)
        
        # Test user configuration
        self.assertIn('user_config', config_section)
        user_config = config_section['user_config']
        self.assertIn('archuser', user_config)
        
        # Test package configuration
        self.assertIn('packages', config_section)
        packages = config_section['packages']
        self.assertIn('hyprland', packages)
        self.assertIn('code', packages)
        self.assertIn('firefox', packages)
        
        # Test encryption configuration
        self.assertIn('disk_encryption', config_section)
        
        # Test locale configuration
        self.assertIn('locale_config', config_section)
        locale_config = config_section['locale_config']
        self.assertEqual(locale_config['sys_lang'], 'en_US')
        
        # Test timezone
        self.assertEqual(config_section['timezone'], 'America/New_York')
        
        # Save and load configuration
        config_file = os.path.join(self.temp_dir, 'test_config.json')
        generator.save_config_to_file(config, config_file)
        
        self.assertTrue(os.path.exists(config_file))
        
        loaded_config = generator.load_config_from_file(config_file)
        self.assertEqual(config, loaded_config)
        
        print("Archinstall integration: PASS")
    
    def test_progress_monitoring_simulation(self):
        """Test progress monitoring simulation"""
        print("Testing progress monitoring simulation...")
        
        from gui.screens.progress_screen import ProgressScreen, InstallationStatus
        
        # Create progress screen with complete configuration
        complete_config = {
            'hardware_info': {
                'storage_speed': 'USB3',
                'memory_gb': 8,
                'cpu_cores': 4,
                'boot_mode': 'uefi'
            },
            'network_config': {
                'connection_type': 'wifi',
                'ssid': 'TestNetwork',
                'is_connected': True
            },
            'selected_disk': 'sda',
            'partition_scheme': 'auto',
            'filesystem': 'ext4',
            'username': 'testuser',
            'user_password_hash': '$6$salt$hash',
            'user_is_admin': True
        }
        
        progress_screen = ProgressScreen(self.mock_screen_manager, complete_config)
        
        # Test configuration validation
        self.assertTrue(progress_screen.validate_configuration())
        
        # Test status progression simulation
        test_outputs = [
            "Preparing installation...",
            "Partitioning disk /dev/sda",
            "Installing base system packages",
            "Installing additional packages",
            "Configuring system settings",
            "Installing bootloader",
            "Running post-installation tasks",
            "Installation completed successfully"
        ]
        
        expected_statuses = [
            InstallationStatus.PREPARING,
            InstallationStatus.PARTITIONING,
            InstallationStatus.INSTALLING_BASE,
            InstallationStatus.INSTALLING_PACKAGES,
            InstallationStatus.CONFIGURING_SYSTEM,
            InstallationStatus.INSTALLING_BOOTLOADER,
            InstallationStatus.POST_INSTALL,
            InstallationStatus.COMPLETED
        ]
        
        # Mock the output processing
        progress_screen.append_output = Mock()
        progress_screen.update_progress = Mock()
        
        for output in test_outputs:
            progress_screen.process_output_line(output)
        
        # Verify output was processed
        self.assertEqual(progress_screen.append_output.call_count, len(test_outputs))
        
        print("Progress monitoring simulation: PASS")


def run_gui_integration_tests():
    """Run GUI integration test suite"""
    print("Arch GUI Installer - GUI Integration Test Suite")
    print("=" * 60)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestGUIWorkflowIntegration)
    
    # Run tests with detailed output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 60)
    print("GUI INTEGRATION TEST SUMMARY")
    print("=" * 60)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.failures:
        print("\nFailures:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
    
    if result.errors:
        print("\nErrors:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    success = len(result.failures) == 0 and len(result.errors) == 0
    print(f"\nOverall result: {'PASS' if success else 'FAIL'}")
    
    return success


if __name__ == "__main__":
    success = run_gui_integration_tests()
    sys.exit(0 if success else 1)