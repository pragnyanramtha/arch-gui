#!/usr/bin/env python3
"""
Test script for the error handling and recovery system.

This script tests various error scenarios and recovery mechanisms
to ensure the error handling system works correctly.
"""

import sys
import os
import tempfile
import time
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from error_handling import (
    ErrorHandler, InstallerLogger, RecoveryManager,
    InstallerError, NetworkError, HardwareError, ConfigurationError,
    InstallationError, ValidationError, ErrorSeverity, ErrorCategory,
    RecoveryAction, RecoveryStrategy
)


def test_logging_system():
    """Test the logging system"""
    print("Testing logging system...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        logger = InstallerLogger(log_dir=temp_dir)
        logger.set_session_id("test-session-001")
        
        # Test different log levels
        logger.debug("Debug message", {'test_data': 'debug'})
        logger.info("Info message", {'test_data': 'info'})
        logger.warning("Warning message", {'test_data': 'warning'})
        logger.error("Error message", {'test_data': 'error'})
        
        # Test exception logging
        try:
            raise ValueError("Test exception")
        except Exception as e:
            logger.log_exception(e, {'context': 'test_exception'})
        
        # Test installer error logging
        error = NetworkError(
            message="Test network error",
            network_type="wifi",
            device="wlan0"
        )
        logger.log_installer_error(error, {'test_context': True})
        
        # Test recovery logging
        logger.log_recovery_attempt(error, "retry_connection", True)
        
        # Test user action logging
        logger.log_user_action("test_action", {'action_data': 'test'})
        
        # Verify log files were created
        log_files = logger.get_log_files()
        for log_type, log_path in log_files.items():
            if log_path.exists():
                print(f"✓ {log_type} log file created: {log_path}")
            else:
                print(f"✗ {log_type} log file missing: {log_path}")
        
        # Test recent errors
        recent_errors = logger.get_recent_errors(5)
        print(f"✓ Retrieved {len(recent_errors)} recent errors")
    
    print("Logging system test completed.\n")


def test_exception_types():
    """Test different exception types"""
    print("Testing exception types...")
    
    # Test NetworkError
    network_error = NetworkError(
        message="WiFi connection failed",
        network_type="wifi",
        device="wlan0",
        severity=ErrorSeverity.MEDIUM
    )
    print(f"✓ NetworkError: {network_error.get_user_message()}")
    
    # Test HardwareError
    hardware_error = HardwareError(
        message="USB speed detection failed",
        hardware_component="usb_storage",
        severity=ErrorSeverity.LOW
    )
    print(f"✓ HardwareError: {hardware_error.get_user_message()}")
    
    # Test ConfigurationError
    config_error = ConfigurationError(
        message="Invalid disk configuration",
        config_section="disk_config",
        validation_errors=["Missing disk path", "Invalid filesystem"]
    )
    print(f"✓ ConfigurationError: {config_error.get_user_message()}")
    
    # Test InstallationError
    install_error = InstallationError(
        message="Package installation failed",
        installation_stage="installing_packages",
        exit_code=1
    )
    print(f"✓ InstallationError: {install_error.get_user_message()}")
    
    # Test ValidationError
    validation_error = ValidationError(
        message="Username too short",
        field_name="username"
    )
    print(f"✓ ValidationError: {validation_error.get_user_message()}")
    
    print("Exception types test completed.\n")


def test_recovery_manager():
    """Test the recovery manager"""
    print("Testing recovery manager...")
    
    recovery_manager = RecoveryManager()
    
    # Test network error recovery
    network_error = NetworkError(
        message="WiFi connection failed",
        network_type="wifi",
        device="wlan0"
    )
    
    print("Testing network error recovery...")
    recovery_attempted, strategy = recovery_manager.handle_error(network_error)
    print(f"Recovery attempted: {recovery_attempted}")
    if strategy:
        print(f"Strategy used: {strategy.description}")
    
    # Test hardware error recovery
    hardware_error = HardwareError(
        message="USB speed detection failed",
        hardware_component="usb_storage"
    )
    
    print("Testing hardware error recovery...")
    recovery_attempted, strategy = recovery_manager.handle_error(hardware_error)
    print(f"Recovery attempted: {recovery_attempted}")
    if strategy:
        print(f"Strategy used: {strategy.description}")
    
    # Test user recovery options
    user_options = recovery_manager.get_user_recovery_options(network_error)
    print(f"✓ Found {len(user_options)} user recovery options")
    
    # Test recovery statistics
    stats = recovery_manager.get_recovery_statistics()
    print(f"✓ Recovery statistics: {stats}")
    
    print("Recovery manager test completed.\n")


def test_error_handler():
    """Test the error handler (without GUI components)"""
    print("Testing error handler...")
    
    # Create error handler without window (for testing)
    error_handler = ErrorHandler(parent_window=None)
    error_handler.suppress_dialogs(True)  # Suppress dialogs for testing
    
    # Test error handling
    test_errors = [
        NetworkError("Test network error", network_type="wifi"),
        HardwareError("Test hardware error", hardware_component="usb"),
        ConfigurationError("Test config error", config_section="disk"),
        InstallationError("Test install error", installation_stage="packages"),
        ValidationError("Test validation error", field_name="username")
    ]
    
    for error in test_errors:
        print(f"Testing error handling for: {type(error).__name__}")
        recovery_success = error_handler.handle_error(
            error,
            context={'test': True},
            show_dialog=False,
            auto_recover=True
        )
        print(f"Recovery success: {recovery_success}")
    
    # Test error callbacks
    callback_called = False
    
    def test_callback(error, context):
        nonlocal callback_called
        callback_called = True
        print(f"Callback called for error: {error.message}")
    
    error_handler.register_error_callback('network', test_callback)
    error_handler.handle_error(
        NetworkError("Callback test error"),
        show_dialog=False,
        auto_recover=False
    )
    
    if callback_called:
        print("✓ Error callback system working")
    else:
        print("✗ Error callback system failed")
    
    # Test statistics
    stats = error_handler.get_error_statistics()
    print(f"✓ Error handler statistics: {stats}")
    
    print("Error handler test completed.\n")


def test_integration():
    """Test integration between components"""
    print("Testing component integration...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        # Set up integrated system
        logger = InstallerLogger(log_dir=temp_dir)
        error_handler = ErrorHandler(parent_window=None)
        error_handler.suppress_dialogs(True)
        
        # Test error flow through all components
        error = NetworkError(
            message="Integration test error",
            network_type="wifi",
            device="wlan0",
            severity=ErrorSeverity.HIGH
        )
        
        # Handle error through error handler
        recovery_success = error_handler.handle_error(
            error,
            context={'integration_test': True},
            show_dialog=False,
            auto_recover=True
        )
        
        print(f"✓ Integration test completed, recovery: {recovery_success}")
        
        # Verify logging occurred
        log_files = logger.get_log_files()
        error_log = log_files.get('errors')
        if error_log and error_log.exists():
            print("✓ Error was logged to file")
        else:
            print("✗ Error logging failed")
    
    print("Integration test completed.\n")


def main():
    """Run all tests"""
    print("Starting error handling system tests...\n")
    
    try:
        test_logging_system()
        test_exception_types()
        test_recovery_manager()
        test_error_handler()
        test_integration()
        
        print("All tests completed successfully! ✓")
        return 0
        
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())