"""
Main GTK4 Application for Arch GUI Installer

Provides fullscreen sway integration and screen navigation system.
"""

import gi
import logging
import uuid
from typing import Optional, Dict, Any

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib, Gio
from .screens.welcome_screen import WelcomeScreen
from .screens.disk_screen import DiskScreen
from .screens.base_screen import ScreenManager

# Import error handling system
from ..error_handling import setup_error_handling, setup_logging, get_logger

logger = logging.getLogger(__name__)

class InstallerApplication(Adw.Application):
    """Main GTK4 application with fullscreen sway integration"""
    
    def __init__(self):
        super().__init__(
            application_id="org.archlinux.gui-installer",
            flags=Gio.ApplicationFlags.FLAGS_NONE
        )
        
        self.window: Optional[Adw.ApplicationWindow] = None
        self.screen_manager: Optional[ScreenManager] = None
        self.config_data: Dict[str, Any] = {}
        
        # Initialize error handling and logging
        self.session_id = str(uuid.uuid4())[:8]
        self.installer_logger = setup_logging()
        self.installer_logger.set_session_id(self.session_id)
        self.error_handler = None  # Will be set up after window creation
        
        # Connect application signals
        self.connect("activate", self.on_activate)
        self.connect("startup", self.on_startup)
        
        logger.info("InstallerApplication initialized")
        self.installer_logger.info("Installer application starting", {
            'session_id': self.session_id,
            'application_id': self.get_application_id()
        })
    
    def on_startup(self, app):
        """Called when application starts up"""
        logger.info("Application startup")
        
        # Set up application-wide CSS
        self.setup_css()
        
        # Set up keyboard shortcuts
        self.setup_shortcuts()
    
    def on_activate(self, app):
        """Called when application is activated"""
        logger.info("Application activated")
        
        if not self.window:
            self.create_main_window()
        
        self.window.present()
    
    def create_main_window(self):
        """Create the main application window with fullscreen support"""
        self.window = Adw.ApplicationWindow(application=self)
        
        # Configure window for fullscreen sway integration
        self.window.set_title("Arch Linux GUI Installer")
        self.window.set_default_size(1024, 768)
        self.window.set_resizable(True)
        
        # Enable fullscreen mode for sway integration
        self.window.fullscreen()
        
        # Create header bar (hidden in fullscreen)
        header_bar = Adw.HeaderBar()
        header_bar.set_show_end_title_buttons(False)
        header_bar.set_show_start_title_buttons(False)
        self.window.set_titlebar(header_bar)
        
        # Initialize screen manager
        self.screen_manager = ScreenManager(self.window, self.config_data)
        
        # Set up the main content area
        self.setup_main_content()
        
        logger.info("Main window created with fullscreen support")
    
    def setup_main_content(self):
        """Set up the main content area with navigation"""
        # Create main container
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        
        # Add screen manager's stack to main container
        main_box.append(self.screen_manager.get_stack())
        
        # Set main content
        self.window.set_content(main_box)
        
        # Start with network screen (first in workflow)
        self.screen_manager.show_screen("network")
    
    def setup_css(self):
        """Set up application-wide CSS styling"""
        css_provider = Gtk.CssProvider()
        css_data = """
        .installer-window {
            background-color: #1e1e2e;
            color: #cdd6f4;
        }
        
        .installer-title {
            font-size: 24px;
            font-weight: bold;
            margin: 20px;
        }
        
        .installer-subtitle {
            font-size: 16px;
            opacity: 0.8;
            margin-bottom: 20px;
        }
        
        .installer-card {
            background-color: #313244;
            border-radius: 12px;
            padding: 20px;
            margin: 10px;
        }
        
        .installer-button {
            padding: 12px 24px;
            border-radius: 8px;
            font-weight: bold;
        }
        
        .installer-progress {
            margin: 20px;
        }
        
        .hardware-info {
            font-family: monospace;
            background-color: #181825;
            padding: 15px;
            border-radius: 8px;
            margin: 10px 0;
        }
        
        .password-weak {
            background-color: #f38ba8;
        }
        
        .password-medium {
            background-color: #f9e2af;
        }
        
        .password-strong {
            background-color: #a6e3a1;
        }
        """
        
        css_provider.load_from_data(css_data.encode())
        Gtk.StyleContext.add_provider_for_display(
            self.window.get_display() if self.window else Gtk.Widget.get_default_direction(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
    
    def setup_shortcuts(self):
        """Set up keyboard shortcuts"""
        # F11 to toggle fullscreen
        action = Gio.SimpleAction.new("toggle-fullscreen", None)
        action.connect("activate", self.on_toggle_fullscreen)
        self.add_action(action)
        self.set_accels_for_action("app.toggle-fullscreen", ["F11"])
        
        # Escape to exit fullscreen
        action = Gio.SimpleAction.new("exit-fullscreen", None)
        action.connect("activate", self.on_exit_fullscreen)
        self.add_action(action)
        self.set_accels_for_action("app.exit-fullscreen", ["Escape"])
        
        # Ctrl+Q to quit
        action = Gio.SimpleAction.new("quit", None)
        action.connect("activate", self.on_quit)
        self.add_action(action)
        self.set_accels_for_action("app.quit", ["<Ctrl>q"])
    
    def on_toggle_fullscreen(self, action, parameter):
        """Toggle fullscreen mode"""
        if self.window:
            if self.window.is_fullscreen():
                self.window.unfullscreen()
            else:
                self.window.fullscreen()
    
    def on_exit_fullscreen(self, action, parameter):
        """Exit fullscreen mode"""
        if self.window and self.window.is_fullscreen():
            self.window.unfullscreen()
    
    def on_quit(self, action, parameter):
        """Quit the application"""
        self.quit()
    
    def get_config_data(self) -> Dict[str, Any]:
        """Get current configuration data"""
        return self.config_data.copy()
    
    def update_config_data(self, key: str, value: Any):
        """Update configuration data"""
        self.config_data[key] = value
        logger.info(f"Config updated: {key} = {value}")