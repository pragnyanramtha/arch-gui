"""
Base screen class and screen navigation system for the installer workflow
"""

import gi
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Callable

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw

logger = logging.getLogger(__name__)

class BaseScreen(ABC):
    """Abstract base class for installer screens"""
    
    def __init__(self, screen_manager: 'ScreenManager', config_data: Dict[str, Any]):
        self.screen_manager = screen_manager
        self.config_data = config_data
        self.widget: Optional[Gtk.Widget] = None
        self.screen_id: str = ""
        self.error_handler = screen_manager.error_handler if screen_manager else None
        
    @abstractmethod
    def create_content(self) -> Gtk.Widget:
        """Create and return the main content widget for this screen"""
        pass
    
    @abstractmethod
    def get_screen_id(self) -> str:
        """Return unique identifier for this screen"""
        pass
    
    def get_widget(self) -> Gtk.Widget:
        """Get the widget for this screen, creating it if necessary"""
        if self.widget is None:
            self.widget = self.create_content()
            self.widget.add_css_class("installer-screen")
        return self.widget
    
    def on_screen_shown(self):
        """Called when this screen becomes visible"""
        logger.info(f"Screen shown: {self.get_screen_id()}")
    
    def on_screen_hidden(self):
        """Called when this screen is hidden"""
        logger.info(f"Screen hidden: {self.get_screen_id()}")
    
    def validate_input(self) -> tuple[bool, str]:
        """Validate current screen input. Returns (is_valid, error_message)"""
        return True, ""
    
    def create_navigation_buttons(self, 
                                show_back: bool = True, 
                                show_next: bool = True,
                                next_label: str = "Next",
                                back_callback: Optional[Callable] = None,
                                next_callback: Optional[Callable] = None) -> Gtk.Box:
        """Create standard navigation buttons"""
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        button_box.set_halign(Gtk.Align.END)
        button_box.set_spacing(12)
        button_box.set_margin_top(20)
        
        if show_back:
            back_button = Gtk.Button(label="Back")
            back_button.add_css_class("installer-button")
            back_button.connect("clicked", back_callback or self.on_back_clicked)
            button_box.append(back_button)
        
        if show_next:
            next_button = Gtk.Button(label=next_label)
            next_button.add_css_class("installer-button")
            next_button.add_css_class("suggested-action")
            next_button.connect("clicked", next_callback or self.on_next_clicked)
            button_box.append(next_button)
        
        return button_box
    
    def on_back_clicked(self, button):
        """Default back button handler"""
        self.screen_manager.go_back()
    
    def on_next_clicked(self, button):
        """Default next button handler - should be overridden"""
        is_valid, error_msg = self.validate_input()
        if not is_valid:
            self.show_error_dialog(error_msg)
            return
        
        # Default behavior - go to next screen
        self.screen_manager.go_next()
    
    def show_error_dialog(self, message: str):
        """Show an error dialog"""
        if self.error_handler:
            # Use error handler for consistent error display
            from ...error_handling.exceptions import ValidationError
            error = ValidationError(message, field_name=self.get_screen_id())
            self.error_handler.handle_error(error, auto_recover=False)
        else:
            # Fallback to simple dialog
            dialog = Adw.MessageDialog(
                transient_for=self.screen_manager.window,
                heading="Input Error",
                body=message
            )
            dialog.add_response("ok", "OK")
            dialog.present()
    
    def show_info_dialog(self, title: str, message: str):
        """Show an information dialog"""
        dialog = Adw.MessageDialog(
            transient_for=self.screen_manager.window,
            heading=title,
            body=message
        )
        dialog.add_response("ok", "OK")
        dialog.present()
    
    def handle_error(self, error: Exception, context: Optional[Dict[str, Any]] = None):
        """Handle an error that occurred in this screen"""
        if self.error_handler:
            screen_context = {
                'screen_id': self.get_screen_id(),
                'screen_data': self.config_data.copy(),
                **(context or {})
            }
            self.error_handler.handle_error(error, screen_context)
        else:
            # Fallback error handling
            logger.error(f"Error in screen {self.get_screen_id()}: {error}")
            self.show_error_dialog(f"An error occurred: {error}")

class ScreenManager:
    """Manages screen navigation and state for the installer workflow"""
    
    def __init__(self, window: Adw.ApplicationWindow, config_data: Dict[str, Any], error_handler=None):
        self.window = window
        self.config_data = config_data
        self.error_handler = error_handler
        self.stack = Gtk.Stack()
        self.screens: Dict[str, BaseScreen] = {}
        self.screen_history: list[str] = []
        self.current_screen: Optional[str] = None
        
        # Configure stack
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self.stack.set_transition_duration(300)
        
        # Initialize screens
        self.initialize_screens()
        
        logger.info("ScreenManager initialized")
    
    def initialize_screens(self):
        """Initialize all installer screens"""
        try:
            from .network_screen import NetworkScreen
            from .welcome_screen import WelcomeScreen
            from .disk_screen import DiskScreen
            from .user_screen import UserScreen
            from .confirm_screen import ConfirmScreen
            from .progress_screen import ProgressScreen
            
            # Create screen instances in proper workflow order
            screens = [
                NetworkScreen(self, self.config_data),
                WelcomeScreen(self, self.config_data),
                DiskScreen(self, self.config_data),
                UserScreen(self, self.config_data),
                ConfirmScreen(self, self.config_data),
                ProgressScreen(self, self.config_data),
            ]
            
            # Register screens
            for screen in screens:
                screen_id = screen.get_screen_id()
                self.screens[screen_id] = screen
                self.stack.add_named(screen.get_widget(), screen_id)
                logger.info(f"Registered screen: {screen_id}")
                
        except Exception as e:
            logger.error(f"Failed to initialize screens: {e}")
            if self.error_handler:
                self.error_handler.handle_error(e)
    
    def get_stack(self) -> Gtk.Stack:
        """Get the GTK stack widget"""
        return self.stack
    
    def show_screen(self, screen_id: str):
        """Show a specific screen"""
        if screen_id not in self.screens:
            logger.error(f"Unknown screen: {screen_id}")
            return
        
        # Hide current screen
        if self.current_screen:
            self.screens[self.current_screen].on_screen_hidden()
        
        # Update history
        if self.current_screen and self.current_screen != screen_id:
            self.screen_history.append(self.current_screen)
        
        # Show new screen
        self.current_screen = screen_id
        self.stack.set_visible_child_name(screen_id)
        self.screens[screen_id].on_screen_shown()
        
        logger.info(f"Showing screen: {screen_id}")
    
    def go_back(self):
        """Go back to the previous screen"""
        if self.screen_history:
            previous_screen = self.screen_history.pop()
            self.current_screen = None  # Prevent adding to history
            self.show_screen(previous_screen)
        else:
            logger.warning("No previous screen to go back to")
    
    def go_next(self):
        """Go to the next screen in the workflow"""
        if not self.current_screen:
            return
        
        # Define screen flow: network → welcome → disk → user → confirm → progress
        screen_flow = {
            "network": "welcome",
            "welcome": "disk",
            "disk": "user",
            "user": "confirm",
            "confirm": "progress",
            "progress": "complete"
        }
        
        next_screen = screen_flow.get(self.current_screen)
        if next_screen and next_screen in self.screens:
            self.show_screen(next_screen)
        else:
            logger.warning(f"No next screen defined for: {self.current_screen}")
    
    def get_current_screen_id(self) -> Optional[str]:
        """Get the current screen ID"""
        return self.current_screen
    
    def update_config(self, key: str, value: Any):
        """Update configuration data"""
        self.config_data[key] = value
        logger.info(f"Config updated via ScreenManager: {key}")
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        return self.config_data.get(key, default)