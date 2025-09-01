#!/usr/bin/env python3
"""
Integration test for progress screen with screen manager
"""

import unittest
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

from gui.screens.base_screen import ScreenManager
from gui.screens.progress_screen import ProgressScreen

class TestProgressIntegration(unittest.TestCase):
    """Integration tests for progress screen with screen manager"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Mock window
        self.mock_window = Mock()
        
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
    
    @patch('gi.repository.Gtk.Stack')
    def test_screen_manager_includes_progress_screen(self, mock_stack):
        """Test that screen manager includes progress screen"""
        # Create screen manager
        screen_manager = ScreenManager(self.mock_window, self.config_data)
        
        # Check that progress screen is registered
        self.assertIn("progress", screen_manager.screens)
        self.assertIsInstance(screen_manager.screens["progress"], ProgressScreen)
    
    @patch('gi.repository.Gtk.Stack')
    def test_screen_flow_includes_progress(self, mock_stack):
        """Test that screen flow includes progress screen"""
        # Create screen manager
        screen_manager = ScreenManager(self.mock_window, self.config_data)
        
        # Mock current screen as user
        screen_manager.current_screen = "user"
        
        # Test that go_next from user goes to progress
        with patch.object(screen_manager, 'show_screen') as mock_show:
            screen_manager.go_next()
            mock_show.assert_called_with("progress")
    
    @patch('gi.repository.Gtk.Stack')
    def test_progress_screen_config_access(self, mock_stack):
        """Test that progress screen can access configuration data"""
        # Create screen manager
        screen_manager = ScreenManager(self.mock_window, self.config_data)
        
        # Get progress screen
        progress_screen = screen_manager.screens["progress"]
        
        # Test configuration validation
        self.assertTrue(progress_screen.validate_configuration())
        
        # Test that screen has access to all required config
        self.assertEqual(progress_screen.config_data, self.config_data)
    
    @patch('gi.repository.Gtk.Stack')
    def test_progress_screen_screen_manager_integration(self, mock_stack):
        """Test progress screen integration with screen manager"""
        # Create screen manager
        screen_manager = ScreenManager(self.mock_window, self.config_data)
        
        # Get progress screen
        progress_screen = screen_manager.screens["progress"]
        
        # Test that progress screen has reference to screen manager
        self.assertEqual(progress_screen.screen_manager, screen_manager)
        
        # Test that progress screen can update config through screen manager
        progress_screen.screen_manager.update_config("test_key", "test_value")
        self.assertEqual(screen_manager.config_data["test_key"], "test_value")

if __name__ == '__main__':
    unittest.main()