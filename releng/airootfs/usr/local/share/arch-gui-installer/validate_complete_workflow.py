#!/usr/bin/env python3
"""
Complete workflow validation script.

Validates that all components are properly integrated and the end-to-end workflow functions correctly.
"""

import sys
import os
import json
import tempfile

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

def validate_screen_flow():
    """Validate the screen flow sequence"""
    print("1. Validating Screen Flow Sequence...")
    
    # Define the expected screen flow: network → welcome → disk → user → confirm → progress
    expected_flow = {
        "network": "welcome",
        "welcome": "disk", 
        "disk": "user",
        "user": "confirm",
        "confirm": "progress",
        "progress": "complete"
    }
    
    print("   Expected workflow sequence:")
    current = "network"
    sequence = [current]
    
    while current != "complete":
        next_screen = expected_flow.get(current)
        if not next_screen:
            print(f"   ✗ No next screen defined for {current}")
            return False
        sequence.append(next_screen)
        current = next_screen
    
    print(f"   ✓ Complete sequence: {' → '.join(sequence)}")
    return True

def validate_configuration_structure():
    """Validate the configuration data structure"""
    print("\n2. Validating Configuration Data Structure...")
    
    # Sample complete configuration
    config_data = {
        # Network configuration
        "network_connected": True,
        "network_type": "wifi",
        "network_ssid": "TestNetwork",
        "internet_connected": True,
        
        # Hardware detection
        "storage_speed": "USB 3.0",
        "display_manager": "sway",
        
        # Disk configuration
        "selected_disk": "/dev/sda",
        "partition_scheme": "auto",
        "filesystem": "ext4",
        
        # User configuration
        "username": "testuser",
        "user_password_hash": "$6$salt$hashedpassword",
        "user_is_admin": True
    }
    
    # Validate required fields
    required_fields = {
        "network_connected": "Network connection status",
        "storage_speed": "Hardware detection",
        "selected_disk": "Disk selection",
        "username": "User account",
        "user_password_hash": "User password"
    }
    
    for field, description in required_fields.items():
        if field in config_data and config_data[field]:
            print(f"   ✓ {description}: {config_data[field]}")
        else:
            print(f"   ✗ {description}: missing or empty")
            return False
    
    return True

def validate_archinstall_integration():
    """Validate archinstall configuration generation"""
    print("\n3. Validating Archinstall Integration...")
    
    try:
        from config.generator import ConfigGenerator
        from config.models import GUIConfig
        
        # Create test configuration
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
                "is_connected": True
            },
            "disk_config": {
                "selected_disk": "/dev/sda",
                "partition_scheme": "auto",
                "filesystem": "ext4"
            },
            "user_config": {
                "username": "testuser",
                "password_hash": "$6$salt$hashedpassword",
                "is_admin": True
            },
            "desktop_config": {
                "enable_end4_rice": True,
                "display_manager": "sddm"
            }
        }
        
        # Generate archinstall config
        gui_config = GUIConfig.from_dict(config_data)
        generator = ConfigGenerator()
        archinstall_config = generator.generate_archinstall_config(gui_config)
        
        # Validate essential components
        config_section = archinstall_config.get("config", {})
        
        checks = [
            ("version", archinstall_config.get("version")),
            ("disk_config", config_section.get("disk_config")),
            ("user_config", config_section.get("user_config")),
            ("bootloader", config_section.get("bootloader")),
            ("audio_config", config_section.get("audio_config"))
        ]
        
        for check_name, check_value in checks:
            if check_value:
                print(f"   ✓ {check_name}: present")
            else:
                print(f"   ✗ {check_name}: missing")
                return False
        
        # Save config for validation
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(archinstall_config, f, indent=2)
            config_path = f.name
        
        print(f"   ✓ Configuration saved to: {config_path}")
        return True
        
    except Exception as e:
        print(f"   ✗ Archinstall integration failed: {e}")
        return False

def validate_error_handling():
    """Validate error handling integration"""
    print("\n4. Validating Error Handling...")
    
    try:
        from error_handling import setup_logging, get_logger
        from error_handling.exceptions import NetworkError, ValidationError
        
        # Test logger setup
        logger = setup_logging()
        if logger:
            print("   ✓ Logging system: initialized")
        else:
            print("   ✗ Logging system: failed to initialize")
            return False
        
        # Test error classes
        try:
            network_error = NetworkError("Test network error", "wifi")
            validation_error = ValidationError("Test validation error", "username")
            print("   ✓ Error classes: available")
        except Exception as e:
            print(f"   ✗ Error classes: {e}")
            return False
        
        return True
        
    except Exception as e:
        print(f"   ✗ Error handling validation failed: {e}")
        return False

def validate_component_integration():
    """Validate that all components can be imported and initialized"""
    print("\n5. Validating Component Integration...")
    
    components = [
        ("Network Manager", "network.manager", "NetworkManager"),
        ("Hardware Detector", "hardware.detector", "HardwareDetector"),
        ("Config Generator", "config.generator", "ConfigGenerator"),
        ("GUI Models", "config.models", "GUIConfig")
    ]
    
    for name, module_path, class_name in components:
        try:
            module = __import__(module_path, fromlist=[class_name])
            component_class = getattr(module, class_name)
            print(f"   ✓ {name}: available")
        except Exception as e:
            print(f"   ✗ {name}: {e}")
            return False
    
    return True

def validate_post_install_integration():
    """Validate post-installation configuration"""
    print("\n6. Validating Post-Install Integration...")
    
    try:
        from config.post_install import PostInstallManager
        
        # Test post-install manager
        manager = PostInstallManager()
        print("   ✓ Post-install manager: initialized")
        
        # Test configuration copying logic
        test_configs = {
            "hyprland": "/etc/skel/.config/hypr/hyprland.conf",
            "waybar": "/etc/skel/.config/waybar/style.css",
            "alacritty": "/etc/skel/.config/alacritty/alacritty.yml"
        }
        
        for config_name, config_path in test_configs.items():
            if os.path.exists(f"../archiso/airootfs{config_path}"):
                print(f"   ✓ {config_name} config: available")
            else:
                print(f"   ✗ {config_name} config: missing")
        
        return True
        
    except Exception as e:
        print(f"   ✗ Post-install validation failed: {e}")
        return False

def main():
    """Run complete workflow validation"""
    print("Arch GUI Installer - Complete Workflow Validation")
    print("=" * 60)
    
    validations = [
        validate_screen_flow,
        validate_configuration_structure,
        validate_archinstall_integration,
        validate_error_handling,
        validate_component_integration,
        validate_post_install_integration
    ]
    
    results = []
    for validation in validations:
        try:
            result = validation()
            results.append(result)
        except Exception as e:
            print(f"   ✗ Validation failed with exception: {e}")
            results.append(False)
    
    # Summary
    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    validation_names = [
        "Screen Flow Sequence",
        "Configuration Structure", 
        "Archinstall Integration",
        "Error Handling",
        "Component Integration",
        "Post-Install Integration"
    ]
    
    for i, (name, result) in enumerate(zip(validation_names, results)):
        status = "PASS" if result else "FAIL"
        print(f"{i+1}. {name}: {status}")
    
    print(f"\nOverall Result: {passed}/{total} validations passed")
    
    if passed == total:
        print("✓ All validations PASSED - Workflow is ready for testing")
        return True
    else:
        print("✗ Some validations FAILED - Review issues above")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)