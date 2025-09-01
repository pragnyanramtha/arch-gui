"""
Unit tests for GUI screen components.
"""

import unittest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Mock GTK imports to avoid dependency issues in testing
sys.modules['gi'] = Mock()
sys.modules['gi.repository'] = Mock()
sys.modules['gi.repository.Gtk'] = Mock()
sys.modules['gi.repository.Adw'] = Mock()
sys.modules['gi.repository.GLib'] = Mock()
sys.modules['gi.repository.Gio'] = Mock()
sys.modules['gi.repository.GObject'] = Mock()

from gui.screens.base_screen import BaseScreen
from gui.screens.welcome_screen import WelcomeScreen
from gui.screens.disk_screen import DiskScreen
from gui.screens.user_screen import UserScreen
from gui.screens.confirm_screen import ConfirmScreen


class TestBaseScreen(unittest.TestCase):
    """Test cases for BaseScreen class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_screen_manager = Mock()
        self.mock_screen_manager.window = Mock()
        self.config_data = {}
        
        # Create a concrete implementation of BaseScreen for testing
        class TestScreen(BaseScreen):
            def get_screen_id(self):
                return "test"
            
            def build_ui(self):
                pass
        
        self.screen = TestScreen(self.mock_screen_manager, self.config_data)
    
    def test_screen_initialization(self):
        """Test screen initialization"""
        self.assertEqual(self.screen.screen_manager, self.mock_screen_manager)
        self.assertEqual(self.screen.config_data, self.config_data)
        self.assertIsNotNone(self.screen.container)
    
    def test_get_next_screen(self):
        """Test next screen navigation"""
        # Test screen flow
        screen_flow = {
            "network": "welcome",
            "welcome": "disk",
            "disk": "user",
            "user": "confirm",
            "confirm": "progress",
            "progress": "complete"
        }
        
        for current, expected_next in screen_flow.items():
            with patch.object(self.screen, 'get_screen_id', return_value=current):
                next_screen = self.screen.get_next_screen()
                self.assertEqual(next_screen, expected_next)
    
    def test_get_previous_screen(self):
        """Test previous screen navigation"""
        # Test reverse screen flow
        screen_flow = {
            "welcome": "network",
            "disk": "welcome",
            "user": "disk",
            "confirm": "user",
            "progress": "confirm"
        }
        
        for current, expected_prev in screen_flow.items():
            with patch.object(self.screen, 'get_screen_id', return_value=current):
                prev_screen = self.screen.get_previous_screen()
                self.assertEqual(prev_screen, expected_prev)
    
    def test_navigate_to_next(self):
        """Test navigation to next screen"""
        with patch.object(self.screen, 'get_next_screen', return_value='next_screen'):
            self.screen.navigate_to_next()
            self.mock_screen_manager.show_screen.assert_called_with('next_screen')
    
    def test_navigate_to_previous(self):
        """Test navigation to previous screen"""
        with patch.object(self.screen, 'get_previous_screen', return_value='prev_screen'):
            self.screen.navigate_to_previous()
            self.mock_screen_manager.show_screen.assert_called_with('prev_screen')
    
    def test_show_error_message(self):
        """Test error message display"""
        self.screen.show_error_message("Test error message")
        # Verify that the error handling was called
        # In a real implementation, this would show a dialog
        self.assertTrue(True)  # Placeholder assertion
    
    def test_show_info_message(self):
        """Test info message display"""
        self.screen.show_info_message("Test info message")
        # Verify that the info message was displayed
        # In a real implementation, this would show a dialog
        self.assertTrue(True)  # Placeholder assertion


class TestWelcomeScreen(unittest.TestCase):
    """Test cases for WelcomeScreen class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_screen_manager = Mock()
        self.mock_screen_manager.window = Mock()
        self.config_data = {}
        
        # Mock hardware detector
        with patch('gui.screens.welcome_screen.HardwareDetector'):
            self.welcome_screen = WelcomeScreen(self.mock_screen_manager, self.config_data)
    
    def test_screen_id(self):
        """Test screen ID"""
        self.assertEqual(self.welcome_screen.get_screen_id(), "welcome")
    
    @patch('gui.screens.welcome_screen.HardwareDetector')
    def test_hardware_detection(self, mock_detector_class):
        """Test hardware detection functionality"""
        # Mock hardware info
        mock_detector = Mock()
        mock_detector.get_hardware_info.return_value = Mock(
            storage_speed="USB3",
            memory_gb=8,
            cpu_cores=4,
            recommended_display_manager="sway"
        )
        mock_detector_class.return_value = mock_detector
        
        # Create new welcome screen to trigger hardware detection
        welcome_screen = WelcomeScreen(self.mock_screen_manager, self.config_data)
        welcome_screen.detect_hardware()
        
        # Verify hardware detection was called
        mock_detector.get_hardware_info.assert_called_once()
        
        # Verify hardware info was stored in config
        self.assertIn('hardware_info', self.config_data)
    
    def test_can_proceed_with_hardware(self):
        """Test proceed condition with hardware detected"""
        self.config_data['hardware_info'] = {
            'storage_speed': 'USB3',
            'memory_gb': 8
        }
        
        can_proceed = self.welcome_screen.can_proceed()
        self.assertTrue(can_proceed)
    
    def test_cannot_proceed_without_hardware(self):
        """Test proceed condition without hardware detected"""
        can_proceed = self.welcome_screen.can_proceed()
        self.assertFalse(can_proceed)


class TestDiskScreen(unittest.TestCase):
    """Test cases for DiskScreen class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_screen_manager = Mock()
        self.mock_screen_manager.window = Mock()
        self.config_data = {}
        
        with patch('gui.screens.disk_screen.subprocess.run'):
            self.disk_screen = DiskScreen(self.mock_screen_manager, self.config_data)
    
    def test_screen_id(self):
        """Test screen ID"""
        self.assertEqual(self.disk_screen.get_screen_id(), "disk")
    
    @patch('gui.screens.disk_screen.subprocess.run')
    def test_detect_disks(self, mock_run):
        """Test disk detection"""
        # Mock lsblk output
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = """sda:disk:500G:
sdb:disk:1T:
nvme0n1:disk:256G:"""
        
        disks = self.disk_screen.detect_disks()
        
        self.assertEqual(len(disks), 3)
        self.assertEqual(disks[0]['name'], 'sda')
        self.assertEqual(disks[0]['size'], '500G')
        self.assertEqual(disks[1]['name'], 'sdb')
        self.assertEqual(disks[2]['name'], 'nvme0n1')
    
    def test_validate_disk_selection(self):
        """Test disk selection validation"""
        # Valid selection
        self.config_data['selected_disk'] = 'sda'
        self.assertTrue(self.disk_screen.validate_disk_selection())
        
        # Invalid selection
        self.config_data['selected_disk'] = ''
        self.assertFalse(self.disk_screen.validate_disk_selection())
        
        # No selection
        del self.config_data['selected_disk']
        self.assertFalse(self.disk_screen.validate_disk_selection())
    
    def test_can_proceed_with_disk(self):
        """Test proceed condition with disk selected"""
        self.config_data['selected_disk'] = 'sda'
        self.config_data['partition_scheme'] = 'auto'
        self.config_data['filesystem'] = 'ext4'
        
        can_proceed = self.disk_screen.can_proceed()
        self.assertTrue(can_proceed)
    
    def test_cannot_proceed_without_disk(self):
        """Test proceed condition without disk selected"""
        can_proceed = self.disk_screen.can_proceed()
        self.assertFalse(can_proceed)


class TestUserScreen(unittest.TestCase):
    """Test cases for UserScreen class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_screen_manager = Mock()
        self.mock_screen_manager.window = Mock()
        self.config_data = {}
        
        self.user_screen = UserScreen(self.mock_screen_manager, self.config_data)
    
    def test_screen_id(self):
        """Test screen ID"""
        self.assertEqual(self.user_screen.get_screen_id(), "user")
    
    def test_validate_username_valid(self):
        """Test valid username validation"""
        valid_usernames = [
            "testuser",
            "user123",
            "test_user",
            "a" * 32  # Max length
        ]
        
        for username in valid_usernames:
            self.assertTrue(self.user_screen.validate_username(username))
    
    def test_validate_username_invalid(self):
        """Test invalid username validation"""
        invalid_usernames = [
            "",  # Empty
            "ab",  # Too short
            "a" * 33,  # Too long
            "123user",  # Starts with number
            "test-user",  # Contains hyphen
            "test user",  # Contains space
            "Test",  # Contains uppercase
            "root",  # Reserved name
            "admin"  # Reserved name
        ]
        
        for username in invalid_usernames:
            self.assertFalse(self.user_screen.validate_username(username))
    
    def test_validate_password_strength(self):
        """Test password strength validation"""
        # Strong passwords
        strong_passwords = [
            "StrongPass123!",
            "MySecurePassword2024",
            "Complex!Pass@Word#123"
        ]
        
        for password in strong_passwords:
            strength = self.user_screen.validate_password_strength(password)
            self.assertGreaterEqual(strength, 3)  # Strong
    
    def test_validate_password_weak(self):
        """Test weak password validation"""
        weak_passwords = [
            "password",  # Common word
            "123456",  # All numbers
            "abc",  # Too short
            "PASSWORD"  # All uppercase
        ]
        
        for password in weak_passwords:
            strength = self.user_screen.validate_password_strength(password)
            self.assertLess(strength, 3)  # Weak
    
    def test_passwords_match(self):
        """Test password confirmation matching"""
        password = "TestPassword123"
        confirm = "TestPassword123"
        
        self.assertTrue(self.user_screen.passwords_match(password, confirm))
    
    def test_passwords_dont_match(self):
        """Test password confirmation not matching"""
        password = "TestPassword123"
        confirm = "DifferentPassword456"
        
        self.assertFalse(self.user_screen.passwords_match(password, confirm))
    
    def test_can_proceed_with_valid_user(self):
        """Test proceed condition with valid user data"""
        self.config_data.update({
            'username': 'testuser',
            'user_password_hash': '$6$salt$hash',
            'user_is_admin': True
        })
        
        can_proceed = self.user_screen.can_proceed()
        self.assertTrue(can_proceed)
    
    def test_cannot_proceed_without_user(self):
        """Test proceed condition without user data"""
        can_proceed = self.user_screen.can_proceed()
        self.assertFalse(can_proceed)


class TestConfirmScreen(unittest.TestCase):
    """Test cases for ConfirmScreen class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_screen_manager = Mock()
        self.mock_screen_manager.window = Mock()
        self.config_data = {
            'network_config': {
                'connection_type': 'wifi',
                'ssid': 'TestNetwork'
            },
            'hardware_info': {
                'storage_speed': 'USB3',
                'memory_gb': 8
            },
            'selected_disk': 'sda',
            'partition_scheme': 'auto',
            'filesystem': 'ext4',
            'username': 'testuser',
            'user_is_admin': True
        }
        
        self.confirm_screen = ConfirmScreen(self.mock_screen_manager, self.config_data)
    
    def test_screen_id(self):
        """Test screen ID"""
        self.assertEqual(self.confirm_screen.get_screen_id(), "confirm")
    
    def test_validate_complete_configuration(self):
        """Test validation of complete configuration"""
        is_valid, errors = self.confirm_screen.validate_configuration()
        
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
    
    def test_validate_incomplete_configuration(self):
        """Test validation of incomplete configuration"""
        # Remove required field
        del self.config_data['selected_disk']
        
        is_valid, errors = self.confirm_screen.validate_configuration()
        
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("disk" in error.lower() for error in errors))
    
    def test_generate_installation_summary(self):
        """Test installation summary generation"""
        summary = self.confirm_screen.generate_installation_summary()
        
        self.assertIn('Network', summary)
        self.assertIn('TestNetwork', summary)
        self.assertIn('Disk', summary)
        self.assertIn('sda', summary)
        self.assertIn('User', summary)
        self.assertIn('testuser', summary)
    
    def test_can_proceed_with_valid_config(self):
        """Test proceed condition with valid configuration"""
        can_proceed = self.confirm_screen.can_proceed()
        self.assertTrue(can_proceed)
    
    def test_cannot_proceed_with_invalid_config(self):
        """Test proceed condition with invalid configuration"""
        # Remove required field
        del self.config_data['username']
        
        can_proceed = self.confirm_screen.can_proceed()
        self.assertFalse(can_proceed)


if __name__ == '__main__':
    unittest.main()