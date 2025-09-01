#!/usr/bin/env python3
"""
Example usage of the PostInstallationManager.

This script demonstrates how to use the post-installation configuration manager
to copy configurations from the ISO to the installed system after archinstall completes.
"""

import logging
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.post_install import PostInstallationManager, PostInstallResult
from config.models import (
    GUIConfig, UserConfig, DesktopConfig, HardwareInfo, 
    NetworkConfig, PartitionConfig, StorageSpeed, 
    GraphicsInfo, GraphicsType
)


def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('/tmp/post_install.log')
        ]
    )


def create_example_config() -> GUIConfig:
    """Create example GUI configuration for demonstration"""
    
    # Hardware information
    graphics = GraphicsInfo(
        type=GraphicsType.INTEL,
        driver="i915",
        vendor="Intel Corporation",
        model="UHD Graphics 620"
    )
    
    hardware = HardwareInfo(
        storage_speed=StorageSpeed.USB3,
        memory_gb=8,
        cpu_cores=4,
        graphics=graphics,
        boot_mode="uefi"
    )
    
    # Network configuration
    network = NetworkConfig(
        connection_type="wifi",
        ssid="HomeNetwork",
        device="wlan0",
        connection_name="HomeNetwork",
        is_connected=True
    )
    
    # Partition configuration
    partitions = PartitionConfig(
        selected_disk="sda",
        partition_scheme="auto",
        filesystem="ext4",
        enable_encryption=False,
        swap_size=4096  # 4GB swap
    )
    
    # User configuration
    user = UserConfig(
        username="archuser",
        password_hash="$6$rounds=656000$example$hash",
        is_admin=True,
        shell="/bin/bash"
    )
    
    # Desktop configuration
    desktop = DesktopConfig(
        enable_end4_rice=True,
        display_manager="sddm",
        additional_packages=["firefox", "code", "discord"],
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


def run_post_installation_example():
    """Run post-installation configuration example"""
    
    print("=== Arch GUI Installer - Post-Installation Configuration Example ===\n")
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    # Create example configuration
    config = create_example_config()
    print(f"Created configuration for user: {config.user.username}")
    print(f"Target system: {config.partitions.selected_disk} with {config.partitions.filesystem}")
    print(f"Desktop: Hyprland with end_4 rice: {config.desktop.enable_end4_rice}")
    print()
    
    # Initialize post-installation manager
    # In real usage, target_root would be /mnt (where archinstall mounts the new system)
    # and iso_root would be / (the current ISO environment)
    manager = PostInstallationManager(
        target_root="/mnt",  # Standard archinstall mount point
        iso_root="/"         # Current ISO environment
    )
    
    print("Initialized PostInstallationManager")
    print(f"Target root: {manager.target_root}")
    print(f"ISO root: {manager.iso_root}")
    print()
    
    # Check if we're actually in a post-archinstall environment
    if not Path("/mnt/etc").exists():
        print("WARNING: This appears to be a demonstration run.")
        print("In real usage, this would run after archinstall completes")
        print("and the new system is mounted at /mnt")
        print()
        
        # For demonstration, show what would happen
        print("=== Post-Installation Tasks That Would Be Executed ===")
        print("1. Prepare chroot environment (mount /proc, /sys, /dev, etc.)")
        print("2. Copy Hyprland configuration from ISO to user home")
        print("3. Copy end_4 dotfiles (waybar, kitty, wofi, etc.)")
        print("4. Setup grub bootloader configuration")
        print("5. Configure SDDM display manager for Hyprland")
        print("6. Install end_4 dependencies (waybar, wofi, kitty, etc.)")
        print("7. Set proper file permissions for user configurations")
        print("8. Cleanup chroot environment")
        print()
        
        print("=== Configuration Files That Would Be Copied ===")
        print("- ~/.config/hypr/hyprland.conf (Hyprland window manager config)")
        print("- ~/.config/waybar/ (Status bar configuration)")
        print("- ~/.config/kitty/ (Terminal emulator configuration)")
        print("- ~/.config/wofi/ (Application launcher configuration)")
        print("- ~/Pictures/Wallpapers/ (end_4 wallpaper collection)")
        print("- /etc/sddm.conf.d/hyprland.conf (Display manager config)")
        print("- /usr/share/wayland-sessions/hyprland.desktop (Session entry)")
        print()
        
        return
    
    # Run post-installation configuration
    print("Starting post-installation configuration...")
    try:
        result = manager.run_post_installation(config)
        
        print("\n=== Post-Installation Results ===")
        print(f"Overall Success: {result.success}")
        print(f"Completed Tasks: {len(result.completed_tasks)}")
        print(f"Failed Tasks: {len(result.failed_tasks)}")
        
        if result.completed_tasks:
            print("\nCompleted Tasks:")
            for task in result.completed_tasks:
                print(f"  ✓ {task}")
        
        if result.failed_tasks:
            print("\nFailed Tasks:")
            for task in result.failed_tasks:
                print(f"  ✗ {task}")
        
        if result.error_messages:
            print("\nError Messages:")
            for error in result.error_messages:
                print(f"  ! {error}")
        
        if result.success:
            print("\n🎉 Post-installation configuration completed successfully!")
            print("The system is now ready with Hyprland and end_4 rice configuration.")
        else:
            print("\n⚠️  Post-installation completed with some errors.")
            print("Check the logs for detailed error information.")
            
    except Exception as e:
        logger.error(f"Post-installation failed with exception: {e}")
        print(f"\n❌ Post-installation failed: {e}")
        return False
    
    return result.success


def integration_example():
    """Show how to integrate with the main installer workflow"""
    
    print("\n=== Integration with Main Installer ===")
    print("""
This post-installation manager would typically be called from the main installer
after archinstall completes successfully:

```python
from config.post_install import PostInstallationManager
from config.generator import ConfigGenerator

# After archinstall completes successfully
def complete_installation(gui_config: GUIConfig):
    # Generate archinstall config and run installation
    generator = ConfigGenerator()
    archinstall_config = generator.generate_archinstall_config(gui_config)
    
    # Run archinstall (this installs the base system)
    install_result = run_archinstall(archinstall_config)
    
    if install_result.success:
        # Now run post-installation configuration
        post_install_manager = PostInstallationManager()
        post_result = post_install_manager.run_post_installation(gui_config)
        
        if post_result.success:
            print("Installation completed successfully!")
            return True
        else:
            print("Base installation succeeded, but configuration failed")
            return False
    else:
        print("Base installation failed")
        return False
```

The post-installation manager handles all the configuration copying that happens
after the base system is installed but before the first boot.
""")


if __name__ == "__main__":
    success = run_post_installation_example()
    integration_example()
    
    if success:
        print("\n✅ Example completed successfully")
        sys.exit(0)
    else:
        print("\n❌ Example completed with errors")
        sys.exit(1)