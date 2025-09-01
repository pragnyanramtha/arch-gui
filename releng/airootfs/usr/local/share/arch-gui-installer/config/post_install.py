"""
Post-installation configuration manager for copying configurations from ISO to installed system.

This module handles the chroot-based configuration copying system that transfers
Hyprland configurations, end_4 dotfiles, and sets up grub and display manager
after the base archinstall process completes.
"""

import os
import shutil
import subprocess
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from .models import GUIConfig, UserConfig


@dataclass
class PostInstallResult:
    """Result of post-installation configuration"""
    success: bool
    completed_tasks: List[str]
    failed_tasks: List[str]
    error_messages: List[str]


class PostInstallError(Exception):
    """Exception raised during post-installation configuration"""
    pass


class PostInstallationManager:
    """
    Manages post-installation configuration copying from ISO to installed system.
    
    This class handles:
    - Chroot environment setup and management
    - Hyprland configuration transfer
    - End_4 dotfiles copying with proper permissions
    - Grub and display manager setup automation
    """
    
    def __init__(self, target_root: str = "/mnt", iso_root: str = "/"):
        """
        Initialize post-installation manager.
        
        Args:
            target_root: Root directory of the installed system (default: /mnt)
            iso_root: Root directory of the ISO environment (default: /)
        """
        self.target_root = Path(target_root)
        self.iso_root = Path(iso_root)
        self.logger = logging.getLogger(__name__)
        
        # Configuration paths on ISO
        self.iso_hyprland_config = self.iso_root / "etc" / "skel" / ".config" / "hypr"
        self.iso_end4_dotfiles = self.iso_root / "etc" / "skel" / ".config"
        self.iso_wallpapers = self.iso_root / "usr" / "share" / "backgrounds" / "end4"
        
    def run_post_installation(self, config: GUIConfig) -> PostInstallResult:
        """
        Run complete post-installation configuration process.
        
        Args:
            config: GUI configuration data
            
        Returns:
            PostInstallResult with success status and task details
        """
        completed_tasks = []
        failed_tasks = []
        error_messages = []
        
        try:
            self.logger.info("Starting post-installation configuration")
            
            # Prepare chroot environment
            if self._prepare_chroot_environment():
                completed_tasks.append("chroot_environment_setup")
            else:
                failed_tasks.append("chroot_environment_setup")
                error_messages.append("Failed to prepare chroot environment")
            
            # Copy Hyprland configuration
            if self._copy_hyprland_config(config.user):
                completed_tasks.append("hyprland_config_copy")
            else:
                failed_tasks.append("hyprland_config_copy")
                error_messages.append("Failed to copy Hyprland configuration")
            
            # Copy end_4 dotfiles
            if self._copy_end4_dotfiles(config.user):
                completed_tasks.append("end4_dotfiles_copy")
            else:
                failed_tasks.append("end4_dotfiles_copy")
                error_messages.append("Failed to copy end_4 dotfiles")
            
            # Setup grub configuration
            if self._setup_grub_config(config):
                completed_tasks.append("grub_setup")
            else:
                failed_tasks.append("grub_setup")
                error_messages.append("Failed to setup grub configuration")
            
            # Setup display manager
            if self._setup_display_manager(config):
                completed_tasks.append("display_manager_setup")
            else:
                failed_tasks.append("display_manager_setup")
                error_messages.append("Failed to setup display manager")
            
            # Install additional dependencies
            if self._install_end4_dependencies():
                completed_tasks.append("end4_dependencies")
            else:
                failed_tasks.append("end4_dependencies")
                error_messages.append("Failed to install end_4 dependencies")
            
            # Set proper permissions
            if self._set_proper_permissions(config.user):
                completed_tasks.append("permissions_setup")
            else:
                failed_tasks.append("permissions_setup")
                error_messages.append("Failed to set proper permissions")
            
            # Cleanup chroot environment
            self._cleanup_chroot_environment()
            completed_tasks.append("chroot_cleanup")
            
            success = len(failed_tasks) == 0
            self.logger.info(f"Post-installation completed. Success: {success}")
            
            return PostInstallResult(
                success=success,
                completed_tasks=completed_tasks,
                failed_tasks=failed_tasks,
                error_messages=error_messages
            )
            
        except Exception as e:
            self.logger.error(f"Post-installation failed with exception: {e}")
            error_messages.append(str(e))
            return PostInstallResult(
                success=False,
                completed_tasks=completed_tasks,
                failed_tasks=failed_tasks + ["post_installation_exception"],
                error_messages=error_messages
            )
    
    def _prepare_chroot_environment(self) -> bool:
        """
        Prepare chroot environment for configuration copying.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Preparing chroot environment")
            
            # Mount necessary filesystems for chroot
            mount_points = [
                ("/proc", "proc"),
                ("/sys", "sysfs"),
                ("/dev", None),  # bind mount
                ("/dev/pts", "devpts"),
                ("/run", None)   # bind mount
            ]
            
            for source, fstype in mount_points:
                target = self.target_root / source.lstrip("/")
                target.mkdir(parents=True, exist_ok=True)
                
                if fstype:
                    # Mount filesystem
                    result = subprocess.run([
                        "mount", "-t", fstype, source, str(target)
                    ], capture_output=True, text=True)
                else:
                    # Bind mount
                    result = subprocess.run([
                        "mount", "--bind", source, str(target)
                    ], capture_output=True, text=True)
                
                if result.returncode != 0:
                    self.logger.warning(f"Failed to mount {source}: {result.stderr}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to prepare chroot environment: {e}")
            return False
    
    def _copy_hyprland_config(self, user_config: UserConfig) -> bool:
        """
        Copy Hyprland configuration from ISO to installed system.
        
        Args:
            user_config: User configuration data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Copying Hyprland configuration")
            
            # Target user home directory
            user_home = self.target_root / "home" / user_config.username
            target_hypr_dir = user_home / ".config" / "hypr"
            
            # Create target directory
            target_hypr_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy Hyprland configuration files
            if self.iso_hyprland_config.exists():
                shutil.copytree(
                    self.iso_hyprland_config,
                    target_hypr_dir,
                    dirs_exist_ok=True
                )
                self.logger.info("Hyprland configuration copied successfully")
                return True
            else:
                # Create basic Hyprland configuration if ISO config doesn't exist
                self._create_basic_hyprland_config(target_hypr_dir)
                self.logger.info("Created basic Hyprland configuration")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to copy Hyprland configuration: {e}")
            return False
    
    def _copy_end4_dotfiles(self, user_config: UserConfig) -> bool:
        """
        Copy end_4 dotfiles from ISO to installed system with proper permissions.
        
        Args:
            user_config: User configuration data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Copying end_4 dotfiles")
            
            # Target user home directory
            user_home = self.target_root / "home" / user_config.username
            target_config_dir = user_home / ".config"
            
            # Create target directory
            target_config_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy dotfiles from ISO
            if self.iso_end4_dotfiles.exists():
                # Copy all configuration directories
                for config_item in self.iso_end4_dotfiles.iterdir():
                    if config_item.is_dir():
                        target_item = target_config_dir / config_item.name
                        if target_item.exists():
                            shutil.rmtree(target_item)
                        shutil.copytree(config_item, target_item)
                        self.logger.debug(f"Copied {config_item.name} configuration")
                
                # Copy wallpapers if they exist
                if self.iso_wallpapers.exists():
                    target_wallpapers = user_home / "Pictures" / "Wallpapers"
                    target_wallpapers.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(
                        self.iso_wallpapers,
                        target_wallpapers,
                        dirs_exist_ok=True
                    )
                    self.logger.debug("Copied wallpapers")
                
                self.logger.info("End_4 dotfiles copied successfully")
                return True
            else:
                self.logger.warning("ISO end_4 dotfiles not found, creating minimal config")
                self._create_minimal_dotfiles(target_config_dir)
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to copy end_4 dotfiles: {e}")
            return False
    
    def _setup_grub_config(self, config: GUIConfig) -> bool:
        """
        Setup grub configuration for the installed system.
        
        Args:
            config: GUI configuration data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Setting up grub configuration")
            
            # Run grub-install and grub-mkconfig in chroot
            chroot_commands = [
                ["grub-install", "--target=x86_64-efi", "--efi-directory=/boot", "--bootloader-id=GRUB"],
                ["grub-mkconfig", "-o", "/boot/grub/grub.cfg"]
            ]
            
            for cmd in chroot_commands:
                result = subprocess.run([
                    "arch-chroot", str(self.target_root)
                ] + cmd, capture_output=True, text=True)
                
                if result.returncode != 0:
                    self.logger.error(f"Grub command failed: {' '.join(cmd)}")
                    self.logger.error(f"Error: {result.stderr}")
                    return False
            
            self.logger.info("Grub configuration completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to setup grub configuration: {e}")
            return False
    
    def _setup_display_manager(self, config: GUIConfig) -> bool:
        """
        Setup display manager (SDDM) configuration for Hyprland.
        
        Args:
            config: GUI configuration data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Setting up display manager")
            
            # Enable SDDM service
            result = subprocess.run([
                "arch-chroot", str(self.target_root),
                "systemctl", "enable", "sddm"
            ], capture_output=True, text=True)
            
            if result.returncode != 0:
                self.logger.error(f"Failed to enable SDDM: {result.stderr}")
                return False
            
            # Create SDDM configuration for Hyprland
            sddm_config_dir = self.target_root / "etc" / "sddm.conf.d"
            sddm_config_dir.mkdir(parents=True, exist_ok=True)
            
            sddm_config = sddm_config_dir / "hyprland.conf"
            sddm_config.write_text("""[General]
DisplayServer=wayland

[Wayland]
SessionDir=/usr/share/wayland-sessions
""")
            
            # Create Hyprland desktop entry
            wayland_sessions_dir = self.target_root / "usr" / "share" / "wayland-sessions"
            wayland_sessions_dir.mkdir(parents=True, exist_ok=True)
            
            hyprland_desktop = wayland_sessions_dir / "hyprland.desktop"
            hyprland_desktop.write_text("""[Desktop Entry]
Name=Hyprland
Comment=An intelligent dynamic tiling Wayland compositor
Exec=Hyprland
Type=Application
""")
            
            self.logger.info("Display manager setup completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to setup display manager: {e}")
            return False
    
    def _install_end4_dependencies(self) -> bool:
        """
        Install additional dependencies required for end_4 rice.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Installing end_4 dependencies")
            
            # List of packages required for end_4 rice
            end4_packages = [
                "waybar",
                "wofi",
                "kitty",
                "thunar",
                "firefox",
                "grim",
                "slurp",
                "wl-clipboard",
                "mako",
                "swaylock",
                "swayidle",
                "brightnessctl",
                "playerctl",
                "pavucontrol",
                "network-manager-applet",
                "blueman",
                "ttf-font-awesome",
                "ttf-jetbrains-mono",
                "noto-fonts",
                "noto-fonts-emoji"
            ]
            
            # Install packages using pacman in chroot
            result = subprocess.run([
                "arch-chroot", str(self.target_root),
                "pacman", "-S", "--noconfirm"
            ] + end4_packages, capture_output=True, text=True)
            
            if result.returncode != 0:
                self.logger.error(f"Failed to install end_4 dependencies: {result.stderr}")
                return False
            
            self.logger.info("End_4 dependencies installed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to install end_4 dependencies: {e}")
            return False
    
    def _set_proper_permissions(self, user_config: UserConfig) -> bool:
        """
        Set proper permissions for copied configuration files.
        
        Args:
            user_config: User configuration data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Setting proper permissions")
            
            # Get user UID and GID
            result = subprocess.run([
                "arch-chroot", str(self.target_root),
                "id", "-u", user_config.username
            ], capture_output=True, text=True)
            
            if result.returncode != 0:
                self.logger.error(f"Failed to get user UID: {result.stderr}")
                return False
            
            uid = result.stdout.strip()
            
            result = subprocess.run([
                "arch-chroot", str(self.target_root),
                "id", "-g", user_config.username
            ], capture_output=True, text=True)
            
            if result.returncode != 0:
                self.logger.error(f"Failed to get user GID: {result.stderr}")
                return False
            
            gid = result.stdout.strip()
            
            # Set ownership of user home directory
            user_home = f"/home/{user_config.username}"
            result = subprocess.run([
                "arch-chroot", str(self.target_root),
                "chown", "-R", f"{uid}:{gid}", user_home
            ], capture_output=True, text=True)
            
            if result.returncode != 0:
                self.logger.error(f"Failed to set ownership: {result.stderr}")
                return False
            
            # Set proper permissions for config files
            result = subprocess.run([
                "arch-chroot", str(self.target_root),
                "chmod", "-R", "755", f"{user_home}/.config"
            ], capture_output=True, text=True)
            
            if result.returncode != 0:
                self.logger.error(f"Failed to set permissions: {result.stderr}")
                return False
            
            self.logger.info("Permissions set successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to set proper permissions: {e}")
            return False
    
    def _cleanup_chroot_environment(self) -> None:
        """Clean up chroot environment by unmounting filesystems."""
        try:
            self.logger.info("Cleaning up chroot environment")
            
            # Unmount in reverse order
            mount_points = [
                "run",
                "dev/pts", 
                "dev",
                "sys",
                "proc"
            ]
            
            for mount_point in mount_points:
                target = self.target_root / mount_point
                if target.exists():
                    subprocess.run([
                        "umount", "-l", str(target)
                    ], capture_output=True)
            
        except Exception as e:
            self.logger.warning(f"Cleanup warning: {e}")
    
    def _create_basic_hyprland_config(self, target_dir: Path) -> None:
        """Create basic Hyprland configuration if ISO config is missing."""
        hyprland_conf = target_dir / "hyprland.conf"
        hyprland_conf.write_text("""# Basic Hyprland configuration
# Generated by arch-gui-installer

# Monitor configuration
monitor=,preferred,auto,auto

# Input configuration
input {
    kb_layout = us
    follow_mouse = 1
    touchpad {
        natural_scroll = no
    }
    sensitivity = 0
}

# General configuration
general {
    gaps_in = 5
    gaps_out = 20
    border_size = 2
    col.active_border = rgba(33ccffee) rgba(00ff99ee) 45deg
    col.inactive_border = rgba(595959aa)
    layout = dwindle
}

# Decoration
decoration {
    rounding = 10
    blur {
        enabled = true
        size = 3
        passes = 1
    }
    drop_shadow = yes
    shadow_range = 4
    shadow_render_power = 3
    col.shadow = rgba(1a1a1aee)
}

# Animations
animations {
    enabled = yes
    bezier = myBezier, 0.05, 0.9, 0.1, 1.05
    animation = windows, 1, 7, myBezier
    animation = windowsOut, 1, 7, default, popin 80%
    animation = border, 1, 10, default
    animation = borderangle, 1, 8, default
    animation = fade, 1, 7, default
    animation = workspaces, 1, 6, default
}

# Layout
dwindle {
    pseudotile = yes
    preserve_split = yes
}

# Window rules
windowrule = float, ^(kitty)$

# Key bindings
$mainMod = SUPER

bind = $mainMod, Q, exec, kitty
bind = $mainMod, C, killactive,
bind = $mainMod, M, exit,
bind = $mainMod, E, exec, thunar
bind = $mainMod, V, togglefloating,
bind = $mainMod, R, exec, wofi --show drun
bind = $mainMod, P, pseudo,
bind = $mainMod, J, togglesplit,

# Move focus
bind = $mainMod, left, movefocus, l
bind = $mainMod, right, movefocus, r
bind = $mainMod, up, movefocus, u
bind = $mainMod, down, movefocus, d

# Switch workspaces
bind = $mainMod, 1, workspace, 1
bind = $mainMod, 2, workspace, 2
bind = $mainMod, 3, workspace, 3
bind = $mainMod, 4, workspace, 4
bind = $mainMod, 5, workspace, 5

# Move active window to workspace
bind = $mainMod SHIFT, 1, movetoworkspace, 1
bind = $mainMod SHIFT, 2, movetoworkspace, 2
bind = $mainMod SHIFT, 3, movetoworkspace, 3
bind = $mainMod SHIFT, 4, movetoworkspace, 4
bind = $mainMod SHIFT, 5, movetoworkspace, 5

# Autostart
exec-once = waybar
exec-once = mako
""")
    
    def _create_minimal_dotfiles(self, target_dir: Path) -> None:
        """Create minimal dotfiles configuration if ISO dotfiles are missing."""
        # Create basic waybar config
        waybar_dir = target_dir / "waybar"
        waybar_dir.mkdir(exist_ok=True)
        
        waybar_config = waybar_dir / "config"
        waybar_config.write_text("""{
    "layer": "top",
    "position": "top",
    "height": 30,
    "modules-left": ["hyprland/workspaces"],
    "modules-center": ["clock"],
    "modules-right": ["network", "battery", "pulseaudio"],
    
    "hyprland/workspaces": {
        "disable-scroll": true,
        "all-outputs": true,
        "format": "{icon}",
        "format-icons": {
            "1": "1",
            "2": "2", 
            "3": "3",
            "4": "4",
            "5": "5"
        }
    },
    
    "clock": {
        "format": "{:%Y-%m-%d %H:%M}"
    },
    
    "network": {
        "format-wifi": "{essid} ({signalStrength}%)",
        "format-ethernet": "Connected",
        "format-disconnected": "Disconnected"
    },
    
    "battery": {
        "format": "{capacity}% {icon}",
        "format-icons": ["", "", "", "", ""]
    },
    
    "pulseaudio": {
        "format": "{volume}% {icon}",
        "format-muted": "Muted",
        "format-icons": {
            "default": ["", "", ""]
        }
    }
}""")
        
        waybar_style = waybar_dir / "style.css"
        waybar_style.write_text("""* {
    font-family: "JetBrains Mono", monospace;
    font-size: 13px;
}

window#waybar {
    background-color: rgba(43, 48, 59, 0.8);
    border-bottom: 3px solid rgba(100, 114, 125, 0.5);
    color: #ffffff;
}

#workspaces button {
    padding: 0 5px;
    background-color: transparent;
    color: #ffffff;
    border: none;
    border-radius: 0;
}

#workspaces button:hover {
    background: rgba(0, 0, 0, 0.2);
}

#workspaces button.active {
    background-color: #64727D;
}

#clock, #network, #battery, #pulseaudio {
    padding: 0 10px;
    color: #ffffff;
}
""")
        
        # Create basic kitty config
        kitty_dir = target_dir / "kitty"
        kitty_dir.mkdir(exist_ok=True)
        
        kitty_config = kitty_dir / "kitty.conf"
        kitty_config.write_text("""# Basic kitty configuration
font_family JetBrains Mono
font_size 12.0

# Colors
background #1e1e1e
foreground #ffffff
cursor #ffffff

# Window
window_padding_width 10
""")