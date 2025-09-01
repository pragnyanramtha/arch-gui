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
try:
    from ..error_handling import setup_error_handling, setup_logging, get_logger
except ImportError:
    # Fallback for different import structure
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'error_handling'))
    from error_handler import setup_error_handling
    from logger import setup_logging, get_logger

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
        
        # Initialize performance optimization and validation
        from ..performance_optimizer import get_performance_optimizer, apply_memory_optimizations
        from ..error_handling.error_proofing import get_error_proofing_system, ErrorProofingConfig, ErrorProofingLevel
        from ..validation.final_validator import FinalValidator
        
        self.performance_optimizer = get_performance_optimizer()
        self.error_proofing = get_error_proofing_system(
            ErrorProofingConfig(level=ErrorProofingLevel.STANDARD, auto_recovery=True)
        )
        self.validator = FinalValidator()
        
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
        
        # Run system validation before creating window
        with self.performance_optimizer.performance_monitor("system_validation"):
            try:
                validation_report = self.validator.validate_system_readiness()
                
                if not validation_report.overall_status:
                    logger.warning("System validation failed, but continuing with warnings")
                    self.validator.print_report_summary(validation_report)
                else:
                    logger.info("System validation passed")
                
            except Exception as e:
                logger.error(f"System validation error: {e}")
                # Continue anyway, but log the issue
        
        if not self.window:
            with self.performance_optimizer.performance_monitor("window_creation"):
                self.create_main_window()
        
        self.window.present()
    
    def create_main_window(self):
        """Create the main application window with fullscreen support"""
        try:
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
            
            # Set up error handling with window reference
            self.error_handler = setup_error_handling(self.window)
            
            # Initialize screen manager with error handler
            self.screen_manager = ScreenManager(self.window, self.config_data, self.error_handler)
            
            # Set up the main content area
            self.setup_main_content()
            
            # Set up window close handler
            self.window.connect("close-request", self.on_window_close_request)
            
            logger.info("Main window created with fullscreen support")
            self.installer_logger.info("Main window created successfully", {
                'window_size': '1024x768',
                'fullscreen': True,
                'error_handling_enabled': True
            })
            
        except Exception as e:
            logger.error(f"Failed to create main window: {e}")
            self.installer_logger.error("Failed to create main window", {'error': str(e)})
            if self.error_handler:
                self.error_handler.handle_error(e)
            else:
                # Fallback error handling
                self.show_critical_error("Failed to initialize installer window", str(e))
    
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
    
    def on_window_close_request(self, window):
        """Handle window close request"""
        self.installer_logger.info("Application closing", {
            'session_id': self.session_id,
            'clean_shutdown': True
        })
        return False  # Allow close
    
    def show_critical_error(self, title: str, message: str):
        """Show critical error dialog when error handler is not available"""
        def show_dialog():
            dialog = Adw.MessageDialog(
                transient_for=self.window,
                heading=title,
                body=message
            )
            dialog.add_response("close", "Close")
            dialog.set_response_appearance("close", Adw.ResponseAppearance.DESTRUCTIVE)
            dialog.connect("response", lambda d, r: self.quit())
            dialog.present()
        
        GLib.idle_add(show_dialog)
    
    def get_config_data(self) -> Dict[str, Any]:
        """Get current configuration data"""
        return self.config_data.copy()
    
    def update_config_data(self, key: str, value: Any):
        """Update configuration data"""
        try:
            self.config_data[key] = value
            logger.info(f"Config updated: {key} = {value}")
            self.installer_logger.log_user_action(f"config_update_{key}", {'value': str(value)})
        except Exception as e:
            logger.error(f"Failed to update config {key}: {e}")
            if self.error_handler:
                self.error_handler.handle_error(e)