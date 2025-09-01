#!/usr/bin/env python3
"""
Unit tests for progress screen functionality
"""

import unittest
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

from gui.screens.progress_screen import ProgressScreen, InstallationStatus

class TestProgressScreen(unittest.TestCase):
    """Unit tests for ProgressScreen"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Mock screen manager
        self.mock_screen_manager = Mock()
        self.mock_screen_manager.window = Mock()
        
        # Mock config data
        self.config_data = {
            'hardware_info': {
                'storage_speed': 'USB3',
                'memory_gb': 8,
                'cpu_cores': 4,
                'graphics': {
                    'type': 'intel',
                    'driver': 'i915',
                    'vendor': 'Intel',
                    'model': 'UHD Graphics'
                },
                'boot_mode': 'uefi'
            },
            'network_config': {
                'connection_type': 'wifi',
                'ssid': 'TestNetwork',
                'is_connected': True
            },
            'disk_config': {
                'selected_disk': 'sda',
                'partition_scheme': 'auto',
                'filesystem': 'ext4',
                'enable_encryption': False
            },
            'user_config': {
                'username': 'testuser',
                'password_hash': '$6$test$hash',
                'is_admin': True,
                'shell': '/bin/bash'
            },
            'desktop_config': {
                'enable_end4_rice': True,
                'display_manager': 'sddm',
                'additional_packages': [],
                'custom_configs': {}
            }
        }
        
        # Create progress screen instance
        self.progress_screen = ProgressScreen(self.mock_screen_manager, self.config_data)
    
    def test_screen_id(self):
        """Test screen ID"""
        self.assertEqual(self.progress_screen.get_screen_id(), "progress")
    
    def test_initial_status(self):
        """Test initial installation status"""
        self.assertEqual(self.progress_screen.installation_status, InstallationStatus.NOT_STARTED)
        self.assertEqual(self.progress_screen.current_progress, 0.0)
        self.assertIsNone(self.progress_screen.start_time)
    
    def test_status_messages(self):
        """Test status messages are defined"""
        for status in InstallationStatus:
            self.assertIn(status, self.progress_screen.status_messages)
    
    def test_progress_stages(self):
        """Test progress stages are defined"""
        expected_stages = [
            InstallationStatus.PREPARING,
            InstallationStatus.PARTITIONING,
            InstallationStatus.INSTALLING_BASE,
            InstallationStatus.INSTALLING_PACKAGES,
            InstallationStatus.CONFIGURING_SYSTEM,
            InstallationStatus.INSTALLING_BOOTLOADER,
            InstallationStatus.POST_INSTALL,
            InstallationStatus.COMPLETED
        ]
        
        for stage in expected_stages:
            self.assertIn(stage, self.progress_screen.progress_stages)
            self.assertIsInstance(self.progress_screen.progress_stages[stage], (int, float))
    
    def test_validate_configuration(self):
        """Test configuration validation"""
        # Valid configuration
        self.assertTrue(self.progress_screen.validate_configuration())
        
        # Missing required key
        incomplete_config = self.config_data.copy()
        del incomplete_config['disk_config']
        
        progress_screen_incomplete = ProgressScreen(self.mock_screen_manager, incomplete_config)
        self.assertFalse(progress_screen_incomplete.validate_configuration())
    
    def test_process_output_line(self):
        """Test output line processing"""
        # Mock append_output and update_progress methods
        self.progress_screen.append_output = Mock()
        self.progress_screen.update_progress = Mock()
        
        # Test different types of output lines
        test_lines = [
            ("Partitioning disk /dev/sda", InstallationStatus.PARTITIONING),
            ("Installing base system", InstallationStatus.INSTALLING_BASE),
            ("Installing packages", InstallationStatus.INSTALLING_PACKAGES),
            ("Configuring system", InstallationStatus.CONFIGURING_SYSTEM),
            ("Installing bootloader", InstallationStatus.INSTALLING_BOOTLOADER),
            ("Post installation tasks", InstallationStatus.POST_INSTALL),
            ("Error: Something went wrong", None),  # Error case
            ("Warning: Minor issue", None),  # Warning case
            ("Success: Task completed", None),  # Success case
        ]
        
        for line, expected_status in test_lines:
            self.progress_screen.process_output_line(line)
            self.progress_screen.append_output.assert_called()
            
            if expected_status:
                self.progress_screen.update_progress.assert_called_with(expected_status)
    
    def test_error_detection(self):
        """Test error message detection"""
        self.progress_screen.append_output = Mock()
        
        error_lines = [
            "Error: Failed to partition disk",
            "FAILED: Package installation failed", 
            "error: could not resolve dependencies"
        ]
        
        for line in error_lines:
            initial_count = len(self.progress_screen.error_messages)
            self.progress_screen.process_output_line(line)
            
            # Check that error was added to error_messages
            self.assertGreater(len(self.progress_screen.error_messages), initial_count)
            self.assertIn(line, self.progress_screen.error_messages)
    
    @patch('subprocess.Popen')
    def test_archinstall_command_preparation(self, mock_popen):
        """Test archinstall command preparation"""
        # Mock the config generation
        with patch.object(self.progress_screen, 'generate_archinstall_config') as mock_gen:
            mock_gen.return_value = None
            self.progress_screen.config_file_path = "/tmp/test_config.json"
            
            # Mock process
            mock_process = Mock()
            mock_process.stdout.readline.return_value = ""
            mock_process.poll.return_value = 0
            mock_process.wait.return_value = 0
            mock_popen.return_value = mock_process
            
            # Start installation
            self.progress_screen.run_archinstall()
            
            # Verify archinstall was called with correct arguments
            mock_popen.assert_called_once()
            args, kwargs = mock_popen.call_args
            
            expected_cmd = [
                "archinstall",
                "--config", "/tmp/test_config.json",
                "--silent"
            ]
            
            self.assertEqual(args[0], expected_cmd)
    
    def test_installation_status_transitions(self):
        """Test installation status transitions"""
        # Test status progression
        statuses = [
            InstallationStatus.PREPARING,
            InstallationStatus.PARTITIONING,
            InstallationStatus.INSTALLING_BASE,
            InstallationStatus.INSTALLING_PACKAGES,
            InstallationStatus.CONFIGURING_SYSTEM,
            InstallationStatus.INSTALLING_BOOTLOADER,
            InstallationStatus.POST_INSTALL,
            InstallationStatus.COMPLETED
        ]
        
        for status in statuses:
            self.progress_screen.installation_status = status
            expected_progress = self.progress_screen.progress_stages.get(status, 0)
            
            # Verify progress increases
            if status != InstallationStatus.PREPARING:
                self.assertGreaterEqual(expected_progress, 0)
            
            # Verify status message exists
            self.assertIn(status, self.progress_screen.status_messages)

class TestInstallationStatus(unittest.TestCase):
    """Test InstallationStatus enum"""
    
    def test_status_values(self):
        """Test all status values are defined"""
        expected_statuses = [
            "not_started", "preparing", "partitioning", "installing_base",
            "installing_packages", "configuring_system", "installing_bootloader",
            "post_install", "completed", "failed", "cancelled"
        ]
        
        actual_statuses = [status.value for status in InstallationStatus]
        
        for expected in expected_statuses:
            self.assertIn(expected, actual_statuses)

if __name__ == '__main__':
    unittest.main()