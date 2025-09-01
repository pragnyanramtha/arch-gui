"""
Central error handling system for the Arch GUI Installer.

Provides comprehensive error handling, user-friendly error dialogs,
and integration with recovery mechanisms.
"""

import gi
import traceback
from typing import Optional, Dict, Any, Callable, List
from pathlib import Path

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib

from .exceptions import (
    InstallerError, NetworkError, HardwareError, ConfigurationError,
    InstallationError, ValidationError, ErrorSeverity, ErrorCategory
)
from .logger import get_logger, InstallerLogger
from .recovery import RecoveryManager, RecoveryStrategy, RecoveryAction


class ErrorHandler:
    """Central error handling system"""
    
    def __init__(self, parent_window: Optional[Gtk.Window] = None):
        self.parent_window = parent_window
        self.logger = get_logger()
        self.recovery_manager = RecoveryManager()
        self.error_callbacks: Dict[str, List[Callable]] = {}
        self.suppress_dialogs = False
        
        # Error message templates
        self.error_templates = self._initialize_error_templates()
        
        # Set up global exception handler
        self._setup_global_exception_handler()
    
    def _initialize_error_templates(self) -> Dict[str, Dict[str, str]]:
        """Initialize user-friendly error message templates"""
        return {
            ErrorCategory.NETWORK.value: {
                'title': 'Network Connection Error',
                'icon': 'network-error-symbolic',
                'generic_message': 'A network connection error occurred. Please check your internet connection and try again.',
                'suggestions': [
                    'Check your network cable or WiFi connection',
                    'Verify your network settings',
                    'Try connecting to a different network',
                    'Contact your network administrator if the problem persists'
                ]
            },
            ErrorCategory.HARDWARE.value: {
                'title': 'Hardware Detection Error',
                'icon': 'computer-fail-symbolic',
                'generic_message': 'There was an issue detecting or configuring your hardware.',
                'suggestions': [
                    'Ensure all hardware is properly connected',
                    'Try using different USB ports',
                    'Check for hardware compatibility issues',
                    'Consider using manual configuration options'
                ]
            },
            ErrorCategory.CONFIGURATION.value: {
                'title': 'Configuration Error',
                'icon': 'preferences-system-symbolic',
                'generic_message': 'There was an error with the installation configuration.',
                'suggestions': [
                    'Review your configuration settings',
                    'Try using default settings',
                    'Check for invalid input values',
                    'Restart the configuration process'
                ]
            },
            ErrorCategory.INSTALLATION.value: {
                'title': 'Installation Error',
                'icon': 'system-software-install-symbolic',
                'generic_message': 'An error occurred during the installation process.',
                'suggestions': [
                    'Check available disk space',
                    'Verify network connectivity',
                    'Try the installation again',
                    'Check the installation logs for details'
                ]
            },
            ErrorCategory.VALIDATION.value: {
                'title': 'Input Validation Error',
                'icon': 'dialog-warning-symbolic',
                'generic_message': 'The information you entered is not valid.',
                'suggestions': [
                    'Check the format of your input',
                    'Ensure all required fields are filled',
                    'Follow the provided input guidelines',
                    'Try different values if the current ones are invalid'
                ]
            },
            ErrorCategory.FILESYSTEM.value: {
                'title': 'Filesystem Error',
                'icon': 'drive-harddisk-symbolic',
                'generic_message': 'An error occurred while accessing the filesystem.',
                'suggestions': [
                    'Check disk space availability',
                    'Verify disk permissions',
                    'Try a different storage location',
                    'Check for disk errors or corruption'
                ]
            },
            ErrorCategory.SYSTEM.value: {
                'title': 'System Error',
                'icon': 'computer-fail-symbolic',
                'generic_message': 'A system error occurred.',
                'suggestions': [
                    'Try restarting the installer',
                    'Check system resources (memory, disk space)',
                    'Review system logs for more information',
                    'Contact support if the problem persists'
                ]
            }
        }
    
    def _setup_global_exception_handler(self):
        """Set up global exception handler for uncaught exceptions"""
        import sys
        
        def handle_exception(exc_type, exc_value, exc_traceback):
            if issubclass(exc_type, KeyboardInterrupt):
                # Allow keyboard interrupts to work normally
                sys.__excepthook__(exc_type, exc_value, exc_traceback)
                return
            
            # Log the uncaught exception
            self.logger.critical(
                f"Uncaught exception: {exc_type.__name__}: {exc_value}",
                extra={'traceback': ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))},
                exc_info=False
            )
            
            # Create installer error for uncaught exception
            error = InstallerError(
                message=f"Unexpected error: {exc_value}",
                category=ErrorCategory.SYSTEM,
                severity=ErrorSeverity.CRITICAL,
                recoverable=False,
                original_exception=exc_value
            )
            
            # Handle the error
            self.handle_error(error)
        
        sys.excepthook = handle_exception
    
    def handle_error(
        self,
        error: Exception,
        context: Optional[Dict[str, Any]] = None,
        show_dialog: bool = True,
        auto_recover: bool = True
    ) -> bool:
        """
        Handle an error with logging, recovery, and user notification.
        
        Returns:
            bool: True if error was recovered, False otherwise
        """
        # Convert to InstallerError if needed
        if not isinstance(error, InstallerError):
            installer_error = self._convert_to_installer_error(error)
        else:
            installer_error = error
        
        # Log the error
        self.logger.log_installer_error(installer_error, context)
        
        # Attempt automatic recovery if enabled
        recovery_attempted = False
        recovery_strategy = None
        
        if auto_recover and installer_error.recoverable:
            recovery_attempted, recovery_strategy = self.recovery_manager.handle_error(
                installer_error, context
            )
        
        # Show user dialog if not suppressed and recovery didn't succeed
        if show_dialog and not self.suppress_dialogs and not recovery_attempted:
            self._show_error_dialog(installer_error, recovery_strategy, context)
        
        # Trigger error callbacks
        self._trigger_error_callbacks(installer_error, context)
        
        return recovery_attempted
    
    def _convert_to_installer_error(self, error: Exception) -> InstallerError:
        """Convert generic exception to InstallerError"""
        error_message = str(error)
        error_type = type(error).__name__
        
        # Try to categorize based on exception type
        if 'network' in error_message.lower() or 'connection' in error_message.lower():
            return NetworkError(
                message=error_message,
                original_exception=error
            )
        elif 'hardware' in error_message.lower() or 'device' in error_message.lower():
            return HardwareError(
                message=error_message,
                original_exception=error
            )
        elif 'config' in error_message.lower() or 'validation' in error_message.lower():
            return ConfigurationError(
                message=error_message,
                original_exception=error
            )
        elif 'install' in error_message.lower():
            return InstallationError(
                message=error_message,
                original_exception=error
            )
        else:
            return InstallerError(
                message=f"{error_type}: {error_message}",
                category=ErrorCategory.SYSTEM,
                severity=ErrorSeverity.MEDIUM,
                original_exception=error
            )
    
    def _show_error_dialog(
        self,
        error: InstallerError,
        recovery_strategy: Optional[RecoveryStrategy] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        """Show user-friendly error dialog"""
        def show_dialog():
            template = self.error_templates.get(
                error.category.value,
                self.error_templates[ErrorCategory.SYSTEM.value]
            )
            
            # Create dialog
            dialog = Adw.MessageDialog(
                transient_for=self.parent_window,
                heading=template['title'],
                body=self._format_error_message(error, template)
            )
            
            # Add responses based on error severity and recovery options
            if error.severity == ErrorSeverity.CRITICAL:
                dialog.add_response("close", "Close Installer")
                dialog.set_response_appearance("close", Adw.ResponseAppearance.DESTRUCTIVE)
            else:
                dialog.add_response("ok", "OK")
                
                # Add recovery options if available
                if recovery_strategy:
                    if recovery_strategy.action == RecoveryAction.RETRY:
                        dialog.add_response("retry", "Try Again")
                        dialog.set_response_appearance("retry", Adw.ResponseAppearance.SUGGESTED)
                    elif recovery_strategy.action == RecoveryAction.USER_INTERVENTION:
                        dialog.add_response("manual", "Manual Fix")
                
                # Add details button for technical information
                dialog.add_response("details", "Show Details")
            
            dialog.connect("response", lambda d, r: self._handle_dialog_response(d, r, error, recovery_strategy, context))
            dialog.present()
        
        # Ensure dialog is shown on main thread
        GLib.idle_add(show_dialog)
    
    def _format_error_message(self, error: InstallerError, template: Dict[str, str]) -> str:
        """Format user-friendly error message"""
        message_parts = []
        
        # Main error message
        if hasattr(error, 'get_user_message'):
            message_parts.append(error.get_user_message())
        else:
            message_parts.append(template['generic_message'])
        
        # Add specific details if available
        if error.details:
            details = []
            for key, value in error.details.items():
                if key not in ['traceback', 'original_exception']:
                    details.append(f"{key}: {value}")
            
            if details:
                message_parts.append(f"\nDetails: {', '.join(details)}")
        
        # Add suggestions
        if template.get('suggestions'):
            suggestions = '\n'.join(f"• {suggestion}" for suggestion in template['suggestions'])
            message_parts.append(f"\nSuggestions:\n{suggestions}")
        
        return '\n'.join(message_parts)
    
    def _handle_dialog_response(
        self,
        dialog: Adw.MessageDialog,
        response: str,
        error: InstallerError,
        recovery_strategy: Optional[RecoveryStrategy],
        context: Optional[Dict[str, Any]]
    ):
        """Handle error dialog response"""
        if response == "close":
            # Critical error - close installer
            self.logger.info("User chose to close installer due to critical error")
            if self.parent_window:
                self.parent_window.close()
        
        elif response == "retry":
            # User wants to retry
            self.logger.info("User chose to retry after error")
            if recovery_strategy and recovery_strategy.callback:
                try:
                    recovery_strategy.callback(error, context)
                except Exception as e:
                    self.logger.error(f"Retry callback failed: {e}")
        
        elif response == "manual":
            # User wants manual intervention
            self.logger.info("User chose manual intervention")
            self._show_manual_intervention_dialog(error, context)
        
        elif response == "details":
            # Show technical details
            self._show_error_details_dialog(error)
    
    def _show_manual_intervention_dialog(
        self,
        error: InstallerError,
        context: Optional[Dict[str, Any]]
    ):
        """Show manual intervention guidance dialog"""
        def show_dialog():
            guidance = self._get_manual_intervention_guidance(error)
            
            dialog = Adw.MessageDialog(
                transient_for=self.parent_window,
                heading="Manual Intervention Required",
                body=guidance
            )
            
            dialog.add_response("ok", "OK")
            dialog.add_response("logs", "View Logs")
            
            dialog.connect("response", lambda d, r: self._handle_manual_dialog_response(d, r))
            dialog.present()
        
        GLib.idle_add(show_dialog)
    
    def _get_manual_intervention_guidance(self, error: InstallerError) -> str:
        """Get manual intervention guidance for specific error types"""
        if isinstance(error, NetworkError):
            return """To fix network issues manually:

1. Open a terminal (Ctrl+Alt+T)
2. Check network interfaces: ip link show
3. For WiFi: Use iwctl or nmcli to connect
4. For Ethernet: Check cable connections
5. Test connectivity: ping google.com

Once network is working, return to the installer."""
        
        elif isinstance(error, HardwareError):
            return """To fix hardware issues manually:

1. Check all hardware connections
2. Try different USB ports or cables
3. Verify hardware compatibility
4. Check system logs: journalctl -xe
5. Consider using conservative settings

Return to the installer once hardware is stable."""
        
        elif isinstance(error, InstallationError):
            return """To fix installation issues manually:

1. Check available disk space: df -h
2. Verify network connectivity
3. Check installation logs in /tmp/arch-gui-installer/logs/
4. Consider using manual archinstall
5. Free up disk space if needed

You may need to restart the installer."""
        
        else:
            return """To troubleshoot this issue:

1. Check the error logs for more details
2. Verify system requirements are met
3. Try restarting the installer
4. Consider using manual installation methods
5. Contact support if the problem persists"""
    
    def _handle_manual_dialog_response(self, dialog: Adw.MessageDialog, response: str):
        """Handle manual intervention dialog response"""
        if response == "logs":
            self._show_log_viewer()
    
    def _show_error_details_dialog(self, error: InstallerError):
        """Show technical error details dialog"""
        def show_dialog():
            details = self._format_error_details(error)
            
            dialog = Adw.MessageDialog(
                transient_for=self.parent_window,
                heading="Error Details",
                body=details
            )
            
            dialog.add_response("ok", "OK")
            dialog.add_response("copy", "Copy to Clipboard")
            dialog.add_response("logs", "View Logs")
            
            dialog.connect("response", lambda d, r: self._handle_details_dialog_response(d, r, details))
            dialog.present()
        
        GLib.idle_add(show_dialog)
    
    def _format_error_details(self, error: InstallerError) -> str:
        """Format technical error details"""
        details = []
        
        details.append(f"Error Type: {type(error).__name__}")
        details.append(f"Category: {error.category.value}")
        details.append(f"Severity: {error.severity.value}")
        details.append(f"Recoverable: {error.recoverable}")
        details.append(f"Message: {error.message}")
        
        if error.details:
            details.append("\nError Details:")
            for key, value in error.details.items():
                details.append(f"  {key}: {value}")
        
        if error.original_exception:
            details.append(f"\nOriginal Exception: {error.original_exception}")
        
        return '\n'.join(details)
    
    def _handle_details_dialog_response(self, dialog: Adw.MessageDialog, response: str, details: str):
        """Handle error details dialog response"""
        if response == "copy":
            # Copy details to clipboard
            clipboard = dialog.get_clipboard()
            clipboard.set_text(details, -1)
            self.logger.info("Error details copied to clipboard")
        
        elif response == "logs":
            self._show_log_viewer()
    
    def _show_log_viewer(self):
        """Show log viewer window"""
        def show_viewer():
            # Create log viewer window
            window = Gtk.Window()
            window.set_title("Installation Logs")
            window.set_default_size(800, 600)
            window.set_transient_for(self.parent_window)
            
            # Create scrolled text view
            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
            
            text_view = Gtk.TextView()
            text_view.set_editable(False)
            text_view.set_monospace(True)
            
            # Load recent logs
            log_content = self._get_recent_log_content()
            text_view.get_buffer().set_text(log_content, -1)
            
            scrolled.set_child(text_view)
            window.set_child(scrolled)
            
            window.present()
        
        GLib.idle_add(show_viewer)
    
    def _get_recent_log_content(self) -> str:
        """Get recent log content for display"""
        try:
            log_files = self.logger.get_log_files()
            content_parts = []
            
            # Add recent errors
            content_parts.append("=== RECENT ERRORS ===\n")
            recent_errors = self.logger.get_recent_errors(20)
            content_parts.extend(recent_errors)
            
            # Add general log content
            content_parts.append("\n\n=== GENERAL LOG ===\n")
            general_log = log_files.get('general')
            if general_log and general_log.exists():
                with open(general_log, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    # Get last 100 lines
                    recent_lines = lines[-100:] if len(lines) > 100 else lines
                    content_parts.extend(recent_lines)
            
            return ''.join(content_parts)
            
        except Exception as e:
            return f"Error loading logs: {e}"
    
    def _trigger_error_callbacks(self, error: InstallerError, context: Optional[Dict[str, Any]]):
        """Trigger registered error callbacks"""
        error_key = error.category.value
        callbacks = self.error_callbacks.get(error_key, []) + self.error_callbacks.get('all', [])
        
        for callback in callbacks:
            try:
                callback(error, context)
            except Exception as e:
                self.logger.error(f"Error callback failed: {e}")
    
    def register_error_callback(self, error_category: str, callback: Callable):
        """Register callback for specific error category"""
        if error_category not in self.error_callbacks:
            self.error_callbacks[error_category] = []
        self.error_callbacks[error_category].append(callback)
    
    def set_parent_window(self, window: Gtk.Window):
        """Set parent window for dialogs"""
        self.parent_window = window
    
    def suppress_dialogs(self, suppress: bool = True):
        """Suppress error dialogs (useful for batch operations)"""
        self.suppress_dialogs = suppress
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error handling statistics"""
        return {
            'recovery_stats': self.recovery_manager.get_recovery_statistics(),
            'registered_callbacks': {k: len(v) for k, v in self.error_callbacks.items()},
            'dialogs_suppressed': self.suppress_dialogs
        }


# Global error handler instance
_global_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """Get global error handler instance"""
    global _global_error_handler
    
    if _global_error_handler is None:
        _global_error_handler = ErrorHandler()
    
    return _global_error_handler


def setup_error_handling(parent_window: Optional[Gtk.Window] = None) -> ErrorHandler:
    """Set up global error handling"""
    global _global_error_handler
    
    _global_error_handler = ErrorHandler(parent_window)
    return _global_error_handler