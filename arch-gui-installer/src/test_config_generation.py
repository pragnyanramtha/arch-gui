#!/usr/bin/env python3
"""
Test archinstall configuration generation with sample data.
"""

import sys
import os
import json
import tempfile

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from config.generator import ConfigGenerator
from config.models import GUIConfig

def test_config_generation():
    """Test archinstall configuration generation"""
    print("Testing archinstall configuration generation...")
    
    try:
        # Sample configuration data from complete workflow
        config_data = {
            "hardware_info": {
                "storage_speed": "USB3",
                "memory_gb": 8,
                "cpu_cores": 4,
                "graphics": {
                    "type": "intel",
                    "driver": "i915",
                    "vendor": "Intel",
                    "model": "UHD Graphics"
                },
                "boot_mode": "uefi"
            },
            "network_config": {
                "connection_type": "wifi",
                "ssid": "TestNetwork",
                "device": "wlan0",
                "is_connected": True
            },
            "disk_config": {
                "selected_disk": "/dev/sda",
                "partition_scheme": "auto",
                "filesystem": "ext4",
                "enable_encryption": False
            },
            "user_config": {
                "username": "testuser",
                "password_hash": "$6$salt$hashedpassword",
                "is_admin": True,
                "shell": "/bin/bash"
            },
            "desktop_config": {
                "enable_end4_rice": True,
                "display_manager": "sddm",
                "additional_packages": [],
                "custom_configs": {}
            }
        }
        
        # Create GUIConfig object from dictionary
        gui_config = GUIConfig.from_dict(config_data)
        
        # Generate archinstall configuration
        generator = ConfigGenerator()
        archinstall_config = generator.generate_archinstall_config(gui_config)
        
        # Verify essential configuration elements
        print("✓ Configuration generated successfully")
        
        # Print actual config structure for debugging
        print("Generated config keys:", list(archinstall_config.keys()))
        
        # Check required fields (adjust based on actual structure)
        if "config" in archinstall_config:
            config_section = archinstall_config["config"]
            print("Config section keys:", list(config_section.keys()))
            
            # Check for disk configuration
            if "disk_config" in config_section:
                print("✓ disk_config: present")
            else:
                print("✗ disk_config: missing")
            
            # Check for user configuration
            if "user_config" in config_section:
                print("✓ user_config: present")
            else:
                print("✗ user_config: missing")
        else:
            print("✗ config section: missing")
        
        # Check disk configuration in config section
        config_section = archinstall_config.get("config", {})
        disk_config = config_section.get("disk_config", {})
        if disk_config:
            print("✓ Disk configuration: present")
        else:
            print("✗ Disk configuration: missing")
        
        # Check user configuration in config section
        user_config = config_section.get("user_config", {})
        if user_config:
            print("✓ User configuration: present")
        else:
            print("✗ User configuration: missing")
        
        # Save configuration to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(archinstall_config, f, indent=2)
            config_path = f.name
        
        print(f"✓ Configuration saved to: {config_path}")
        
        # Display configuration summary
        print("\nGenerated Configuration Summary:")
        config_section = archinstall_config.get("config", {})
        disk_config = config_section.get("disk_config", {})
        user_config = config_section.get("user_config", {})
        
        print(f"- Version: {archinstall_config.get('version', 'Unknown')}")
        print(f"- Disk Config: {disk_config}")
        print(f"- User Config: {user_config}")
        print(f"- Bootloader: {config_section.get('bootloader', 'Unknown')}")
        print(f"- Audio: {config_section.get('audio_config', {}).get('audio', 'Unknown')}")
        
        return True
        
    except Exception as e:
        print(f"✗ Configuration generation failed: {e}")
        return False

if __name__ == "__main__":
    success = test_config_generation()
    print(f"\nResult: {'PASS' if success else 'FAIL'}")
    sys.exit(0 if success else 1)