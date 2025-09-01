#!/usr/bin/env python3
"""
Unit tests for the main installer application.
"""

import unittest
import sys
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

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

from gui.installer_app import InstallerApp, ScreenManager


class TestScreenManager(unittest.TestCase):
    """Test cases for ScreenManager class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_window = Mock()
        self.screen_manager = ScreenManager(self.mock_window)
    
    def test_screen_manager_initialization(self):
        """Test screen manager initialization"""
        self.assertEqual(self.screen_manager.window, self.mock_window)
        self.assertIsInstance(self.screen_manager.screens, dict)
        self.assertIsInstance(self.screen_manager.config_data, dict)
        self.assertIsNone(self.screen_manager.current_screen)
    
    @patch('gui.screens.network_screen.NetworkScreen')
    @patch('gui.screens.welcome_screen.WelcomeScreen')
    @patch('gui.screens.disk_screen.DiskScreen')
    @patch('gui.screens.user_screen.UserScreen')
    @patch('gui.screens.confirm_screen.ConfirmScreen')
    @patch('gui.screens.progress_screen.ProgressScreen')
    def test_initialize_screens(self, mock_progress, mock_confirm, mock_user, 
                               mock_disk, mock_welcome, mock_network):
        """Test screen initialization"""
        # Mock screen instances
        mock_screens = {
            'network': mock_network.return_value,
            'welcome': mock_welcome.return_value,
            'disk': mock_disk.return_value,
            'user': mock_user.return_value,
            'confirm': mock_confirm.return_value,
            'progress': mock_progress.return_value
        }
        
        # Each screen should have a container attribute
        for screen in mock_screens.values():
            screen.container = Mock()
        
        self.screen_manager.initialize_screens()
        
        # Verify all screens were created
        expected_screens = ['network', 'welcome', 'disk', 'user', 'confirm', 'progress']
        for screen_id in expected_screens:
            self.assertIn(screen_id, self.screen_manager.screens)
    
    def test_show_screen_valid(self):
        """Test showing a valid screen"""
        # Mock screen
        mock_screen = Mock()
        mock_screen.container = Mock()
        self.screen_manager.screens['test'] = mock_screen
        
        self.screen_manager.show_screen('test')
        
        self.assertEqual(self.screen_manager.current_screen, 'test')
        self.mock_window.set_content.assert_called_with(mock_screen.container)
    
    def test_show_screen_invalid(self):
        """Test showing an invalid screen"""
        with self.assertRaises(ValueError):
            self.screen_manager.show_screen('nonexistent')
    
    def test_get_current_screen(self):
        """Test getting current screen"""
        self.screen_manager.current_screen = 'test'
        self.assertEqual(self.screen_manager.get_current_screen(), 'test')
    
    def test_get_config_data(self):
        """Test getting configuration data"""
        test_data = {'key': 'value'}
        self.screen_manager.config_data = test_data
        self.assertEqual(self.screen_manager.get_config_data(), test_data)
    
    def test_update_config_data(self):
        """Test updating configuration data"""
        initial_data = {'existing': 'value'}
        self.screen_manager.config_data = initial_data
        
        update_data = {'new': 'data', 'existing': 'updated'}
        self.screen_manager.update_config_data(update_data)
        
        expected = {'existing': 'updated', 'new': 'data'}
        self.assertEqual(self.screen_manager.config_data, expected)
    
    def test_can_navigate_to_next(self):
        """Test navigation validation"""
        # Mock screen with can_proceed method
        mock_screen = Mock()
        mock_screen.can_proceed.return_value = True
        self.screen_manager.screens['test'] = mock_screen
        self.screen_manager.current_screen = 'test'
        
        can_navigate = self.screen_manager.can_navigate_to_next()
        self.assertTrue(can_navigate)
        
        # Test with screen that can't proceed
        mock_screen.can_proceed.return_value = False
        can_navigate = self.screen_manager.can_navigate_to_next()
        self.assertFalse(can_navigate)
    
    def test_get_screen_flow(self):
        """Test screen flow definition"""
        flow = self.screen_manager.get_screen_flow()
        
        expected_flow = {
            'network': 'welcome',
            'welcome': 'disk',
            'disk': 'user',
            'user': 'confirm',
            'confirm': 'progress',
            'progress': None
        }
        
        self.assertEqual(flow, expected_flow)


class TestInstallerApp(unittest.TestCase):
    """Test cases for InstallerApp class"""
    
    def setUp(self):
        """Set up test fixtures"""
        with patch('gui.installer_app.Adw.Application'):
            self.app = InstallerApp()
    
    def test_app_initialization(self):
        """Test application initialization"""
        self.assertIsNotNone(self.app.application_id)
        self.assertIsNone(self.app.window)
        self.assertIsNone(self.app.screen_manager)
    
    @patch('gui.installer_app.Adw.ApplicationWindow')
    def test_create_window(self, mock_window_class):
        """Test window creation"""
        mock_window = Mock()
        mock_window_class.return_value = mock_window
        
        self.app._create_window()
        
        self.assertIsNotNone(self.app.window)
        mock_window.set_title.assert_called()
        mock_window.set_default_size.assert_called()
        mock_window.set_resizable.assert_called_with(False)
    
    def test_setup_screen_manager(self):
        """Test screen manager setup"""
        self.app.window = Mock()
        
        self.app._setup_screen_manager()
        
        self.assertIsNotNone(self.app.screen_manager)
        self.assertEqual(self.app.screen_manager.window, self.app.window)
    
    @patch.object(InstallerApp, '_create_window')
    @patch.object(InstallerApp, '_setup_screen_manager')
    @patch.object(InstallerApp, '_setup_error_handling')
    def test_do_activate(self, mock_error_setup, mock_screen_setup, mock_create_window):
        """Test application activation"""
        self.app.window = Mock()
        self.app.screen_manager = Mock()
        
        self.app.do_activate()
        
        mock_create_window.assert_called_once()
        mock_screen_setup.assert_called_once()
        mock_error_setup.assert_called_once()
        self.app.window.present.assert_called_once()
        self.app.screen_manager.show_screen.assert_called_with('network')
    
    def test_setup_error_handling(self):
        """Test error handling setup"""
        self.app.window = Mock()
        
        self.app._setup_error_handling()
        
        # Verify error handler was created
        self.assertIsNotNone(self.app.error_handler)
    
    def test_handle_application_error(self):
        """Test application error handling"""
        self.app.error_handler = Mock()
        
        test_error = Exception("Test error")
        self.app._handle_application_error(test_error, {'context': 'test'})
        
        # Verify error was handled
        self.app.error_handler.handle_error.assert_called()
    
    def test_quit_application(self):
        """Test application quit"""
        self.app.window = Mock()
        
        self.app.quit_application()
        
        self.app.window.close.assert_called_once()
    
    def test_get_application_info(self):
        """Test getting application information"""
        info = self.app.get_application_info()
        
        self.assertIn('name', info)
        self.assertIn('version', info)
        self.assertIn('description', info)
        self.assertEqual(info['name'], 'Arch GUI Installer')
    
    def test_is_running(self):
        """Test application running status"""
        # Initially not running
        self.assertFalse(self.app.is_running())
        
        # Mock as running
        self.app.window = Mock()
        self.assertTrue(self.app.is_running())


class TestInstallerAppIntegration(unittest.TestCase):
    """Integration tests for InstallerApp"""
    
    @patch('gui.installer_app.Adw.Application')
    @patch('gui.installer_app.Adw.ApplicationWindow')
    def test_full_app_startup(self, mock_window_class, mock_app_class):
        """Test complete application startup sequence"""
        mock_window = Mock()
        mock_window_class.return_value = mock_window
        
        mock_gtk_app = Mock()
        mock_app_class.return_value = mock_gtk_app
        
        app = InstallerApp()
        
        # Simulate activation
        app.do_activate()
        
        # Verify complete setup
        self.assertIsNotNone(app.window)
        self.assertIsNotNone(app.screen_manager)
        self.assertIsNotNone(app.error_handler)
    
    def test_screen_navigation_flow(self):
        """Test screen navigation flow"""
        with patch('gui.installer_app.Adw.Application'):
            app = InstallerApp()
            app.window = Mock()
            app._setup_screen_manager()
            
            # Mock all screens
            for screen_id in ['network', 'welcome', 'disk', 'user', 'confirm', 'progress']:
                mock_screen = Mock()
                mock_screen.container = Mock()
                mock_screen.can_proceed.return_value = True
                app.screen_manager.screens[screen_id] = mock_screen
            
            # Test navigation through all screens
            expected_flow = ['network', 'welcome', 'disk', 'user', 'confirm', 'progress']
            
            for screen_id in expected_flow:
                app.screen_manager.show_screen(screen_id)
                self.assertEqual(app.screen_manager.current_screen, screen_id)
    
    def test_configuration_data_flow(self):
        """Test configuration data flow between screens"""
        with patch('gui.installer_app.Adw.Application'):
            app = InstallerApp()
            app.window = Mock()
            app._setup_screen_manager()
            
            # Test data updates
            test_data = {
                'network_config': {'type': 'wifi'},
                'hardware_info': {'memory': 8},
                'selected_disk': 'sda'
            }
            
            app.screen_manager.update_config_data(test_data)
            
            retrieved_data = app.screen_manager.get_config_data()
            self.assertEqual(retrieved_data, test_data)


if __name__ == '__main__':
    unittest.main()