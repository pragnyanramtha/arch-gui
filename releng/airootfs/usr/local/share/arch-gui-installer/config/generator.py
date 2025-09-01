"""
Archinstall configuration generator.

Converts GUI selections to archinstall-compatible config.json format.
"""

import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path

from .models import GUIConfig, StorageSpeed, GraphicsType

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Configuration validation error"""
    pass


class ConfigGenerator:
    """Generates archinstall configuration from GUI selections"""
    
    def __init__(self):
        self.config_template = self._get_base_config_template()
    
    def _get_base_config_template(self) -> Dict[str, Any]:
        """Get base archinstall configuration template"""
        return {
            "version": "2.8.0",
            "config": {
                "archinstall-language": "English",
                "audio_config": {
                    "audio": "pipewire"
                },
                "bootloader": "Grub",
                "custom-commands": [],
                "debug": False,
                "disk_config": {},
                "disk_encryption": None,
                "hostname": "archlinux",
                "kernels": ["linux"],
                "locale_config": {
                    "kb_layout": "us",
                    "sys_enc": "UTF-8",
                    "sys_lang": "en_US"
                },
                "mirror_config": {
                    "custom_mirrors": [],
                    "mirror_regions": {
                        "Worldwide": ["https://geo.mirror.pkgbuild.com/$repo/os/$arch"]
                    }
                },
                "network_config": {
                    "type": "nm"
                },
                "no_pkg_lookups": False,
                "ntp": True,
                "offline": False,
                "packages": [],
                "parallel downloads": 0,
                "profile_config": None,
                "script": "guided",
                "silent": False,
                "swap": True,
                "timezone": "UTC",
                "user_config": {},
                "version": "2.8.0"
            }
        }
    
    def validate_config(self, gui_config: GUIConfig) -> Tuple[bool, List[str]]:
        """
        Validate GUI configuration for completeness and correctness.
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Validate hardware info
        if not gui_config.hardware:
            errors.append("Hardware information is missing")
        else:
            if not gui_config.hardware.storage_speed:
                errors.append("Storage speed detection is missing")
            if gui_config.hardware.memory_gb < 1:
                errors.append("Insufficient memory detected (minimum 1GB required)")
        
        # Validate network config
        if not gui_config.network:
            errors.append("Network configuration is missing")
        elif not gui_config.network.is_connected:
            errors.append("Network connection is required for installation")
        
        # Validate partition config
        if not gui_config.partitions:
            errors.append("Disk configuration is missing")
        else:
            if not gui_config.partitions.selected_disk:
                errors.append("No disk selected for installation")
            if gui_config.partitions.partition_scheme not in ["auto", "manual"]:
                errors.append("Invalid partition scheme")
            if gui_config.partitions.filesystem not in ["ext4", "btrfs"]:
                errors.append("Invalid filesystem selection")
        
        # Validate user config
        if not gui_config.user:
            errors.append("User configuration is missing")
        else:
            if not gui_config.user.username:
                errors.append("Username is required")
            if len(gui_config.user.username) < 3:
                errors.append("Username must be at least 3 characters")
            if not gui_config.user.password_hash:
                errors.append("Password hash is missing")
        
        # Validate desktop config
        if not gui_config.desktop:
            errors.append("Desktop configuration is missing")
        
        return len(errors) == 0, errors
    
    def generate_archinstall_config(self, gui_config: GUIConfig) -> Dict[str, Any]:
        """
        Generate archinstall-compatible configuration from GUI selections.
        
        Args:
            gui_config: Complete GUI configuration
            
        Returns:
            Dictionary containing archinstall configuration
            
        Raises:
            ValidationError: If configuration is invalid
        """
        # Validate configuration first
        is_valid, errors = self.validate_config(gui_config)
        if not is_valid:
            raise ValidationError(f"Configuration validation failed: {'; '.join(errors)}")
        
        # Start with base template
        config = self.config_template.copy()
        
        # Configure basic system settings
        self._configure_basic_settings(config, gui_config)
        
        # Configure disk and partitioning
        self._configure_disk_config(config, gui_config)
        
        # Configure user account
        self._configure_user_config(config, gui_config)
        
        # Configure packages and desktop environment
        self._configure_packages_and_desktop(config, gui_config)
        
        # Configure bootloader and display manager
        self._configure_bootloader_and_display(config, gui_config)
        
        # Add post-installation hooks
        self._add_post_install_hooks(config, gui_config)
        
        logger.info("Generated archinstall configuration successfully")
        return config
    
    def _configure_basic_settings(self, config: Dict[str, Any], gui_config: GUIConfig) -> None:
        """Configure basic system settings"""
        config["config"]["hostname"] = "archlinux"
        config["config"]["timezone"] = gui_config.timezone
        
        # Locale configuration
        config["config"]["locale_config"] = {
            "kb_layout": gui_config.keyboard_layout,
            "sys_enc": "UTF-8",
            "sys_lang": gui_config.locale.split('.')[0]  # e.g., "en_US" from "en_US.UTF-8"
        }
        
        # Network configuration - use NetworkManager
        config["config"]["network_config"] = {
            "type": "nm"
        }
        
        # Audio configuration
        config["config"]["audio_config"] = {
            "audio": "pipewire"
        }
        
        # Enable NTP for time synchronization
        config["config"]["ntp"] = True
    
    def _configure_disk_config(self, config: Dict[str, Any], gui_config: GUIConfig) -> None:
        """Configure disk partitioning"""
        disk_path = f"/dev/{gui_config.partitions.selected_disk}"
        
        # Determine if we're using UEFI or BIOS
        is_uefi = gui_config.hardware.boot_mode == "uefi"
        
        # Configure disk layout
        disk_config = {
            disk_path: {
                "partitions": []
            }
        }
        
        if is_uefi:
            # UEFI boot partition
            disk_config[disk_path]["partitions"].append({
                "boot": True,
                "encrypted": False,
                "filesystem": {
                    "format": "fat32"
                },
                "mountpoint": "/boot",
                "size": "512MiB",
                "start": "1MiB",
                "type": "primary",
                "wipe": True
            })
        else:
            # BIOS boot partition
            disk_config[disk_path]["partitions"].append({
                "boot": True,
                "encrypted": False,
                "filesystem": None,
                "mountpoint": None,
                "size": "1MiB",
                "start": "1MiB",
                "type": "primary",
                "wipe": True
            })
        
        # Calculate swap size
        swap_size = self._calculate_swap_size(gui_config)
        
        # Root partition
        root_partition = {
            "encrypted": gui_config.partitions.enable_encryption,
            "filesystem": {
                "format": gui_config.partitions.filesystem
            },
            "mountpoint": "/",
            "size": "100%",
            "start": "513MiB" if is_uefi else "2MiB",
            "type": "primary",
            "wipe": True
        }
        
        # If swap is enabled, adjust root partition size
        if swap_size > 0:
            root_partition["size"] = f"-{swap_size}MiB"
        
        disk_config[disk_path]["partitions"].append(root_partition)
        
        # Add swap partition if needed
        if swap_size > 0:
            disk_config[disk_path]["partitions"].append({
                "encrypted": False,
                "filesystem": {
                    "format": "linux-swap"
                },
                "mountpoint": None,
                "size": f"{swap_size}MiB",
                "start": f"-{swap_size}MiB",
                "type": "primary",
                "wipe": True
            })
        
        config["config"]["disk_config"] = disk_config
        
        # Configure disk encryption if enabled
        if gui_config.partitions.enable_encryption:
            config["config"]["disk_encryption"] = {
                "encryption_type": "luks",
                "partitions": [disk_path + "2"]  # Assuming root is second partition
            }
        
        # Configure swap
        config["config"]["swap"] = swap_size > 0
    
    def _calculate_swap_size(self, gui_config: GUIConfig) -> int:
        """Calculate appropriate swap size in MB"""
        if gui_config.partitions.swap_size is not None:
            return gui_config.partitions.swap_size
        
        # Auto-calculate based on RAM
        memory_gb = gui_config.hardware.memory_gb
        
        if memory_gb <= 2:
            return memory_gb * 1024  # Same as RAM
        elif memory_gb <= 8:
            return 2048  # 2GB
        elif memory_gb <= 16:
            return 4096  # 4GB
        else:
            return 8192  # 8GB max
    
    def _configure_user_config(self, config: Dict[str, Any], gui_config: GUIConfig) -> None:
        """Configure user account"""
        user_config = {
            gui_config.user.username: {
                "!password": gui_config.user.password_hash,
                "sudo": gui_config.user.is_admin
            }
        }
        
        config["config"]["user_config"] = user_config
    
    def _configure_packages_and_desktop(self, config: Dict[str, Any], gui_config: GUIConfig) -> None:
        """Configure packages and desktop environment"""
        # Base packages for GUI installer
        base_packages = [
            # Desktop environment
            "hyprland",
            "sway",
            "waybar",
            "wofi",
            "mako",
            "grim",
            "slurp",
            "wl-clipboard",
            
            # Display manager
            "sddm",
            
            # Audio
            "pipewire",
            "pipewire-alsa",
            "pipewire-pulse",
            "pipewire-jack",
            "wireplumber",
            
            # Network
            "networkmanager",
            "network-manager-applet",
            
            # Fonts
            "ttf-dejavu",
            "ttf-liberation",
            "noto-fonts",
            "noto-fonts-emoji",
            
            # Terminal and basic tools
            "alacritty",
            "firefox",
            "nautilus",
            "gedit",
            
            # Development tools (for end_4 dotfiles)
            "git",
            "base-devel",
            
            # Graphics drivers
            *self._get_graphics_packages(gui_config.hardware.graphics.type)
        ]
        
        # Add user-specified additional packages
        if gui_config.desktop.additional_packages:
            base_packages.extend(gui_config.desktop.additional_packages)
        
        config["config"]["packages"] = base_packages
    
    def _get_graphics_packages(self, graphics_type: GraphicsType) -> List[str]:
        """Get appropriate graphics driver packages"""
        packages = []
        
        if graphics_type == GraphicsType.INTEL:
            packages.extend([
                "mesa",
                "intel-media-driver",
                "vulkan-intel"
            ])
        elif graphics_type == GraphicsType.AMD:
            packages.extend([
                "mesa",
                "xf86-video-amdgpu",
                "vulkan-radeon"
            ])
        elif graphics_type == GraphicsType.NVIDIA:
            packages.extend([
                "nvidia",
                "nvidia-utils",
                "nvidia-settings"
            ])
        else:
            # Generic/unknown graphics
            packages.append("mesa")
        
        return packages
    
    def _configure_bootloader_and_display(self, config: Dict[str, Any], gui_config: GUIConfig) -> None:
        """Configure bootloader and display manager"""
        # Use GRUB bootloader
        config["config"]["bootloader"] = "Grub"
        
        # Configure display manager profile
        config["config"]["profile_config"] = {
            "profile": {
                "path": "/usr/lib/python3.11/site-packages/archinstall/profiles/desktop.py"
            },
            "desktop": "hyprland",
            "greeter": "sddm"
        }
    
    def _add_post_install_hooks(self, config: Dict[str, Any], gui_config: GUIConfig) -> None:
        """Add post-installation custom commands"""
        custom_commands = []
        
        # Enable NetworkManager
        custom_commands.append("systemctl enable NetworkManager")
        
        # Enable SDDM display manager
        custom_commands.append("systemctl enable sddm")
        
        # Enable audio services
        custom_commands.append("systemctl --user enable pipewire")
        custom_commands.append("systemctl --user enable pipewire-pulse")
        
        # Create user directories
        username = gui_config.user.username
        custom_commands.extend([
            f"mkdir -p /home/{username}/.config",
            f"chown -R {username}:{username} /home/{username}/.config"
        ])
        
        # Install end_4 dotfiles if enabled
        if gui_config.desktop.enable_end4_rice:
            custom_commands.extend([
                # Clone end_4 dotfiles (placeholder - actual repo would be specified)
                f"su - {username} -c 'git clone https://github.com/end-4/dots-hyprland.git /tmp/end4-dots'",
                f"su - {username} -c 'cp -r /tmp/end4-dots/.config/* /home/{username}/.config/'",
                f"chown -R {username}:{username} /home/{username}/.config",
                "rm -rf /tmp/end4-dots"
            ])
        
        config["config"]["custom-commands"] = custom_commands
    
    def save_config_to_file(self, config: Dict[str, Any], file_path: str) -> None:
        """
        Save configuration to JSON file.
        
        Args:
            config: Configuration dictionary
            file_path: Path to save the configuration file
        """
        try:
            config_path = Path(file_path)
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Configuration saved to {file_path}")
            
        except Exception as e:
            logger.error(f"Failed to save configuration to {file_path}: {e}")
            raise ValidationError(f"Failed to save configuration: {e}")
    
    def load_config_from_file(self, file_path: str) -> Dict[str, Any]:
        """
        Load configuration from JSON file.
        
        Args:
            file_path: Path to the configuration file
            
        Returns:
            Configuration dictionary
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            logger.info(f"Configuration loaded from {file_path}")
            return config
            
        except Exception as e:
            logger.error(f"Failed to load configuration from {file_path}: {e}")
            raise ValidationError(f"Failed to load configuration: {e}")
    
    def validate_archinstall_config(self, config: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate generated archinstall configuration.
        
        Args:
            config: Archinstall configuration dictionary
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check required top-level keys
        if "config" not in config:
            errors.append("Missing 'config' section")
            return False, errors
        
        config_section = config["config"]
        
        # Check required configuration sections
        required_sections = [
            "disk_config",
            "user_config", 
            "locale_config",
            "bootloader"
        ]
        
        for section in required_sections:
            if section not in config_section:
                errors.append(f"Missing required section: {section}")
        
        # Validate disk configuration
        if "disk_config" in config_section:
            disk_config = config_section["disk_config"]
            if not disk_config:
                errors.append("Disk configuration is empty")
            else:
                for disk_path, disk_info in disk_config.items():
                    if "partitions" not in disk_info:
                        errors.append(f"Missing partitions for disk {disk_path}")
                    elif not disk_info["partitions"]:
                        errors.append(f"No partitions defined for disk {disk_path}")
        
        # Validate user configuration
        if "user_config" in config_section:
            user_config = config_section["user_config"]
            if not user_config:
                errors.append("User configuration is empty")
            else:
                for username, user_info in user_config.items():
                    if "!password" not in user_info:
                        errors.append(f"Missing password for user {username}")
        
        # Validate bootloader
        if "bootloader" in config_section:
            bootloader = config_section["bootloader"]
            if bootloader not in ["Grub", "systemd-bootctl"]:
                errors.append(f"Invalid bootloader: {bootloader}")
        
        return len(errors) == 0, errors