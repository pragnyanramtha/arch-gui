#!/usr/bin/env python3
"""
Simple test for error handling system
"""

import sys
import os
import tempfile

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from error_handling import (
    NetworkError, HardwareError, ConfigurationError,
    ErrorSeverity, ErrorCategory, get_logger
)

def main():
    print("Testing basic error handling functionality...")
    
    # Test logger
    logger = get_logger()
    logger.info("Test message")
    print("✓ Logger working")
    
    # Test error creation
    network_error = NetworkError(
        message="Test WiFi error",
        network_type="wifi",
        device="wlan0"
    )
    print(f"✓ NetworkError created: {network_error.get_user_message()}")
    
    hardware_error = HardwareError(
        message="Test USB error",
        hardware_component="usb_storage"
    )
    print(f"✓ HardwareError created: {hardware_error.get_user_message()}")
    
    config_error = ConfigurationError(
        message="Test config error",
        config_section="disk_config"
    )
    print(f"✓ ConfigurationError created: {config_error.get_user_message()}")
    
    print("Basic error handling test completed successfully!")
    return 0

if __name__ == "__main__":
    sys.exit(main())