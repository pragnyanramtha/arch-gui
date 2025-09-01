"""
Welcome screen with hardware detection display
"""

import gi
import logging
from typing import Dict, Any

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib
from .base_screen import BaseScreen
from hardware.detector import HardwareDetector

logger = logging.getLogger(__name__)

class WelcomeScreen(BaseScreen):
    """Welcome screen that displays hardware detection information"""
    
    def __init__(self, screen_manager, config_data: Dict[str, Any]):
        super().__init__(screen_manager, config_data)
        self.hardware_detector = HardwareDetector()
        self.hardware_info = None
        
    def get_screen_id(self) -> str:
        return "welcome"
    
    def create_content(self) -> Gtk.Widget:
        """Create the welcome screen content"""
        # Main container
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main_box.set_halign(Gtk.Align.CENTER)
        main_box.set_valign(Gtk.Align.CENTER)
        main_box.set_spacing(20)
        main_box.set_margin_start(40)
        main_box.set_margin_end(40)
        main_box.set_margin_top(40)
        main_box.set_margin_bottom(40)
        
        # Welcome title
        title_label = Gtk.Label()
        title_label.set_markup("<span size='xx-large' weight='bold'>Welcome to Arch Linux GUI Installer</span>")
        title_label.add_css_class("installer-title")
        title_label.set_halign(Gtk.Align.CENTER)
        main_box.append(title_label)
        
        # Subtitle
        subtitle_label = Gtk.Label()
        subtitle_label.set_markup("<span size='large'>Automated installation with end_4 rice configuration</span>")
        subtitle_label.add_css_class("installer-subtitle")
        subtitle_label.set_halign(Gtk.Align.CENTER)
        main_box.append(subtitle_label)
        
        # Hardware detection card
        hardware_card = self.create_hardware_card()
        main_box.append(hardware_card)
        
        # Information card
        info_card = self.create_info_card()
        main_box.append(info_card)
        
        # Navigation buttons
        nav_buttons = self.create_navigation_buttons(
            show_back=False,
            next_label="Continue",
            next_callback=self.on_continue_clicked
        )
        main_box.append(nav_buttons)
        
        return main_box
    
    def create_hardware_card(self) -> Gtk.Widget:
        """Create hardware detection display card"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Card title
        title = Gtk.Label()
        title.set_markup("<span weight='bold' size='large'>Hardware Detection</span>")
        title.set_halign(Gtk.Align.START)
        card.append(title)
        
        # Hardware info container
        self.hardware_info_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.hardware_info_box.set_spacing(8)
        card.append(self.hardware_info_box)
        
        # Detection status
        self.detection_status = Gtk.Label()
        self.detection_status.set_text("Detecting hardware...")
        self.detection_status.set_halign(Gtk.Align.START)
        card.append(self.detection_status)
        
        # Start hardware detection
        GLib.idle_add(self.detect_hardware)
        
        return card
    
    def create_info_card(self) -> Gtk.Widget:
        """Create information card about the installer"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Card title
        title = Gtk.Label()
        title.set_markup("<span weight='bold' size='large'>Installation Features</span>")
        title.set_halign(Gtk.Align.START)
        card.append(title)
        
        # Feature list
        features = [
            "🚀 Automated Arch Linux installation",
            "🎨 Pre-configured Hyprland with end_4 rice",
            "⚡ Optimized for your hardware",
            "🔧 Minimal configuration required",
            "📦 All dependencies included"
        ]
        
        for feature in features:
            feature_label = Gtk.Label()
            feature_label.set_text(feature)
            feature_label.set_halign(Gtk.Align.START)
            feature_label.set_margin_start(10)
            card.append(feature_label)
        
        return card
    
    def detect_hardware(self) -> bool:
        """Detect hardware and update display"""
        try:
            # Perform hardware detection
            hardware_info_obj = self.hardware_detector.get_hardware_info()
            
            # Convert to dictionary format for display
            self.hardware_info = {
                'storage_speed': hardware_info_obj.storage_speed.value,
                'memory_gb': hardware_info_obj.memory_gb,
                'cpu_cores': hardware_info_obj.cpu_cores,
                'display_manager': hardware_info_obj.recommended_display_manager.value,
                'boot_device': hardware_info_obj.boot_device or 'Unknown'
            }
            
            # Clear existing info
            child = self.hardware_info_box.get_first_child()
            while child:
                next_child = child.get_next_sibling()
                self.hardware_info_box.remove(child)
                child = next_child
            
            # Display hardware information
            self.display_hardware_info()
            
            # Update status
            self.detection_status.set_markup("<span color='#a6e3a1'>✓ Hardware detection complete</span>")
            
            # Store hardware info in config
            self.screen_manager.update_config("hardware_info", self.hardware_info)
            
        except Exception as e:
            logger.error(f"Hardware detection failed: {e}")
            self.detection_status.set_markup("<span color='#f38ba8'>⚠ Hardware detection failed</span>")
            
            # Create fallback hardware info
            self.hardware_info = {
                'storage_speed': 'Unknown',
                'memory_gb': 'Unknown',
                'cpu_cores': 'Unknown',
                'display_manager': 'sway',
                'boot_device': 'Unknown'
            }
        
        return False  # Don't repeat
    
    def display_hardware_info(self):
        """Display detected hardware information"""
        if not self.hardware_info:
            return
        
        # Create hardware info display
        info_items = [
            ("Storage Speed", f"USB {self.hardware_info.get('storage_speed', 'Unknown')}"),
            ("Memory", f"{self.hardware_info.get('memory_gb', 'Unknown')} GB"),
            ("CPU Cores", str(self.hardware_info.get('cpu_cores', 'Unknown'))),
            ("Boot Device", self.hardware_info.get('boot_device', 'Unknown')),
            ("Display Manager", self.hardware_info.get('display_manager', 'sway')),
        ]
        
        for label, value in info_items:
            item_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
            item_box.set_spacing(10)
            
            label_widget = Gtk.Label()
            label_widget.set_markup(f"<span weight='bold'>{label}:</span>")
            label_widget.set_halign(Gtk.Align.START)
            label_widget.set_size_request(150, -1)
            
            value_widget = Gtk.Label()
            value_widget.set_text(str(value))
            value_widget.set_halign(Gtk.Align.START)
            value_widget.add_css_class("hardware-info")
            
            item_box.append(label_widget)
            item_box.append(value_widget)
            
            self.hardware_info_box.append(item_box)
    
    def on_continue_clicked(self, button):
        """Handle continue button click"""
        if not self.hardware_info:
            self.show_error_dialog("Please wait for hardware detection to complete.")
            return
        
        # Proceed to next screen
        self.screen_manager.show_screen("disk")
    
    def on_screen_shown(self):
        """Called when screen is shown"""
        super().on_screen_shown()
        
        # Re-detect hardware if needed
        if not self.hardware_info:
            GLib.idle_add(self.detect_hardware)