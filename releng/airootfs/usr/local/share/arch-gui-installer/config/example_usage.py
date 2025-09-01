#!/usr/bin/env python3
"""
Example usage of the archinstall configuration generator.

This demonstrates how the GUI installer would use the ConfigGenerator
to convert user selections into archinstall-compatible configuration.
"""

import json
import sys
from pathlib import Path

# Add the src directory to the path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.generator import ConfigGenerator, ValidationError
from config.models import (
    GUIConfig, PartitionConfig, UserConfig, NetworkConfig, 
    DesktopConfig, HardwareInfo, StorageSpeed, GraphicsInfo, GraphicsType
)


def create_example_config() -> GUIConfig:
    """Create an example GUI configuration"""
    
    # Hardware information (would come from hardware detection)
    hardware = HardwareInfo(
        storage_speed=StorageSpeed.USB3,
        memory_gb=8,
        cpu_cores=4,
        graphics=GraphicsInfo(
            type=GraphicsType.INTEL,
            driver="i915",
            vendor="Intel Corporation",
            model="Intel HD Graphics 620"
        ),
        boot_mode="uefi"
    )
    
    # Network configuration (would come from network setup screen)
    network = NetworkConfig(
        connection_type="wifi",
        ssid="MyHomeNetwork",
        device="wlan0",
        connection_name="MyHomeNetwork",
        is_connected=True
    )
    
    # Disk configuration (would come from disk selection screen)
    partitions = PartitionConfig(
        selected_disk="sda",
        partition_scheme="auto",
        filesystem="ext4",
        enable_encryption=False,
        swap_size=None  # Auto-calculate
    )
    
    # User configuration (would come from user creation screen)
    user = UserConfig(
        username="archuser",
        password_hash="$6$rounds=656000$salt$hash",  # Would be generated from actual password
        is_admin=True,
        shell="/bin/bash"
    )
    
    # Desktop configuration
    desktop = DesktopConfig(
        enable_end4_rice=True,
        display_manager="sddm",
        additional_packages=["vim", "htop", "neofetch"],
        custom_configs={}
    )
    
    return GUIConfig(
        hardware=hardware,
        network=network,
        partitions=partitions,
        user=user,
        desktop=desktop,
        installation_mode="gui",
        locale="en_US.UTF-8",
        timezone="America/New_York",
        keyboard_layout="us"
    )


def main():
    """Demonstrate configuration generation"""
    print("Archinstall Configuration Generator Example")
    print("=" * 50)
    
    # Create example GUI configuration
    print("1. Creating example GUI configuration...")
    gui_config = create_example_config()
    print(f"   - User: {gui_config.user.username}")
    print(f"   - Disk: /dev/{gui_config.partitions.selected_disk}")
    print(f"   - Filesystem: {gui_config.partitions.filesystem}")
    print(f"   - Network: {gui_config.network.connection_type} ({gui_config.network.ssid})")
    print(f"   - Graphics: {gui_config.hardware.graphics.type.value}")
    print(f"   - Memory: {gui_config.hardware.memory_gb}GB")
    
    # Initialize configuration generator
    print("\n2. Initializing configuration generator...")
    generator = ConfigGenerator()
    
    # Validate GUI configuration
    print("\n3. Validating GUI configuration...")
    is_valid, errors = generator.validate_config(gui_config)
    
    if not is_valid:
        print("   ❌ Configuration validation failed:")
        for error in errors:
            print(f"      - {error}")
        return 1
    else:
        print("   ✅ Configuration is valid")
    
    # Generate archinstall configuration
    print("\n4. Generating archinstall configuration...")
    try:
        archinstall_config = generator.generate_archinstall_config(gui_config)
        print("   ✅ Configuration generated successfully")
    except ValidationError as e:
        print(f"   ❌ Configuration generation failed: {e}")
        return 1
    
    # Validate generated archinstall configuration
    print("\n5. Validating generated archinstall configuration...")
    is_valid, errors = generator.validate_archinstall_config(archinstall_config)
    
    if not is_valid:
        print("   ❌ Generated configuration validation failed:")
        for error in errors:
            print(f"      - {error}")
        return 1
    else:
        print("   ✅ Generated configuration is valid")
    
    # Display key configuration sections
    print("\n6. Configuration Summary:")
    config = archinstall_config["config"]
    
    print(f"   - Hostname: {config['hostname']}")
    print(f"   - Timezone: {config['timezone']}")
    print(f"   - Bootloader: {config['bootloader']}")
    print(f"   - Filesystem: {list(config['disk_config'].values())[0]['partitions'][1]['filesystem']['format']}")
    print(f"   - User: {list(config['user_config'].keys())[0]}")
    print(f"   - Packages: {len(config['packages'])} packages")
    print(f"   - Custom commands: {len(config['custom-commands'])} commands")
    
    # Save configuration to file
    output_file = "/tmp/archinstall_config.json"
    print(f"\n7. Saving configuration to {output_file}...")
    try:
        generator.save_config_to_file(archinstall_config, output_file)
        print("   ✅ Configuration saved successfully")
        print(f"   📁 File size: {Path(output_file).stat().st_size} bytes")
    except ValidationError as e:
        print(f"   ❌ Failed to save configuration: {e}")
        return 1
    
    # Display sample of generated JSON
    print("\n8. Sample of generated configuration:")
    print("   " + "─" * 40)
    sample_config = {
        "version": archinstall_config["version"],
        "config": {
            "hostname": config["hostname"],
            "timezone": config["timezone"],
            "bootloader": config["bootloader"],
            "user_count": len(config["user_config"]),
            "package_count": len(config["packages"]),
            "disk_count": len(config["disk_config"])
        }
    }
    print("   " + json.dumps(sample_config, indent=2).replace("\n", "\n   "))
    print("   " + "─" * 40)
    
    print(f"\n✅ Configuration generation completed successfully!")
    print(f"📋 Full configuration saved to: {output_file}")
    print(f"🚀 Ready for archinstall execution!")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())