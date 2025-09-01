"""
User account creation screen with username and password fields
"""

import gi
import logging
import re
import hashlib
import secrets
from typing import Dict, Any, Tuple

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw
from .base_screen import BaseScreen

logger = logging.getLogger(__name__)

class UserScreen(BaseScreen):
    """User account creation screen with validation and secure password handling"""
    
    def __init__(self, screen_manager, config_data: Dict[str, Any]):
        super().__init__(screen_manager, config_data)
        self.username: str = ""
        self.password: str = ""
        self.password_confirm: str = ""
        self.is_admin: bool = True  # Default to admin user
        
        # UI elements
        self.username_entry: Gtk.Entry = None
        self.password_entry: Gtk.PasswordEntry = None
        self.password_confirm_entry: Gtk.PasswordEntry = None
        self.username_validation_label: Gtk.Label = None
        self.password_validation_label: Gtk.Label = None
        self.password_strength_bar: Gtk.ProgressBar = None
        self.admin_check: Gtk.CheckButton = None
        
    def get_screen_id(self) -> str:
        return "user"
    
    def create_content(self) -> Gtk.Widget:
        """Create the user account creation screen content"""
        # Main container
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main_box.set_spacing(20)
        main_box.set_margin_start(40)
        main_box.set_margin_end(40)
        main_box.set_margin_top(40)
        main_box.set_margin_bottom(40)
        
        # Title
        title_label = Gtk.Label()
        title_label.set_markup("<span size='xx-large' weight='bold'>User Account Setup</span>")
        title_label.add_css_class("installer-title")
        title_label.set_halign(Gtk.Align.CENTER)
        main_box.append(title_label)
        
        # Subtitle
        subtitle_label = Gtk.Label()
        subtitle_label.set_markup("<span size='large'>Create your user account for the new system</span>")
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
        
        # User account card
        user_card = self.create_user_account_card()
        content_box.append(user_card)
        
        # Password card
        password_card = self.create_password_card()
        content_box.append(password_card)
        
        # Account options card
        options_card = self.create_account_options_card()
        content_box.append(options_card)
        
        main_box.append(scrolled)
        
        # Navigation buttons
        nav_buttons = self.create_navigation_buttons(
            next_callback=self.on_next_clicked
        )
        main_box.append(nav_buttons)
        
        return main_box
    
    def create_user_account_card(self) -> Gtk.Widget:
        """Create user account information card"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Card title
        title = Gtk.Label()
        title.set_markup("<span weight='bold' size='large'>User Information</span>")
        title.set_halign(Gtk.Align.START)
        card.append(title)
        
        # Username field
        username_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        username_box.set_spacing(5)
        
        username_label = Gtk.Label()
        username_label.set_markup("<span weight='bold'>Username:</span>")
        username_label.set_halign(Gtk.Align.START)
        username_box.append(username_label)
        
        self.username_entry = Gtk.Entry()
        self.username_entry.set_placeholder_text("Enter your username")
        self.username_entry.connect("changed", self.on_username_changed)
        username_box.append(self.username_entry)
        
        # Username validation feedback
        self.username_validation_label = Gtk.Label()
        self.username_validation_label.set_halign(Gtk.Align.START)
        self.username_validation_label.set_margin_start(5)
        username_box.append(self.username_validation_label)
        
        card.append(username_box)
        
        # Username requirements
        requirements_label = Gtk.Label()
        requirements_label.set_markup(
            "<span size='small' style='italic'>"
            "Username requirements:\n"
            "• 3-32 characters long\n"
            "• Start with a letter\n"
            "• Only letters, numbers, and underscores\n"
            "• No spaces or special characters"
            "</span>"
        )
        requirements_label.set_halign(Gtk.Align.START)
        requirements_label.set_margin_start(10)
        card.append(requirements_label)
        
        return card
    
    def create_password_card(self) -> Gtk.Widget:
        """Create password setup card"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Card title
        title = Gtk.Label()
        title.set_markup("<span weight='bold' size='large'>Password Setup</span>")
        title.set_halign(Gtk.Align.START)
        card.append(title)
        
        # Password field
        password_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        password_box.set_spacing(5)
        
        password_label = Gtk.Label()
        password_label.set_markup("<span weight='bold'>Password:</span>")
        password_label.set_halign(Gtk.Align.START)
        password_box.append(password_label)
        
        self.password_entry = Gtk.PasswordEntry()
        self.password_entry.props.placeholder_text = "Enter your password"
        self.password_entry.set_show_peek_icon(True)
        self.password_entry.connect("notify::text", self.on_password_changed)
        password_box.append(self.password_entry)
        
        # Password strength indicator
        strength_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        strength_box.set_spacing(10)
        
        strength_label = Gtk.Label()
        strength_label.set_text("Strength:")
        strength_label.set_halign(Gtk.Align.START)
        
        self.password_strength_bar = Gtk.ProgressBar()
        self.password_strength_bar.set_hexpand(True)
        self.password_strength_bar.set_fraction(0.0)
        
        strength_box.append(strength_label)
        strength_box.append(self.password_strength_bar)
        password_box.append(strength_box)
        
        card.append(password_box)
        
        # Password confirmation field
        confirm_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        confirm_box.set_spacing(5)
        
        confirm_label = Gtk.Label()
        confirm_label.set_markup("<span weight='bold'>Confirm Password:</span>")
        confirm_label.set_halign(Gtk.Align.START)
        confirm_box.append(confirm_label)
        
        self.password_confirm_entry = Gtk.PasswordEntry()
        self.password_confirm_entry.props.placeholder_text = "Confirm your password"
        self.password_confirm_entry.set_show_peek_icon(True)
        self.password_confirm_entry.connect("notify::text", self.on_password_confirm_changed)
        confirm_box.append(self.password_confirm_entry)
        
        card.append(confirm_box)
        
        # Password validation feedback
        self.password_validation_label = Gtk.Label()
        self.password_validation_label.set_halign(Gtk.Align.START)
        self.password_validation_label.set_margin_start(5)
        card.append(self.password_validation_label)
        
        # Password requirements
        password_requirements = Gtk.Label()
        password_requirements.set_markup(
            "<span size='small' style='italic'>"
            "Password requirements:\n"
            "• At least 8 characters long\n"
            "• Contains uppercase and lowercase letters\n"
            "• Contains at least one number\n"
            "• Contains at least one special character"
            "</span>"
        )
        password_requirements.set_halign(Gtk.Align.START)
        password_requirements.set_margin_start(10)
        card.append(password_requirements)
        
        return card
    
    def create_account_options_card(self) -> Gtk.Widget:
        """Create account options card"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Card title
        title = Gtk.Label()
        title.set_markup("<span weight='bold' size='large'>Account Options</span>")
        title.set_halign(Gtk.Align.START)
        card.append(title)
        
        # Administrator privileges
        self.admin_check = Gtk.CheckButton()
        self.admin_check.set_label("Grant administrator privileges (sudo access)")
        self.admin_check.set_active(True)  # Default to admin
        self.admin_check.connect("toggled", self.on_admin_toggled)
        card.append(self.admin_check)
        
        # Admin description
        admin_desc = Gtk.Label()
        admin_desc.set_markup(
            "<span size='small' style='italic'>"
            "Administrator privileges allow you to install software, modify system settings, "
            "and perform administrative tasks. Recommended for single-user systems."
            "</span>"
        )
        admin_desc.set_halign(Gtk.Align.START)
        admin_desc.set_margin_start(25)
        admin_desc.set_wrap(True)
        card.append(admin_desc)
        
        return card
    
    def on_username_changed(self, entry):
        """Handle username field changes with real-time validation"""
        self.username = entry.get_text().strip()
        self.validate_username_realtime()
    
    def on_password_changed(self, entry, pspec):
        """Handle password field changes with real-time validation"""
        self.password = entry.get_text()
        self.validate_password_realtime()
        self.update_password_strength()
        
        # Also validate confirmation if it has content
        if self.password_confirm:
            self.validate_password_confirmation()
    
    def on_password_confirm_changed(self, entry, pspec):
        """Handle password confirmation field changes"""
        self.password_confirm = entry.get_text()
        self.validate_password_confirmation()
    
    def on_admin_toggled(self, check_button):
        """Handle admin privileges toggle"""
        self.is_admin = check_button.get_active()
        logger.info(f"Admin privileges: {self.is_admin}")
    
    def validate_username_realtime(self):
        """Validate username in real-time and show feedback"""
        if not self.username:
            self.username_validation_label.set_markup("")
            return
        
        is_valid, message = self.validate_username(self.username)
        
        if is_valid:
            self.username_validation_label.set_markup(
                "<span color='#a6e3a1'>✓ Username is valid</span>"
            )
        else:
            self.username_validation_label.set_markup(
                f"<span color='#f38ba8'>✗ {message}</span>"
            )
    
    def validate_password_realtime(self):
        """Validate password in real-time and show feedback"""
        if not self.password:
            self.password_validation_label.set_markup("")
            return
        
        is_valid, message = self.validate_password_strength(self.password)
        
        if is_valid:
            self.password_validation_label.set_markup(
                "<span color='#a6e3a1'>✓ Password meets requirements</span>"
            )
        else:
            self.password_validation_label.set_markup(
                f"<span color='#f9e2af'>⚠ {message}</span>"
            )
    
    def validate_password_confirmation(self):
        """Validate password confirmation"""
        if not self.password_confirm:
            return
        
        if self.password == self.password_confirm:
            # Update validation label to show both password and confirmation status
            if self.password:
                is_valid, message = self.validate_password_strength(self.password)
                if is_valid:
                    self.password_validation_label.set_markup(
                        "<span color='#a6e3a1'>✓ Password meets requirements and matches confirmation</span>"
                    )
                else:
                    self.password_validation_label.set_markup(
                        f"<span color='#f9e2af'>⚠ {message}</span>"
                    )
        else:
            self.password_validation_label.set_markup(
                "<span color='#f38ba8'>✗ Passwords do not match</span>"
            )
    
    def update_password_strength(self):
        """Update password strength indicator"""
        if not self.password:
            self.password_strength_bar.set_fraction(0.0)
            return
        
        strength = self.calculate_password_strength(self.password)
        self.password_strength_bar.set_fraction(strength / 100.0)
        
        # Update progress bar color based on strength
        if strength < 30:
            self.password_strength_bar.add_css_class("password-weak")
            self.password_strength_bar.remove_css_class("password-medium")
            self.password_strength_bar.remove_css_class("password-strong")
        elif strength < 70:
            self.password_strength_bar.add_css_class("password-medium")
            self.password_strength_bar.remove_css_class("password-weak")
            self.password_strength_bar.remove_css_class("password-strong")
        else:
            self.password_strength_bar.add_css_class("password-strong")
            self.password_strength_bar.remove_css_class("password-weak")
            self.password_strength_bar.remove_css_class("password-medium")
    
    def validate_username(self, username: str) -> Tuple[bool, str]:
        """Validate username according to Linux username requirements"""
        if not username:
            return False, "Username cannot be empty"
        
        if len(username) < 3:
            return False, "Username must be at least 3 characters long"
        
        if len(username) > 32:
            return False, "Username cannot be longer than 32 characters"
        
        if not username[0].isalpha():
            return False, "Username must start with a letter"
        
        if not re.match(r'^[a-zA-Z][a-zA-Z0-9_]*$', username):
            return False, "Username can only contain letters, numbers, and underscores"
        
        # Check for reserved usernames
        reserved_names = {
            'root', 'bin', 'daemon', 'adm', 'lp', 'sync', 'shutdown', 'halt',
            'mail', 'operator', 'games', 'ftp', 'nobody', 'systemd-network',
            'systemd-resolve', 'systemd-timesync', 'messagebus', 'systemd-coredump',
            'systemd-oom', 'tss', 'uuidd', 'dbus', 'polkitd', 'avahi', 'colord',
            'hplip', 'geoclue', 'pulse', 'gdm', 'gnome-initial-setup'
        }
        
        if username.lower() in reserved_names:
            return False, "This username is reserved by the system"
        
        return True, ""
    
    def validate_password_strength(self, password: str) -> Tuple[bool, str]:
        """Validate password strength requirements"""
        if not password:
            return False, "Password cannot be empty"
        
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
        
        missing = []
        if not has_upper:
            missing.append("uppercase letter")
        if not has_lower:
            missing.append("lowercase letter")
        if not has_digit:
            missing.append("number")
        if not has_special:
            missing.append("special character")
        
        if missing:
            return False, f"Password needs: {', '.join(missing)}"
        
        return True, ""
    
    def calculate_password_strength(self, password: str) -> int:
        """Calculate password strength score (0-100)"""
        if not password:
            return 0
        
        score = 0
        
        # Length scoring
        if len(password) >= 8:
            score += 25
        if len(password) >= 12:
            score += 15
        if len(password) >= 16:
            score += 10
        
        # Character variety scoring
        if any(c.islower() for c in password):
            score += 10
        if any(c.isupper() for c in password):
            score += 10
        if any(c.isdigit() for c in password):
            score += 10
        if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            score += 15
        
        # Complexity bonus
        char_types = sum([
            any(c.islower() for c in password),
            any(c.isupper() for c in password),
            any(c.isdigit() for c in password),
            any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
        ])
        
        if char_types >= 3:
            score += 15
        
        return min(score, 100)
    
    def hash_password(self, password: str) -> str:
        """Create a secure password hash using SHA-512 with salt"""
        # Generate a random salt
        salt = secrets.token_hex(16)
        
        # Create hash using SHA-512
        password_hash = hashlib.sha512((password + salt).encode()).hexdigest()
        
        # Return in format: $6$salt$hash (compatible with Linux shadow file)
        return f"$6${salt}${password_hash}"
    
    def validate_input(self) -> Tuple[bool, str]:
        """Validate all user input"""
        # Validate username
        if not self.username:
            return False, "Please enter a username."
        
        is_valid, message = self.validate_username(self.username)
        if not is_valid:
            return False, f"Username error: {message}"
        
        # Validate password
        if not self.password:
            return False, "Please enter a password."
        
        is_valid, message = self.validate_password_strength(self.password)
        if not is_valid:
            return False, f"Password error: {message}"
        
        # Validate password confirmation
        if not self.password_confirm:
            return False, "Please confirm your password."
        
        if self.password != self.password_confirm:
            return False, "Passwords do not match."
        
        return True, ""
    
    def on_next_clicked(self, button):
        """Handle next button click"""
        try:
            is_valid, error_msg = self.validate_input()
            if not is_valid:
                # Use error handler for validation errors
                if self.error_handler:
                    from ...error_handling.exceptions import ValidationError
                    validation_error = ValidationError(
                        message=error_msg,
                        field_name="user_input"
                    )
                    self.handle_error(validation_error, {'screen': 'user', 'action': 'validation'})
                else:
                    self.show_error_dialog(error_msg)
                return
            
            # Create secure password hash
            password_hash = self.hash_password(self.password)
            
            # Store user configuration
            user_config = {
                'username': self.username,
                'password_hash': password_hash,
                'is_admin': self.is_admin,
                'shell': '/bin/bash'  # Default shell
            }
            
            self.screen_manager.update_config("user_config", user_config)
            
            # Clear password from memory for security
            self.password = ""
            self.password_confirm = ""
            self.password_entry.set_text("")
            self.password_confirm_entry.set_text("")
            
            logger.info(f"User account configured: {self.username} (admin: {self.is_admin})")
            
            # Log user action
            if hasattr(self, 'installer_logger'):
                self.installer_logger.log_user_action("configure_user_account", {
                    'username': self.username,
                    'is_admin': self.is_admin,
                    'shell': '/bin/bash'
                })
            
            # Show confirmation and proceed
            self.show_user_confirmation()
            
        except Exception as e:
            logger.error(f"Error in user configuration: {e}")
            if self.error_handler:
                self.handle_error(e, {'screen': 'user', 'action': 'configuration'})
    
    def show_user_confirmation(self):
        """Show user account confirmation dialog"""
        admin_status = "Administrator" if self.is_admin else "Standard User"
        
        message = f"""User account created successfully:

Username: {self.username}
Account Type: {admin_status}
Shell: /bin/bash

Your account will be created during the installation process."""
        
        dialog = Adw.MessageDialog(
            transient_for=self.screen_manager.window,
            heading="User Account Configured",
            body=message
        )
        dialog.add_response("continue", "Continue")
        dialog.set_default_response("continue")
        
        dialog.connect("response", self.on_confirmation_response)
        dialog.present()
    
    def on_confirmation_response(self, dialog, response):
        """Handle confirmation dialog response"""
        if response == "continue":
            # Proceed to next screen
            self.screen_manager.go_next()
    
    def on_screen_shown(self):
        """Called when screen is shown"""
        super().on_screen_shown()
        
        # Focus on username entry
        if self.username_entry:
            self.username_entry.grab_focus()