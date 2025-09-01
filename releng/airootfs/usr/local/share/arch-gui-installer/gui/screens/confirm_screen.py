"""
Installation confirmation screen for the Arch GUI Installer.

Shows a summary of all configuration choices and allows user to confirm before installation.
"""

import gi
import logging
from typing import Dict, Any
import json

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw

from .base_screen import BaseScreen

logger = logging.getLogger(__name__)


class ConfirmScreen(BaseScreen):
    """Installation confirmation screen - shows summary before installation"""
    
    def __init__(self, screen_manager, config_data: Dict[str, Any]):
        super().__init__(screen_manager, config_data)
        
    def get_screen_id(self) -> str:
        return "confirm"
    
    def create_content(self) -> Gtk.Widget:
        """Create the confirmation interface"""
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main_box.set_spacing(20)
        main_box.set_margin_top(40)
        main_box.set_margin_bottom(40)
        main_box.set_margin_start(40)
        main_box.set_margin_end(40)
        
        # Title
        title = Gtk.Label(label="Confirm Installation")
        title.add_css_class("installer-title")
        main_box.append(title)
        
        # Subtitle
        subtitle = Gtk.Label(label="Please review your configuration before starting the installation")
        subtitle.add_css_class("installer-subtitle")
        subtitle.set_wrap(True)
        main_box.append(subtitle)
        
        # Create scrolled window for content
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        
        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content_box.set_spacing(20)
        scrolled.set_child(content_box)
        
        # Configuration summary sections
        network_card = self.create_network_summary()
        content_box.append(network_card)
        
        hardware_card = self.create_hardware_summary()
        content_box.append(hardware_card)
        
        disk_card = self.create_disk_summary()
        content_box.append(disk_card)
        
        user_card = self.create_user_summary()
        content_box.append(user_card)
        
        installation_card = self.create_installation_summary()
        content_box.append(installation_card)
        
        main_box.append(scrolled)
        
        # Warning message
        warning_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        warning_box.set_spacing(12)
        warning_box.add_css_class("installer-card")
        warning_box.add_css_class("warning")
        
        warning_icon = Gtk.Image.new_from_icon_name("dialog-warning-symbolic")
        warning_icon.set_icon_size(Gtk.IconSize.LARGE)
        warning_box.append(warning_icon)
        
        warning_label = Gtk.Label(
            label="⚠️ This will erase all data on the selected disk and install Arch Linux. "
                  "Make sure you have backed up any important data before proceeding."
        )
        warning_label.set_wrap(True)
        warning_label.set_hexpand(True)
        warning_box.append(warning_label)
        
        main_box.append(warning_box)
        
        # Navigation buttons
        nav_buttons = self.create_navigation_buttons(
            next_label="Start Installation",
            next_callback=self.on_start_installation
        )
        
        main_box.append(nav_buttons)
        
        return main_box
    
    def create_network_summary(self) -> Gtk.Widget:
        """Create network configuration summary"""
        card = Adw.PreferencesGroup()
        card.set_title("Network Configuration")
        
        network_connected = self.config_data.get("network_connected", False)
        network_skipped = self.config_data.get("network_skipped", False)
        
        if network_skipped:
            status_row = Adw.ActionRow()
            status_row.set_title("Network Setup")
            status_row.set_subtitle("Skipped - Installation will proceed without network")
            
            status_icon = Gtk.Image.new_from_icon_name("network-offline-symbolic")
            status_row.add_prefix(status_icon)
            
        elif network_connected:
            network_type = self.config_data.get("network_type", "unknown")
            
            status_row = Adw.ActionRow()
            status_row.set_title("Network Connection")
            
            if network_type == "wifi":
                ssid = self.config_data.get("network_ssid", "Unknown")
                status_row.set_subtitle(f"WiFi: {ssid}")
                status_icon = Gtk.Image.new_from_icon_name("network-wireless-symbolic")
            else:
                status_row.set_subtitle("Ethernet connection")
                status_icon = Gtk.Image.new_from_icon_name("network-wired-symbolic")
            
            status_row.add_prefix(status_icon)
            
            # Internet connectivity status
            internet_connected = self.config_data.get("internet_connected", False)
            if internet_connected:
                internet_icon = Gtk.Image.new_from_icon_name("emblem-ok-symbolic")
                internet_icon.add_css_class("success")
            else:
                internet_icon = Gtk.Image.new_from_icon_name("dialog-warning-symbolic")
                internet_icon.add_css_class("warning")
            
            status_row.add_suffix(internet_icon)
            
        else:
            status_row = Adw.ActionRow()
            status_row.set_title("Network Setup")
            status_row.set_subtitle("No network connection configured")
            
            status_icon = Gtk.Image.new_from_icon_name("network-offline-symbolic")
            status_row.add_prefix(status_icon)
        
        card.add(status_row)
        return card
    
    def create_hardware_summary(self) -> Gtk.Widget:
        """Create hardware detection summary"""
        card = Adw.PreferencesGroup()
        card.set_title("Hardware Information")
        
        # Storage speed
        storage_speed = self.config_data.get("storage_speed", "Unknown")
        storage_row = Adw.ActionRow()
        storage_row.set_title("Storage Interface")
        storage_row.set_subtitle(f"Detected: {storage_speed}")
        
        storage_icon = Gtk.Image.new_from_icon_name("drive-harddisk-symbolic")
        storage_row.add_prefix(storage_icon)
        
        card.add(storage_row)
        
        # Display manager selection
        display_manager = self.config_data.get("display_manager", "sway")
        dm_row = Adw.ActionRow()
        dm_row.set_title("Display Manager")
        dm_row.set_subtitle(f"Using: {display_manager} (optimized for your hardware)")
        
        dm_icon = Gtk.Image.new_from_icon_name("video-display-symbolic")
        dm_row.add_prefix(dm_icon)
        
        card.add(dm_row)
        
        return card
    
    def create_disk_summary(self) -> Gtk.Widget:
        """Create disk configuration summary"""
        card = Adw.PreferencesGroup()
        card.set_title("Disk Configuration")
        
        selected_disk = self.config_data.get("selected_disk", "Not selected")
        partition_scheme = self.config_data.get("partition_scheme", "auto")
        filesystem = self.config_data.get("filesystem", "ext4")
        
        # Selected disk
        disk_row = Adw.ActionRow()
        disk_row.set_title("Target Disk")
        disk_row.set_subtitle(selected_disk)
        
        disk_icon = Gtk.Image.new_from_icon_name("drive-harddisk-symbolic")
        disk_row.add_prefix(disk_icon)
        
        card.add(disk_row)
        
        # Partition scheme
        partition_row = Adw.ActionRow()
        partition_row.set_title("Partitioning")
        partition_row.set_subtitle(f"Scheme: {partition_scheme.title()}")
        
        partition_icon = Gtk.Image.new_from_icon_name("drive-multidisk-symbolic")
        partition_row.add_prefix(partition_icon)
        
        card.add(partition_row)
        
        # Filesystem
        fs_row = Adw.ActionRow()
        fs_row.set_title("Filesystem")
        fs_row.set_subtitle(filesystem.upper())
        
        fs_icon = Gtk.Image.new_from_icon_name("folder-symbolic")
        fs_row.add_prefix(fs_icon)
        
        card.add(fs_row)
        
        return card
    
    def create_user_summary(self) -> Gtk.Widget:
        """Create user account summary"""
        card = Adw.PreferencesGroup()
        card.set_title("User Account")
        
        username = self.config_data.get("username", "Not configured")
        is_admin = self.config_data.get("user_is_admin", True)
        
        # Username
        user_row = Adw.ActionRow()
        user_row.set_title("Username")
        user_row.set_subtitle(username)
        
        user_icon = Gtk.Image.new_from_icon_name("avatar-default-symbolic")
        user_row.add_prefix(user_icon)
        
        card.add(user_row)
        
        # Admin privileges
        admin_row = Adw.ActionRow()
        admin_row.set_title("Administrator Privileges")
        admin_row.set_subtitle("Enabled (sudo access)" if is_admin else "Disabled")
        
        admin_icon = Gtk.Image.new_from_icon_name("security-high-symbolic" if is_admin else "security-low-symbolic")
        admin_row.add_prefix(admin_icon)
        
        card.add(admin_row)
        
        return card
    
    def create_installation_summary(self) -> Gtk.Widget:
        """Create installation configuration summary"""
        card = Adw.PreferencesGroup()
        card.set_title("Installation Configuration")
        
        # Desktop environment
        desktop_row = Adw.ActionRow()
        desktop_row.set_title("Desktop Environment")
        desktop_row.set_subtitle("Hyprland with end_4 rice configuration")
        
        desktop_icon = Gtk.Image.new_from_icon_name("preferences-desktop-wallpaper-symbolic")
        desktop_row.add_prefix(desktop_icon)
        
        card.add(desktop_row)
        
        # Bootloader
        bootloader_row = Adw.ActionRow()
        bootloader_row.set_title("Bootloader")
        bootloader_row.set_subtitle("GRUB (automatically configured)")
        
        bootloader_icon = Gtk.Image.new_from_icon_name("applications-system-symbolic")
        bootloader_row.add_prefix(bootloader_icon)
        
        card.add(bootloader_row)
        
        # Additional packages
        packages_row = Adw.ActionRow()
        packages_row.set_title("Additional Software")
        packages_row.set_subtitle("Development tools, multimedia codecs, and end_4 dependencies")
        
        packages_icon = Gtk.Image.new_from_icon_name("package-x-generic-symbolic")
        packages_row.add_prefix(packages_icon)
        
        card.add(packages_row)
        
        return card
    
    def on_start_installation(self, button):
        """Handle start installation button click"""
        # Validate all configuration before proceeding
        is_valid, error_msg = self.validate_complete_config()
        
        if not is_valid:
            self.show_error_dialog(f"Configuration incomplete: {error_msg}")
            return
        
        # Show final confirmation dialog
        dialog = Adw.MessageDialog(
            transient_for=self.screen_manager.window,
            heading="Final Confirmation",
            body="Are you absolutely sure you want to start the installation? This action cannot be undone."
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("install", "Yes, Start Installation")
        dialog.set_response_appearance("install", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect("response", self.on_final_confirmation)
        dialog.present()
    
    def on_final_confirmation(self, dialog, response):
        """Handle final confirmation dialog response"""
        if response == "install":
            # Generate archinstall configuration
            try:
                self.generate_archinstall_config()
                # Proceed to installation screen
                self.screen_manager.show_screen("progress")
            except Exception as e:
                logger.error(f"Failed to generate installation config: {e}")
                self.show_error_dialog(f"Failed to prepare installation: {e}")
    
    def validate_complete_config(self) -> tuple[bool, str]:
        """Validate that all required configuration is present"""
        required_fields = {
            "selected_disk": "Disk selection",
            "username": "User account",
            "user_password_hash": "User password"
        }
        
        for field, description in required_fields.items():
            if not self.config_data.get(field):
                return False, f"{description} is required"
        
        return True, ""
    
    def generate_archinstall_config(self):
        """Generate archinstall configuration from GUI data"""
        try:
            from ...config.generator import ConfigGenerator
            
            generator = ConfigGenerator()
            config = generator.generate_archinstall_config(self.config_data)
            
            # Store generated config
            self.config_data["archinstall_config"] = config
            
            # Save config to file for archinstall
            config_path = "/tmp/archinstall_config.json"
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2)
            
            self.config_data["archinstall_config_path"] = config_path
            
            logger.info("Generated archinstall configuration successfully")
            
        except Exception as e:
            logger.error(f"Failed to generate archinstall config: {e}")
            raise
    
    def validate_input(self) -> tuple[bool, str]:
        """Validate confirmation screen input"""
        return self.validate_complete_config()