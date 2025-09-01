#!/usr/bin/env python3
"""
Unit tests for the main application entry point.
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


class TestMainApplication(unittest.TestCase):
    """Test cases for main application entry point"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Reset sys.argv to avoid interference from test runner
        self.original_argv = sys.argv.copy()
        sys.argv = ['arch-gui-installer']
    
    def tearDown(self):
        """Clean up test fixtures"""
        sys.argv = self.original_argv
    
    @patch('main.InstallerApp')
    def test_main_function_normal_execution(self, mock_installer_app):
        """Test main function normal execution"""
        mock_app = Mock()
        mock_installer_app.return_value = mock_app
        mock_app.run.return_value = 0
        
        from main import main
        result = main()
        
        self.assertEqual(result, 0)
        mock_installer_app.assert_called_once()
        mock_app.run.assert_called_once()
    
    @patch('main.InstallerApp')
    def test_main_function_with_exception(self, mock_installer_app):
        """Test main function with exception handling"""
        mock_app = Mock()
        mock_installer_app.return_value = mock_app
        mock_app.run.side_effect = Exception("Test exception")
        
        from main import main
        result = main()
        
        self.assertEqual(result, 1)
        mock_installer_app.assert_called_once()
        mock_app.run.assert_called_once()
    
    @patch('main.InstallerApp')
    def test_main_function_keyboard_interrupt(self, mock_installer_app):
        """Test main function with keyboard interrupt"""
        mock_app = Mock()
        mock_installer_app.return_value = mock_app
        mock_app.run.side_effect = KeyboardInterrupt()
        
        from main import main
        result = main()
        
        self.assertEqual(result, 130)  # Standard exit code for SIGINT
        mock_installer_app.assert_called_once()
        mock_app.run.assert_called_once()
    
    @patch('main.setup_logging')
    @patch('main.InstallerApp')
    def test_main_function_with_logging_setup(self, mock_installer_app, mock_setup_logging):
        """Test main function sets up logging"""
        mock_app = Mock()
        mock_installer_app.return_value = mock_app
        mock_app.run.return_value = 0
        
        from main import main
        result = main()
        
        mock_setup_logging.assert_called_once()
        self.assertEqual(result, 0)
    
    @patch('main.check_dependencies')
    @patch('main.InstallerApp')
    def test_main_function_dependency_check(self, mock_installer_app, mock_check_deps):
        """Test main function checks dependencies"""
        mock_check_deps.return_value = True
        mock_app = Mock()
        mock_installer_app.return_value = mock_app
        mock_app.run.return_value = 0
        
        from main import main
        result = main()
        
        mock_check_deps.assert_called_once()
        self.assertEqual(result, 0)
    
    @patch('main.check_dependencies')
    @patch('main.InstallerApp')
    def test_main_function_missing_dependencies(self, mock_installer_app, mock_check_deps):
        """Test main function with missing dependencies"""
        mock_check_deps.return_value = False
        
        from main import main
        result = main()
        
        mock_check_deps.assert_called_once()
        mock_installer_app.assert_not_called()
        self.assertEqual(result, 1)
    
    def test_setup_logging_function(self):
        """Test logging setup function"""
        with patch('main.logging') as mock_logging:
            from main import setup_logging
            
            setup_logging()
            
            mock_logging.basicConfig.assert_called_once()
            # Verify logging level and format are set
            call_args = mock_logging.basicConfig.call_args
            self.assertIn('level', call_args.kwargs)
            self.assertIn('format', call_args.kwargs)
    
    def test_check_dependencies_function(self):
        """Test dependency checking function"""
        with patch('main.shutil.which') as mock_which:
            from main import check_dependencies
            
            # Test with all dependencies available
            mock_which.return_value = '/usr/bin/command'
            result = check_dependencies()
            self.assertTrue(result)
            
            # Test with missing dependency
            mock_which.return_value = None
            result = check_dependencies()
            self.assertFalse(result)
    
    @patch('main.os.geteuid')
    def test_check_root_privileges(self, mock_geteuid):
        """Test root privilege checking"""
        from main import check_root_privileges
        
        # Test running as root
        mock_geteuid.return_value = 0
        result = check_root_privileges()
        self.assertTrue(result)
        
        # Test running as regular user
        mock_geteuid.return_value = 1000
        result = check_root_privileges()
        self.assertFalse(result)
    
    def test_parse_command_line_arguments(self):
        """Test command line argument parsing"""
        from main import parse_arguments
        
        # Test default arguments
        sys.argv = ['arch-gui-installer']
        args = parse_arguments()
        self.assertFalse(args.debug)
        self.assertFalse(args.verbose)
        
        # Test debug flag
        sys.argv = ['arch-gui-installer', '--debug']
        args = parse_arguments()
        self.assertTrue(args.debug)
        
        # Test verbose flag
        sys.argv = ['arch-gui-installer', '--verbose']
        args = parse_arguments()
        self.assertTrue(args.verbose)
        
        # Test version flag
        sys.argv = ['arch-gui-installer', '--version']
        with self.assertRaises(SystemExit):
            parse_arguments()
    
    @patch('main.Path')
    def test_check_iso_environment(self, mock_path):
        """Test ISO environment detection"""
        from main import check_iso_environment
        
        # Test running in ISO environment
        mock_path.return_value.exists.return_value = True
        result = check_iso_environment()
        self.assertTrue(result)
        
        # Test not running in ISO environment
        mock_path.return_value.exists.return_value = False
        result = check_iso_environment()
        self.assertFalse(result)
    
    def test_get_application_info(self):
        """Test application information retrieval"""
        from main import get_application_info
        
        info = get_application_info()
        
        self.assertIn('name', info)
        self.assertIn('version', info)
        self.assertIn('description', info)
        self.assertIn('author', info)
        
        self.assertEqual(info['name'], 'Arch GUI Installer')
        self.assertIsInstance(info['version'], str)
    
    @patch('main.signal.signal')
    def test_setup_signal_handlers(self, mock_signal):
        """Test signal handler setup"""
        from main import setup_signal_handlers
        
        setup_signal_handlers()
        
        # Verify signal handlers were registered
        self.assertTrue(mock_signal.called)
        # Should register handlers for SIGINT and SIGTERM
        self.assertEqual(mock_signal.call_count, 2)
    
    def test_signal_handler_function(self):
        """Test signal handler function"""
        from main import signal_handler
        
        # Test signal handler doesn't raise exception
        try:
            signal_handler(2, None)  # SIGINT
            signal_handler(15, None)  # SIGTERM
        except Exception as e:
            self.fail(f"Signal handler raised exception: {e}")
    
    @patch('main.os.path.exists')
    def test_validate_environment(self, mock_exists):
        """Test environment validation"""
        from main import validate_environment
        
        # Test valid environment
        mock_exists.return_value = True
        result = validate_environment()
        self.assertTrue(result)
        
        # Test invalid environment
        mock_exists.return_value = False
        result = validate_environment()
        self.assertFalse(result)


class TestMainApplicationIntegration(unittest.TestCase):
    """Integration tests for main application"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.original_argv = sys.argv.copy()
    
    def tearDown(self):
        """Clean up test fixtures"""
        sys.argv = self.original_argv
    
    @patch('main.InstallerApp')
    @patch('main.check_dependencies')
    @patch('main.check_root_privileges')
    @patch('main.check_iso_environment')
    def test_full_startup_sequence(self, mock_iso_check, mock_root_check, 
                                  mock_deps_check, mock_installer_app):
        """Test complete application startup sequence"""
        # Mock all checks to pass
        mock_deps_check.return_value = True
        mock_root_check.return_value = True
        mock_iso_check.return_value = True
        
        mock_app = Mock()
        mock_installer_app.return_value = mock_app
        mock_app.run.return_value = 0
        
        from main import main
        result = main()
        
        # Verify all checks were performed
        mock_deps_check.assert_called_once()
        mock_root_check.assert_called_once()
        mock_iso_check.assert_called_once()
        
        # Verify app was created and run
        mock_installer_app.assert_called_once()
        mock_app.run.assert_called_once()
        
        self.assertEqual(result, 0)
    
    @patch('main.check_dependencies')
    def test_startup_with_missing_dependencies(self, mock_deps_check):
        """Test startup sequence with missing dependencies"""
        mock_deps_check.return_value = False
        
        from main import main
        result = main()
        
        mock_deps_check.assert_called_once()
        self.assertEqual(result, 1)
    
    @patch('main.check_dependencies')
    @patch('main.check_root_privileges')
    def test_startup_without_root_privileges(self, mock_root_check, mock_deps_check):
        """Test startup sequence without root privileges"""
        mock_deps_check.return_value = True
        mock_root_check.return_value = False
        
        from main import main
        result = main()
        
        mock_deps_check.assert_called_once()
        mock_root_check.assert_called_once()
        self.assertEqual(result, 1)
    
    @patch('main.check_dependencies')
    @patch('main.check_root_privileges')
    @patch('main.check_iso_environment')
    def test_startup_outside_iso_environment(self, mock_iso_check, mock_root_check, mock_deps_check):
        """Test startup sequence outside ISO environment"""
        mock_deps_check.return_value = True
        mock_root_check.return_value = True
        mock_iso_check.return_value = False
        
        from main import main
        result = main()
        
        mock_deps_check.assert_called_once()
        mock_root_check.assert_called_once()
        mock_iso_check.assert_called_once()
        # Should still proceed but with warning
        self.assertEqual(result, 0)


class TestMainApplicationCommandLine(unittest.TestCase):
    """Test command line interface"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.original_argv = sys.argv.copy()
    
    def tearDown(self):
        """Clean up test fixtures"""
        sys.argv = self.original_argv
    
    def test_help_argument(self):
        """Test --help argument"""
        sys.argv = ['arch-gui-installer', '--help']
        
        from main import parse_arguments
        
        with self.assertRaises(SystemExit) as cm:
            parse_arguments()
        
        self.assertEqual(cm.exception.code, 0)
    
    def test_version_argument(self):
        """Test --version argument"""
        sys.argv = ['arch-gui-installer', '--version']
        
        from main import parse_arguments
        
        with self.assertRaises(SystemExit) as cm:
            parse_arguments()
        
        self.assertEqual(cm.exception.code, 0)
    
    def test_debug_argument(self):
        """Test --debug argument"""
        sys.argv = ['arch-gui-installer', '--debug']
        
        from main import parse_arguments
        args = parse_arguments()
        
        self.assertTrue(args.debug)
    
    def test_verbose_argument(self):
        """Test --verbose argument"""
        sys.argv = ['arch-gui-installer', '--verbose']
        
        from main import parse_arguments
        args = parse_arguments()
        
        self.assertTrue(args.verbose)
    
    def test_config_file_argument(self):
        """Test --config argument"""
        sys.argv = ['arch-gui-installer', '--config', '/path/to/config.json']
        
        from main import parse_arguments
        args = parse_arguments()
        
        self.assertEqual(args.config, '/path/to/config.json')
    
    def test_log_level_argument(self):
        """Test --log-level argument"""
        sys.argv = ['arch-gui-installer', '--log-level', 'DEBUG']
        
        from main import parse_arguments
        args = parse_arguments()
        
        self.assertEqual(args.log_level, 'DEBUG')


if __name__ == '__main__':
    unittest.main()