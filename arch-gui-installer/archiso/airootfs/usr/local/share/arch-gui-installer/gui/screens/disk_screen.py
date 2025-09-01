"""
Disk selection screen with auto-partitioning options
"""

import gi
import logging
import subprocess
from typing import Dict, Any, List, Tuple

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib
from .base_screen import BaseScreen

logger = logging.getLogger(__name__)

class DiskScreen(BaseScreen):
    """Disk selection screen with automatic partitioning options"""
    
    def __init__(self, screen_manager, config_data: Dict[str, Any]):
        super().__init__(screen_manager, config_data)
        self.available_disks: List[Dict[str, str]] = []
        self.selected_disk: str = ""
        self.partition_scheme: str = "auto"
        self.filesystem: str = "ext4"
        self.enable_encryption: bool = False
        
    def get_screen_id(self) -> str:
        return "disk"
    
    def create_content(self) -> Gtk.Widget:
        """Create the disk selection screen content"""
        # Main container
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main_box.set_spacing(20)
        main_box.set_margin_start(40)
        main_box.set_margin_end(40)
        main_box.set_margin_top(40)
        main_box.set_margin_bottom(40)
        
        # Title
        title_label = Gtk.Label()
        title_label.set_markup("<span size='xx-large' weight='bold'>Disk Selection</span>")
        title_label.add_css_class("installer-title")
        title_label.set_halign(Gtk.Align.CENTER)
        main_box.append(title_label)
        
        # Subtitle
        subtitle_label = Gtk.Label()
        subtitle_label.set_markup("<span size='large'>Choose installation disk and partitioning options</span>")
        subtitle_label.add_css_class("installer-subtitle")
        subtitle_label.set_halign(Gtk.Align.CENTER)
        main_box.append(subtitle_label)
        
        # Content area with scrolling
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        
        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content_box.set_spacing(20)
        scrolled.set_child(content_box)
        
        # Disk selection card
        disk_card = self.create_disk_selection_card()
        content_box.append(disk_card)
        
        # Partitioning options card
        partition_card = self.create_partitioning_card()
        content_box.append(partition_card)
        
        # Filesystem options card
        filesystem_card = self.create_filesystem_card()
        content_box.append(filesystem_card)
        
        main_box.append(scrolled)
        
        # Navigation buttons
        nav_buttons = self.create_navigation_buttons(
            next_callback=self.on_next_clicked
        )
        main_box.append(nav_buttons)
        
        # Start disk detection
        GLib.idle_add(self.detect_disks)
        
        return main_box
    
    def create_disk_selection_card(self) -> Gtk.Widget:
        """Create disk selection card"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Card title
        title = Gtk.Label()
        title.set_markup("<span weight='bold' size='large'>Available Disks</span>")
        title.set_halign(Gtk.Align.START)
        card.append(title)
        
        # Disk list container
        self.disk_list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.disk_list_box.set_spacing(8)
        card.append(self.disk_list_box)
        
        # Detection status
        self.disk_status = Gtk.Label()
        self.disk_status.set_text("Detecting available disks...")
        self.disk_status.set_halign(Gtk.Align.START)
        card.append(self.disk_status)
        
        return card
    
    def create_partitioning_card(self) -> Gtk.Widget:
        """Create partitioning options card"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Card title
        title = Gtk.Label()
        title.set_markup("<span weight='bold' size='large'>Partitioning Scheme</span>")
        title.set_halign(Gtk.Align.START)
        card.append(title)
        
        # Radio button group for partitioning
        self.partition_group = None
        
        # Auto partitioning (recommended)
        auto_radio = Gtk.CheckButton()
        auto_radio.set_label("Automatic partitioning (Recommended)")
        auto_radio.set_active(True)
        auto_radio.connect("toggled", self.on_partition_scheme_changed, "auto")
        self.partition_group = auto_radio
        card.append(auto_radio)
        
        # Auto description
        auto_desc = Gtk.Label()
        auto_desc.set_markup("<span size='small' style='italic'>Creates EFI, root, and swap partitions automatically</span>")
        auto_desc.set_halign(Gtk.Align.START)
        auto_desc.set_margin_start(25)
        card.append(auto_desc)
        
        # Manual partitioning (advanced)
        manual_radio = Gtk.CheckButton()
        manual_radio.set_label("Manual partitioning (Advanced)")
        manual_radio.set_group(self.partition_group)
        manual_radio.connect("toggled", self.on_partition_scheme_changed, "manual")
        card.append(manual_radio)
        
        # Manual description
        manual_desc = Gtk.Label()
        manual_desc.set_markup("<span size='small' style='italic'>Configure partitions manually (not implemented in this version)</span>")
        manual_desc.set_halign(Gtk.Align.START)
        manual_desc.set_margin_start(25)
        card.append(manual_desc)
        
        return card
    
    def create_filesystem_card(self) -> Gtk.Widget:
        """Create filesystem options card"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Card title
        title = Gtk.Label()
        title.set_markup("<span weight='bold' size='large'>Filesystem Options</span>")
        title.set_halign(Gtk.Align.START)
        card.append(title)
        
        # Filesystem selection
        fs_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        fs_box.set_spacing(10)
        
        fs_label = Gtk.Label()
        fs_label.set_text("Filesystem:")
        fs_label.set_halign(Gtk.Align.START)
        
        self.filesystem_combo = Gtk.ComboBoxText()
        self.filesystem_combo.append("ext4", "ext4 (Recommended)")
        self.filesystem_combo.append("btrfs", "Btrfs (Advanced)")
        self.filesystem_combo.set_active_id("ext4")
        self.filesystem_combo.connect("changed", self.on_filesystem_changed)
        
        fs_box.append(fs_label)
        fs_box.append(self.filesystem_combo)
        card.append(fs_box)
        
        # Encryption option
        self.encryption_check = Gtk.CheckButton()
        self.encryption_check.set_label("Enable disk encryption (LUKS)")
        self.encryption_check.connect("toggled", self.on_encryption_toggled)
        card.append(self.encryption_check)
        
        # Encryption warning
        encryption_warning = Gtk.Label()
        encryption_warning.set_markup("<span size='small' color='#f9e2af'>⚠ Encryption will require a password at boot time</span>")
        encryption_warning.set_halign(Gtk.Align.START)
        encryption_warning.set_margin_start(25)
        card.append(encryption_warning)
        
        return card
    
    def detect_disks(self) -> bool:
        """Detect available disks"""
        try:
            # Use lsblk to get disk information
            result = subprocess.run(
                ["lsblk", "-d", "-n", "-o", "NAME,SIZE,TYPE,MODEL"],
                capture_output=True,
                text=True,
                check=True
            )
            
            self.available_disks = []
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 3 and parts[2] == 'disk':
                        disk_info = {
                            'name': parts[0],
                            'size': parts[1],
                            'model': ' '.join(parts[3:]) if len(parts) > 3 else 'Unknown'
                        }
                        self.available_disks.append(disk_info)
            
            # Update UI
            GLib.idle_add(self.update_disk_list)
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to detect disks: {e}")
            GLib.idle_add(self.show_disk_detection_error)
        
        return False  # Don't repeat
    
    def update_disk_list(self):
        """Update the disk list display"""
        # Clear existing list
        child = self.disk_list_box.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.disk_list_box.remove(child)
            child = next_child
        
        if not self.available_disks:
            no_disks_label = Gtk.Label()
            no_disks_label.set_markup("<span color='#f38ba8'>No suitable disks found</span>")
            no_disks_label.set_halign(Gtk.Align.START)
            self.disk_list_box.append(no_disks_label)
            self.disk_status.set_markup("<span color='#f38ba8'>⚠ No disks detected</span>")
            return
        
        # Create radio button group for disk selection
        disk_group = None
        
        for i, disk in enumerate(self.available_disks):
            disk_radio = Gtk.CheckButton()
            disk_radio.set_label(f"/dev/{disk['name']} - {disk['size']} ({disk['model']})")
            
            if disk_group is None:
                disk_group = disk_radio
                disk_radio.set_active(True)
                self.selected_disk = disk['name']
            else:
                disk_radio.set_group(disk_group)
            
            disk_radio.connect("toggled", self.on_disk_selected, disk['name'])
            self.disk_list_box.append(disk_radio)
        
        self.disk_status.set_markup("<span color='#a6e3a1'>✓ Disks detected successfully</span>")
    
    def show_disk_detection_error(self):
        """Show disk detection error"""
        self.disk_status.set_markup("<span color='#f38ba8'>⚠ Failed to detect disks</span>")
    
    def on_disk_selected(self, radio_button, disk_name):
        """Handle disk selection"""
        if radio_button.get_active():
            self.selected_disk = disk_name
            logger.info(f"Selected disk: {disk_name}")
    
    def on_partition_scheme_changed(self, radio_button, scheme):
        """Handle partition scheme change"""
        if radio_button.get_active():
            self.partition_scheme = scheme
            logger.info(f"Selected partition scheme: {scheme}")
    
    def on_filesystem_changed(self, combo_box):
        """Handle filesystem selection change"""
        self.filesystem = combo_box.get_active_id()
        logger.info(f"Selected filesystem: {self.filesystem}")
    
    def on_encryption_toggled(self, check_button):
        """Handle encryption toggle"""
        self.enable_encryption = check_button.get_active()
        logger.info(f"Encryption enabled: {self.enable_encryption}")
    
    def validate_input(self) -> Tuple[bool, str]:
        """Validate disk selection input"""
        if not self.selected_disk:
            return False, "Please select a disk for installation."
        
        if self.partition_scheme == "manual":
            return False, "Manual partitioning is not yet implemented. Please use automatic partitioning."
        
        return True, ""
    
    def on_next_clicked(self, button):
        """Handle next button click"""
        is_valid, error_msg = self.validate_input()
        if not is_valid:
            self.show_error_dialog(error_msg)
            return
        
        # Store disk configuration
        disk_config = {
            'selected_disk': self.selected_disk,
            'partition_scheme': self.partition_scheme,
            'filesystem': self.filesystem,
            'enable_encryption': self.enable_encryption
        }
        
        self.screen_manager.update_config("disk_config", disk_config)
        
        # Show confirmation dialog
        self.show_disk_confirmation()
    
    def show_disk_confirmation(self):
        """Show disk selection confirmation dialog"""
        selected_disk_info = next(
            (disk for disk in self.available_disks if disk['name'] == self.selected_disk),
            None
        )
        
        if not selected_disk_info:
            self.show_error_dialog("Selected disk information not found.")
            return
        
        message = f"""You have selected:

Disk: /dev/{selected_disk_info['name']} ({selected_disk_info['size']})
Model: {selected_disk_info['model']}
Partitioning: {self.partition_scheme.title()}
Filesystem: {self.filesystem.upper()}
Encryption: {'Enabled' if self.enable_encryption else 'Disabled'}

⚠ WARNING: All data on this disk will be permanently erased!

Are you sure you want to continue?"""
        
        dialog = Adw.MessageDialog(
            transient_for=self.screen_manager.window,
            heading="Confirm Disk Selection",
            body=message
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("continue", "Continue")
        dialog.set_response_appearance("continue", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        
        dialog.connect("response", self.on_confirmation_response)
        dialog.present()
    
    def on_confirmation_response(self, dialog, response):
        """Handle confirmation dialog response"""
        if response == "continue":
            # Proceed to next screen (user account setup)
            self.screen_manager.go_next()
    
    def on_screen_shown(self):
        """Called when screen is shown"""
        super().on_screen_shown()
        
        # Re-detect disks if needed
        if not self.available_disks:
            GLib.idle_add(self.detect_disks)