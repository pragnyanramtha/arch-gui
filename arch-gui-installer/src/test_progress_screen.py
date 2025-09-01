#!/usr/bin/env python3
"""
Test script for the progress screen functionality
"""

import gi
import sys
import logging
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib
from gui.screens.progress_screen import ProgressScreen, InstallationStatus

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestProgressApp(Adw.Application):
    """Test application for progress screen"""
    
    def __init__(self):
        super().__init__(application_id="org.test.progress-screen")
        self.window = None
        self.progress_screen = None
        
    def do_activate(self):
        """Create and show test window"""
        self.window = Adw.ApplicationWindow(application=self)
        self.window.set_title("Progress Screen Test")
        self.window.set_default_size(1024, 768)
        
        # Create mock screen manager
        class MockScreenManager:
            def __init__(self, window):
                self.window = window
                
            def update_config(self, key, value):
                logger.info(f"Config update: {key} = {value}")
                
            def go_back(self):
                logger.info("Go back requested")
        
        # Create mock config data
        config_data = {
            'hardware_info': {
                'storage_speed': 'USB3',
                'memory_gb': 8,
                'cpu_cores': 4,
                'graphics': {
                    'type': 'intel',
                    'driver': 'i915',
                    'vendor': 'Intel',
                    'model': 'UHD Graphics'
                },
                'boot_mode': 'uefi'
            },
            'network_config': {
                'connection_type': 'wifi',
                'ssid': 'TestNetwork',
                'is_connected': True
            },
            'disk_config': {
                'selected_disk': 'sda',
                'partition_scheme': 'auto',
                'filesystem': 'ext4',
                'enable_encryption': False
            },
            'user_config': {
                'username': 'testuser',
                'password_hash': '$6$test$hash',
                'is_admin': True,
                'shell': '/bin/bash'
            },
            'desktop_config': {
                'enable_end4_rice': True,
                'display_manager': 'sddm',
                'additional_packages': [],
                'custom_configs': {}
            }
        }
        
        # Create progress screen
        screen_manager = MockScreenManager(self.window)
        self.progress_screen = ProgressScreen(screen_manager, config_data)
        
        # Set up window content
        content = self.progress_screen.create_content()
        self.window.set_content(content)
        
        # Add test controls
        self.add_test_controls()
        
        self.window.present()
    
    def add_test_controls(self):
        """Add test control buttons"""
        # Get the main content
        main_content = self.window.get_content()
        
        # Create test controls box
        test_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        test_box.set_spacing(10)
        test_box.set_margin_start(20)
        test_box.set_margin_end(20)
        test_box.set_margin_top(10)
        test_box.set_margin_bottom(10)
        
        # Test buttons
        buttons = [
            ("Preparing", InstallationStatus.PREPARING),
            ("Partitioning", InstallationStatus.PARTITIONING),
            ("Installing Base", InstallationStatus.INSTALLING_BASE),
            ("Installing Packages", InstallationStatus.INSTALLING_PACKAGES),
            ("Configuring", InstallationStatus.CONFIGURING_SYSTEM),
            ("Bootloader", InstallationStatus.INSTALLING_BOOTLOADER),
            ("Post Install", InstallationStatus.POST_INSTALL),
            ("Complete", InstallationStatus.COMPLETED),
            ("Failed", InstallationStatus.FAILED)
        ]
        
        for label, status in buttons:
            button = Gtk.Button(label=label)
            button.connect("clicked", lambda b, s=status: self.test_status_update(s))
            test_box.append(button)
        
        # Add output test button
        output_button = Gtk.Button(label="Test Output")
        output_button.connect("clicked", self.test_output)
        test_box.append(output_button)
        
        # Create container with test controls and main content
        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        container.append(test_box)
        container.append(main_content)
        
        self.window.set_content(container)
    
    def test_status_update(self, status):
        """Test status update"""
        self.progress_screen.update_progress(status)
        
        # Add some test output
        if status == InstallationStatus.PREPARING:
            self.progress_screen.append_output("Preparing installation environment...\n", "progress")
        elif status == InstallationStatus.PARTITIONING:
            self.progress_screen.append_output("Creating partitions on /dev/sda...\n", "progress")
        elif status == InstallationStatus.INSTALLING_BASE:
            self.progress_screen.append_output("Installing base system packages...\n", "progress")
        elif status == InstallationStatus.INSTALLING_PACKAGES:
            self.progress_screen.append_output("Installing desktop environment packages...\n", "progress")
        elif status == InstallationStatus.CONFIGURING_SYSTEM:
            self.progress_screen.append_output("Configuring system settings...\n", "progress")
        elif status == InstallationStatus.INSTALLING_BOOTLOADER:
            self.progress_screen.append_output("Installing GRUB bootloader...\n", "progress")
        elif status == InstallationStatus.POST_INSTALL:
            self.progress_screen.append_output("Running post-installation tasks...\n", "progress")
        elif status == InstallationStatus.COMPLETED:
            self.progress_screen.append_output("Installation completed successfully!\n", "success")
        elif status == InstallationStatus.FAILED:
            self.progress_screen.append_output("Installation failed with errors.\n", "error")
    
    def test_output(self, button):
        """Test different output types"""
        outputs = [
            ("This is an info message", "info"),
            ("This is a success message", "success"),
            ("This is a warning message", "warning"),
            ("This is an error message", "error"),
            ("This is a command: pacman -S base", "command"),
            ("This is a progress update", "progress")
        ]
        
        for text, tag in outputs:
            self.progress_screen.append_output(f"{text}\n", tag)

def main():
    """Main function"""
    app = TestProgressApp()
    return app.run(sys.argv)

if __name__ == "__main__":
    sys.exit(main())