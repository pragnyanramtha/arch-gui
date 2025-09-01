"""
Installation progress monitoring screen with real-time archinstall output display
"""

import gi
import logging
import subprocess
import threading
import time
import json
import re
from typing import Dict, Any, Optional, Callable
from pathlib import Path
from enum import Enum

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib, Pango
from .base_screen import BaseScreen

# Import error handling
try:
    from ...error_handling import InstallationError, NetworkError, ConfigurationError, get_logger
except ImportError:
    # Fallback for different import structure
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'error_handling'))
    from exceptions import InstallationError, NetworkError, ConfigurationError
    from logger import get_logger

logger = logging.getLogger(__name__)

class InstallationStatus(Enum):
    """Installation status enumeration"""
    NOT_STARTED = "not_started"
    PREPARING = "preparing"
    PARTITIONING = "partitioning"
    INSTALLING_BASE = "installing_base"
    INSTALLING_PACKAGES = "installing_packages"
    CONFIGURING_SYSTEM = "configuring_system"
    INSTALLING_BOOTLOADER = "installing_bootloader"
    POST_INSTALL = "post_install"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ProgressScreen(BaseScreen):
    """Installation progress monitoring screen with real-time output display"""
    
    def __init__(self, screen_manager, config_data: Dict[str, Any]):
        super().__init__(screen_manager, config_data)
        self.installation_status = InstallationStatus.NOT_STARTED
        self.installation_process: Optional[subprocess.Popen] = None
        self.installation_thread: Optional[threading.Thread] = None
        self.config_file_path: Optional[str] = None
        self.start_time: Optional[float] = None
        self.error_messages: list[str] = []
        self.installer_logger = get_logger()
        self.recovery_attempts = 0
        self.max_recovery_attempts = 3
        
        # UI elements
        self.progress_bar: Optional[Gtk.ProgressBar] = None
        self.status_label: Optional[Gtk.Label] = None
        self.time_label: Optional[Gtk.Label] = None
        self.output_textview: Optional[Gtk.TextView] = None
        self.output_buffer: Optional[Gtk.TextBuffer] = None
        self.scrolled_window: Optional[Gtk.ScrolledWindow] = None
        self.cancel_button: Optional[Gtk.Button] = None
        self.retry_button: Optional[Gtk.Button] = None
        self.continue_button: Optional[Gtk.Button] = None
        
        # Progress tracking
        self.current_progress = 0.0
        self.status_messages = {
            InstallationStatus.NOT_STARTED: "Ready to begin installation",
            InstallationStatus.PREPARING: "Preparing installation...",
            InstallationStatus.PARTITIONING: "Partitioning disk...",
            InstallationStatus.INSTALLING_BASE: "Installing base system...",
            InstallationStatus.INSTALLING_PACKAGES: "Installing packages...",
            InstallationStatus.CONFIGURING_SYSTEM: "Configuring system...",
            InstallationStatus.INSTALLING_BOOTLOADER: "Installing bootloader...",
            InstallationStatus.POST_INSTALL: "Running post-installation tasks...",
            InstallationStatus.COMPLETED: "Installation completed successfully!",
            InstallationStatus.FAILED: "Installation failed",
            InstallationStatus.CANCELLED: "Installation cancelled"
        }
        
        # Progress percentages for each stage
        self.progress_stages = {
            InstallationStatus.PREPARING: 5,
            InstallationStatus.PARTITIONING: 15,
            InstallationStatus.INSTALLING_BASE: 40,
            InstallationStatus.INSTALLING_PACKAGES: 70,
            InstallationStatus.CONFIGURING_SYSTEM: 85,
            InstallationStatus.INSTALLING_BOOTLOADER: 95,
            InstallationStatus.POST_INSTALL: 98,
            InstallationStatus.COMPLETED: 100
        }
    
    def get_screen_id(self) -> str:
        return "progress"
    
    def create_content(self) -> Gtk.Widget:
        """Create the installation progress screen content"""
        # Main container
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main_box.set_spacing(20)
        main_box.set_margin_start(40)
        main_box.set_margin_end(40)
        main_box.set_margin_top(40)
        main_box.set_margin_bottom(40)
        
        # Title
        title_label = Gtk.Label()
        title_label.set_markup("<span size='xx-large' weight='bold'>Installing Arch Linux</span>")
        title_label.add_css_class("installer-title")
        title_label.set_halign(Gtk.Align.CENTER)
        main_box.append(title_label)
        
        # Status and progress section
        progress_section = self.create_progress_section()
        main_box.append(progress_section)
        
        # Output display section
        output_section = self.create_output_section()
        main_box.append(output_section)
        
        # Control buttons
        button_section = self.create_button_section()
        main_box.append(button_section)
        
        return main_box
    
    def create_progress_section(self) -> Gtk.Widget:
        """Create progress indicators section"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(15)
        
        # Status label
        self.status_label = Gtk.Label()
        self.status_label.set_markup("<span size='large'>Ready to begin installation</span>")
        self.status_label.set_halign(Gtk.Align.CENTER)
        card.append(self.status_label)
        
        # Progress bar
        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.set_fraction(0.0)
        self.progress_bar.set_show_text(True)
        self.progress_bar.add_css_class("installer-progress")
        card.append(self.progress_bar)
        
        # Time elapsed
        self.time_label = Gtk.Label()
        self.time_label.set_text("Time elapsed: 00:00")
        self.time_label.set_halign(Gtk.Align.CENTER)
        self.time_label.add_css_class("installer-subtitle")
        card.append(self.time_label)
        
        return card
    
    def create_output_section(self) -> Gtk.Widget:
        """Create real-time output display section"""
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("installer-card")
        card.set_spacing(10)
        card.set_vexpand(True)
        
        # Section title
        output_title = Gtk.Label()
        output_title.set_markup("<span weight='bold'>Installation Output</span>")
        output_title.set_halign(Gtk.Align.START)
        card.append(output_title)
        
        # Scrolled window for output
        self.scrolled_window = Gtk.ScrolledWindow()
        self.scrolled_window.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.scrolled_window.set_vexpand(True)
        self.scrolled_window.set_min_content_height(300)
        
        # Text view for output
        self.output_textview = Gtk.TextView()
        self.output_textview.set_editable(False)
        self.output_textview.set_cursor_visible(False)
        self.output_textview.set_monospace(True)
        self.output_textview.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        
        # Configure text buffer
        self.output_buffer = self.output_textview.get_buffer()
        
        # Set up text tags for different message types
        self.setup_text_tags()
        
        self.scrolled_window.set_child(self.output_textview)
        card.append(self.scrolled_window)
        
        # Initial message
        self.append_output("Arch Linux GUI Installer ready.\n", "info")
        self.append_output("Click 'Start Installation' to begin the installation process.\n\n", "info")
        
        return card
    
    def setup_text_tags(self):
        """Set up text tags for different message types"""
        tag_table = self.output_buffer.get_tag_table()
        
        # Info messages (default)
        info_tag = Gtk.TextTag.new("info")
        info_tag.set_property("foreground", "#cdd6f4")
        tag_table.add(info_tag)
        
        # Success messages
        success_tag = Gtk.TextTag.new("success")
        success_tag.set_property("foreground", "#a6e3a1")
        success_tag.set_property("weight", Pango.Weight.BOLD)
        tag_table.add(success_tag)
        
        # Warning messages
        warning_tag = Gtk.TextTag.new("warning")
        warning_tag.set_property("foreground", "#f9e2af")
        warning_tag.set_property("weight", Pango.Weight.BOLD)
        tag_table.add(warning_tag)
        
        # Error messages
        error_tag = Gtk.TextTag.new("error")
        error_tag.set_property("foreground", "#f38ba8")
        error_tag.set_property("weight", Pango.Weight.BOLD)
        tag_table.add(error_tag)
        
        # Command output
        command_tag = Gtk.TextTag.new("command")
        command_tag.set_property("foreground", "#89b4fa")
        command_tag.set_property("style", Pango.Style.ITALIC)
        tag_table.add(command_tag)
        
        # Progress messages
        progress_tag = Gtk.TextTag.new("progress")
        progress_tag.set_property("foreground", "#fab387")
        progress_tag.set_property("weight", Pango.Weight.BOLD)
        tag_table.add(progress_tag)
    
    def create_button_section(self) -> Gtk.Widget:
        """Create control buttons section"""
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        button_box.set_halign(Gtk.Align.CENTER)
        button_box.set_spacing(12)
        button_box.set_margin_top(20)
        
        # Cancel button (shown during installation)
        self.cancel_button = Gtk.Button(label="Cancel Installation")
        self.cancel_button.add_css_class("installer-button")
        self.cancel_button.add_css_class("destructive-action")
        self.cancel_button.connect("clicked", self.on_cancel_clicked)
        self.cancel_button.set_visible(False)
        button_box.append(self.cancel_button)
        
        # Retry button (shown on failure)
        self.retry_button = Gtk.Button(label="Retry Installation")
        self.retry_button.add_css_class("installer-button")
        self.retry_button.add_css_class("suggested-action")
        self.retry_button.connect("clicked", self.on_retry_clicked)
        self.retry_button.set_visible(False)
        button_box.append(self.retry_button)
        
        # Continue button (shown on completion)
        self.continue_button = Gtk.Button(label="Reboot System")
        self.continue_button.add_css_class("installer-button")
        self.continue_button.add_css_class("suggested-action")
        self.continue_button.connect("clicked", self.on_continue_clicked)
        self.continue_button.set_visible(False)
        button_box.append(self.continue_button)
        
        # Start installation button (initial state)
        start_button = Gtk.Button(label="Start Installation")
        start_button.add_css_class("installer-button")
        start_button.add_css_class("suggested-action")
        start_button.connect("clicked", self.on_start_installation)
        button_box.append(start_button)
        
        return button_box
    
    def append_output(self, text: str, tag: str = "info"):
        """Append text to output display with specified tag"""
        def _append():
            end_iter = self.output_buffer.get_end_iter()
            self.output_buffer.insert_with_tags_by_name(end_iter, text, tag)
            
            # Auto-scroll to bottom
            mark = self.output_buffer.get_insert()
            self.output_textview.scroll_mark_onscreen(mark)
            
            return False
        
        GLib.idle_add(_append)
    
    def update_progress(self, status: InstallationStatus, progress: float = None):
        """Update installation progress and status"""
        def _update():
            self.installation_status = status
            
            # Update status label
            status_text = self.status_messages.get(status, str(status))
            self.status_label.set_markup(f"<span size='large'>{status_text}</span>")
            
            # Update progress bar
            if progress is not None:
                self.current_progress = progress
            else:
                self.current_progress = self.progress_stages.get(status, self.current_progress)
            
            self.progress_bar.set_fraction(self.current_progress / 100.0)
            self.progress_bar.set_text(f"{self.current_progress:.0f}%")
            
            # Update button visibility based on status
            self.update_button_visibility()
            
            return False
        
        GLib.idle_add(_update)
    
    def update_button_visibility(self):
        """Update button visibility based on installation status"""
        if self.installation_status in [InstallationStatus.NOT_STARTED]:
            # Show start button (handled in create_button_section)
            self.cancel_button.set_visible(False)
            self.retry_button.set_visible(False)
            self.continue_button.set_visible(False)
        elif self.installation_status in [
            InstallationStatus.PREPARING,
            InstallationStatus.PARTITIONING,
            InstallationStatus.INSTALLING_BASE,
            InstallationStatus.INSTALLING_PACKAGES,
            InstallationStatus.CONFIGURING_SYSTEM,
            InstallationStatus.INSTALLING_BOOTLOADER,
            InstallationStatus.POST_INSTALL
        ]:
            # Show cancel button during installation
            self.cancel_button.set_visible(True)
            self.retry_button.set_visible(False)
            self.continue_button.set_visible(False)
        elif self.installation_status == InstallationStatus.FAILED:
            # Show retry button on failure
            self.cancel_button.set_visible(False)
            self.retry_button.set_visible(True)
            self.continue_button.set_visible(False)
        elif self.installation_status == InstallationStatus.COMPLETED:
            # Show continue button on success
            self.cancel_button.set_visible(False)
            self.retry_button.set_visible(False)
            self.continue_button.set_visible(True)
        elif self.installation_status == InstallationStatus.CANCELLED:
            # Show retry button after cancellation
            self.cancel_button.set_visible(False)
            self.retry_button.set_visible(True)
            self.continue_button.set_visible(False)
    
    def update_time_elapsed(self):
        """Update time elapsed display"""
        if self.start_time is None:
            return
        
        def _update():
            elapsed = time.time() - self.start_time
            minutes = int(elapsed // 60)
            seconds = int(elapsed % 60)
            self.time_label.set_text(f"Time elapsed: {minutes:02d}:{seconds:02d}")
            return True  # Continue timer
        
        GLib.timeout_add_seconds(1, _update)
    
    def on_start_installation(self, button):
        """Handle start installation button click"""
        # Hide start button
        button.set_visible(False)
        
        # Generate archinstall configuration
        try:
            self.installer_logger.log_user_action("start_installation", {
                'config_data_keys': list(self.config_data.keys())
            })
            self.generate_archinstall_config()
            self.start_installation()
        except Exception as e:
            logger.error(f"Failed to start installation: {e}")
            self.installer_logger.error(f"Installation start failed: {e}")
            
            # Handle error through error handler
            if self.error_handler:
                install_error = InstallationError(
                    message=f"Failed to start installation: {str(e)}",
                    installation_stage="preparation",
                    recoverable=True,
                    original_exception=e
                )
                self.handle_error(install_error, {'screen': 'progress', 'action': 'start_installation'})
            else:
                self.append_output(f"Error: Failed to start installation: {e}\n", "error")
                self.update_progress(InstallationStatus.FAILED)
    
    def generate_archinstall_config(self):
        """Generate archinstall configuration from GUI data"""
        try:
            from ...config.generator import ConfigGenerator
            from ...config.models import GUIConfig
        except ImportError:
            # Fallback for different import structure
            import sys
            import os
            sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'config'))
            from generator import ConfigGenerator
            from models import GUIConfig
        
        self.append_output("Generating installation configuration...\n", "progress")
        self.installer_logger.info("Generating archinstall configuration")
        
        try:
            # Create GUI config from collected data
            gui_config = GUIConfig.from_dict(self.config_data)
            
            # Generate archinstall config
            generator = ConfigGenerator()
            config = generator.generate_archinstall_config(gui_config)
            
            # Save config to temporary file
            config_dir = Path("/tmp/arch-gui-installer")
            config_dir.mkdir(exist_ok=True)
            self.config_file_path = str(config_dir / "config.json")
            
            generator.save_config_to_file(config, self.config_file_path)
            
            self.append_output(f"Configuration saved to {self.config_file_path}\n", "success")
            self.append_output("Starting archinstall process...\n\n", "info")
            self.installer_logger.info("Archinstall configuration generated successfully", {
                'config_file': self.config_file_path,
                'config_sections': list(config.get('config', {}).keys())
            })
            
        except Exception as e:
            self.installer_logger.error(f"Configuration generation failed: {e}")
            raise ConfigurationError(
                message=f"Failed to generate installation configuration: {str(e)}",
                config_section="archinstall_config",
                recoverable=True,
                original_exception=e
            )
    
    def start_installation(self):
        """Start the archinstall process in a separate thread"""
        self.start_time = time.time()
        self.update_time_elapsed()
        
        # Start installation in separate thread
        self.installation_thread = threading.Thread(
            target=self.run_archinstall,
            daemon=True
        )
        self.installation_thread.start()
        
        self.update_progress(InstallationStatus.PREPARING)
    
    def run_archinstall(self):
        """Run archinstall process and monitor output"""
        try:
            # Prepare archinstall command
            cmd = [
                "archinstall",
                "--config", self.config_file_path,
                "--silent"
            ]
            
            self.append_output(f"Running command: {' '.join(cmd)}\n", "command")
            self.installer_logger.info("Starting archinstall process", {
                'command': ' '.join(cmd),
                'config_file': self.config_file_path
            })
            
            # Start archinstall process
            self.installation_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            # Monitor output
            self.monitor_installation_output()
            
        except FileNotFoundError as e:
            error_msg = "archinstall command not found. Please ensure archinstall is installed."
            self.installer_logger.error(error_msg)
            self.handle_installation_error(
                InstallationError(
                    message=error_msg,
                    installation_stage="process_start",
                    recoverable=False,
                    original_exception=e
                )
            )
        except Exception as e:
            error_msg = f"Failed to start installation process: {str(e)}"
            self.installer_logger.error(error_msg)
            self.handle_installation_error(
                InstallationError(
                    message=error_msg,
                    installation_stage="process_start",
                    recoverable=True,
                    original_exception=e
                )
            )
    
    def monitor_installation_output(self):
        """Monitor archinstall output and update progress"""
        if not self.installation_process:
            return
        
        try:
            for line in iter(self.installation_process.stdout.readline, ''):
                if not line:
                    break
                
                # Process output line
                self.process_output_line(line.strip())
                
                # Check if process is still running
                if self.installation_process.poll() is not None:
                    break
            
            # Wait for process to complete
            return_code = self.installation_process.wait()
            
            self.installer_logger.info(f"Archinstall process completed with exit code: {return_code}")
            
            if return_code == 0:
                self.append_output("\nInstallation completed successfully!\n", "success")
                self.installer_logger.info("Installation completed successfully")
                self.update_progress(InstallationStatus.COMPLETED)
            else:
                error_msg = f"Installation failed with exit code {return_code}"
                self.append_output(f"\n{error_msg}\n", "error")
                self.installer_logger.error(error_msg, {
                    'exit_code': return_code,
                    'error_messages': self.error_messages
                })
                
                # Handle installation failure with error recovery
                self.handle_installation_error(
                    InstallationError(
                        message=error_msg,
                        installation_stage=self.get_current_installation_stage(),
                        exit_code=return_code,
                        recoverable=True,
                        details={
                            'error_messages': self.error_messages,
                            'installation_time': time.time() - self.start_time if self.start_time else 0
                        }
                    )
                )
                
        except Exception as e:
            error_msg = f"Error monitoring installation: {str(e)}"
            logger.error(error_msg)
            self.installer_logger.error(error_msg)
            self.handle_installation_error(
                InstallationError(
                    message=error_msg,
                    installation_stage="monitoring",
                    recoverable=True,
                    original_exception=e
                )
            )
    
    def process_output_line(self, line: str):
        """Process a single line of archinstall output"""
        if not line:
            return
        
        # Determine message type and update progress based on content
        line_lower = line.lower()
        
        # Check for errors and warnings first (highest priority)
        if "error" in line_lower or "failed" in line_lower:
            self.error_messages.append(line)
            self.append_output(f"{line}\n", "error")
        elif "warning" in line_lower:
            self.append_output(f"{line}\n", "warning")
        elif "success" in line_lower or "complete" in line_lower:
            self.append_output(f"{line}\n", "success")
        # Detect installation stages
        elif "partitioning" in line_lower or ("partition" in line_lower and "error" not in line_lower):
            self.update_progress(InstallationStatus.PARTITIONING)
            self.append_output(f"{line}\n", "progress")
        elif "installing base" in line_lower or "pacstrap" in line_lower:
            self.update_progress(InstallationStatus.INSTALLING_BASE)
            self.append_output(f"{line}\n", "progress")
        elif "installing packages" in line_lower or ("package" in line_lower and "error" not in line_lower):
            self.update_progress(InstallationStatus.INSTALLING_PACKAGES)
            self.append_output(f"{line}\n", "progress")
        elif "configuring" in line_lower or "configuration" in line_lower:
            self.update_progress(InstallationStatus.CONFIGURING_SYSTEM)
            self.append_output(f"{line}\n", "progress")
        elif "bootloader" in line_lower or "grub" in line_lower:
            self.update_progress(InstallationStatus.INSTALLING_BOOTLOADER)
            self.append_output(f"{line}\n", "progress")
        elif "post" in line_lower and "install" in line_lower:
            self.update_progress(InstallationStatus.POST_INSTALL)
            self.append_output(f"{line}\n", "progress")
        else:
            # Regular output
            self.append_output(f"{line}\n", "info")
    
    def on_cancel_clicked(self, button):
        """Handle cancel installation button click"""
        dialog = Adw.MessageDialog(
            transient_for=self.screen_manager.window,
            heading="Cancel Installation",
            body="Are you sure you want to cancel the installation? This will stop the process and you'll need to start over."
        )
        dialog.add_response("cancel", "Continue Installation")
        dialog.add_response("confirm", "Cancel Installation")
        dialog.set_response_appearance("confirm", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        
        dialog.connect("response", self.on_cancel_confirmation)
        dialog.present()
    
    def on_cancel_confirmation(self, dialog, response):
        """Handle cancel confirmation dialog response"""
        if response == "confirm":
            self.cancel_installation()
    
    def cancel_installation(self):
        """Cancel the running installation"""
        if self.installation_process and self.installation_process.poll() is None:
            self.append_output("\nCancelling installation...\n", "warning")
            self.installation_process.terminate()
            
            # Give process time to terminate gracefully
            try:
                self.installation_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.installation_process.kill()
                self.append_output("Installation process forcefully terminated.\n", "warning")
            
            self.update_progress(InstallationStatus.CANCELLED)
            self.append_output("Installation cancelled by user.\n", "warning")
    
    def on_retry_clicked(self, button):
        """Handle retry installation button click"""
        # Reset state
        self.installation_status = InstallationStatus.NOT_STARTED
        self.installation_process = None
        self.start_time = None
        self.error_messages.clear()
        
        # Clear output
        self.output_buffer.set_text("")
        self.append_output("Retrying installation...\n\n", "info")
        
        # Reset progress
        self.update_progress(InstallationStatus.NOT_STARTED, 0)
        
        # Start installation again
        try:
            self.generate_archinstall_config()
            self.start_installation()
        except Exception as e:
            logger.error(f"Failed to retry installation: {e}")
            self.append_output(f"Error: Failed to retry installation: {e}\n", "error")
            self.update_progress(InstallationStatus.FAILED)
    
    def on_continue_clicked(self, button):
        """Handle continue/reboot button click"""
        dialog = Adw.MessageDialog(
            transient_for=self.screen_manager.window,
            heading="Installation Complete",
            body="Installation completed successfully! The system will now reboot into your new Arch Linux installation with Hyprland desktop environment."
        )
        dialog.add_response("reboot", "Reboot Now")
        dialog.set_response_appearance("reboot", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("reboot")
        
        dialog.connect("response", self.on_reboot_confirmation)
        dialog.present()
    
    def on_reboot_confirmation(self, dialog, response):
        """Handle reboot confirmation dialog response"""
        if response == "reboot":
            self.append_output("Rebooting system...\n", "info")
            # Reboot the system
            subprocess.run(["reboot"], check=False)
    
    def handle_installation_error(self, error: InstallationError):
        """Handle installation errors with recovery options"""
        if self.error_handler:
            # Use error handler for comprehensive error handling
            context = {
                'screen': 'progress',
                'installation_stage': error.installation_stage,
                'recovery_attempts': self.recovery_attempts,
                'error_messages': self.error_messages,
                'config_file': self.config_file_path
            }
            
            recovery_success = self.error_handler.handle_error(error, context, auto_recover=True)
            
            if not recovery_success and self.recovery_attempts < self.max_recovery_attempts:
                # Show recovery options to user
                self.show_recovery_options(error)
            else:
                # Max attempts reached or no recovery possible
                self.update_progress(InstallationStatus.FAILED)
        else:
            # Fallback error handling
            self.append_output(f"Installation error: {error.message}\n", "error")
            self.update_progress(InstallationStatus.FAILED)
    
    def show_recovery_options(self, error: InstallationError):
        """Show recovery options dialog to user"""
        def show_dialog():
            dialog = Adw.MessageDialog(
                transient_for=self.screen_manager.window,
                heading="Installation Failed",
                body=f"The installation failed: {error.get_user_message()}\n\nWould you like to try again?"
            )
            
            dialog.add_response("retry", "Retry Installation")
            dialog.add_response("logs", "View Logs")
            dialog.add_response("abort", "Abort Installation")
            
            dialog.set_response_appearance("retry", Adw.ResponseAppearance.SUGGESTED)
            dialog.set_response_appearance("abort", Adw.ResponseAppearance.DESTRUCTIVE)
            dialog.set_default_response("retry")
            
            dialog.connect("response", lambda d, r: self.handle_recovery_response(d, r, error))
            dialog.present()
        
        GLib.idle_add(show_dialog)
    
    def handle_recovery_response(self, dialog, response, error):
        """Handle user response to recovery options"""
        if response == "retry":
            self.recovery_attempts += 1
            self.installer_logger.info(f"User chose to retry installation (attempt {self.recovery_attempts})")
            self.retry_installation()
        elif response == "logs":
            self.show_error_logs()
        elif response == "abort":
            self.installer_logger.info("User chose to abort installation")
            self.update_progress(InstallationStatus.FAILED)
    
    def retry_installation(self):
        """Retry the installation process"""
        # Reset state
        self.installation_status = InstallationStatus.NOT_STARTED
        self.installation_process = None
        self.start_time = None
        self.error_messages.clear()
        
        # Clear output and show retry message
        self.output_buffer.set_text("")
        self.append_output(f"Retrying installation (attempt {self.recovery_attempts + 1})...\n\n", "info")
        
        # Reset progress
        self.update_progress(InstallationStatus.NOT_STARTED, 0)
        
        # Start installation again
        try:
            self.generate_archinstall_config()
            self.start_installation()
        except Exception as e:
            self.installer_logger.error(f"Failed to retry installation: {e}")
            self.handle_installation_error(
                InstallationError(
                    message=f"Retry failed: {str(e)}",
                    installation_stage="retry",
                    recoverable=False,
                    original_exception=e
                )
            )
    
    def show_error_logs(self):
        """Show detailed error logs to user"""
        if self.error_handler:
            self.error_handler._show_log_viewer()
        else:
            # Fallback log display
            log_content = "\n".join(self.error_messages[-20:])  # Last 20 errors
            
            def show_dialog():
                dialog = Adw.MessageDialog(
                    transient_for=self.screen_manager.window,
                    heading="Installation Logs",
                    body=log_content if log_content else "No error logs available"
                )
                dialog.add_response("ok", "OK")
                dialog.present()
            
            GLib.idle_add(show_dialog)
    
    def get_current_installation_stage(self) -> str:
        """Get current installation stage as string"""
        stage_mapping = {
            InstallationStatus.PREPARING: "preparation",
            InstallationStatus.PARTITIONING: "partitioning",
            InstallationStatus.INSTALLING_BASE: "base_installation",
            InstallationStatus.INSTALLING_PACKAGES: "package_installation",
            InstallationStatus.CONFIGURING_SYSTEM: "system_configuration",
            InstallationStatus.INSTALLING_BOOTLOADER: "bootloader_installation",
            InstallationStatus.POST_INSTALL: "post_installation"
        }
        return stage_mapping.get(self.installation_status, "unknown")
    
    def on_screen_shown(self):
        """Called when screen is shown"""
        super().on_screen_shown()
        
        # Ensure we have all required configuration
        if not self.validate_configuration():
            self.show_configuration_error()
    
    def validate_configuration(self) -> bool:
        """Validate that we have all required configuration data"""
        required_keys = ["disk_config", "user_config", "network_config"]
        
        for key in required_keys:
            if key not in self.config_data:
                logger.error(f"Missing required configuration: {key}")
                self.installer_logger.error(f"Missing required configuration: {key}")
                return False
        
        return True
    
    def show_configuration_error(self):
        """Show configuration error dialog"""
        error = ConfigurationError(
            message="Installation configuration is incomplete. Please go back and complete all required steps.",
            config_section="validation",
            recoverable=True
        )
        
        if self.error_handler:
            self.handle_error(error, {'screen': 'progress', 'action': 'validation'})
        else:
            # Fallback dialog
            dialog = Adw.MessageDialog(
                transient_for=self.screen_manager.window,
                heading="Configuration Error",
                body="Installation configuration is incomplete. Please go back and complete all required steps."
            )
            dialog.add_response("back", "Go Back")
            dialog.set_default_response("back")
            
            dialog.connect("response", lambda d, r: self.screen_manager.go_back())
            dialog.present()