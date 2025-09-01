"""
Custom exception classes for the Arch GUI Installer.

Provides specific exception types for different error categories
to enable targeted error handling and recovery.
"""

from typing import Optional, Dict, Any
from enum import Enum


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for classification"""
    NETWORK = "network"
    HARDWARE = "hardware"
    CONFIGURATION = "configuration"
    INSTALLATION = "installation"
    VALIDATION = "validation"
    SYSTEM = "system"
    USER_INPUT = "user_input"
    FILESYSTEM = "filesystem"


class InstallerError(Exception):
    """Base exception class for all installer errors"""
    
    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.SYSTEM,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        recoverable: bool = True,
        details: Optional[Dict[str, Any]] = None,
        original_exception: Optional[Exception] = None
    ):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.recoverable = recoverable
        self.details = details or {}
        self.original_exception = original_exception
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for logging/serialization"""
        return {
            'message': self.message,
            'category': self.category.value,
            'severity': self.severity.value,
            'recoverable': self.recoverable,
            'details': self.details,
            'original_exception': str(self.original_exception) if self.original_exception else None
        }
    
    def get_user_message(self) -> str:
        """Get user-friendly error message"""
        return self.message


class NetworkError(InstallerError):
    """Network-related errors"""
    
    def __init__(
        self,
        message: str,
        network_type: Optional[str] = None,
        device: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message,
            category=ErrorCategory.NETWORK,
            **kwargs
        )
        self.network_type = network_type
        self.device = device
        if network_type:
            self.details['network_type'] = network_type
        if device:
            self.details['device'] = device
    
    def get_user_message(self) -> str:
        """Get user-friendly network error message"""
        if self.network_type == "wifi":
            return f"WiFi connection failed: {self.message}"
        elif self.network_type == "ethernet":
            return f"Ethernet connection failed: {self.message}"
        else:
            return f"Network error: {self.message}"


class HardwareError(InstallerError):
    """Hardware detection and compatibility errors"""
    
    def __init__(
        self,
        message: str,
        hardware_component: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message,
            category=ErrorCategory.HARDWARE,
            **kwargs
        )
        self.hardware_component = hardware_component
        if hardware_component:
            self.details['hardware_component'] = hardware_component
    
    def get_user_message(self) -> str:
        """Get user-friendly hardware error message"""
        if self.hardware_component:
            return f"Hardware issue with {self.hardware_component}: {self.message}"
        else:
            return f"Hardware error: {self.message}"


class ConfigurationError(InstallerError):
    """Configuration validation and generation errors"""
    
    def __init__(
        self,
        message: str,
        config_section: Optional[str] = None,
        validation_errors: Optional[list] = None,
        **kwargs
    ):
        super().__init__(
            message,
            category=ErrorCategory.CONFIGURATION,
            **kwargs
        )
        self.config_section = config_section
        self.validation_errors = validation_errors or []
        if config_section:
            self.details['config_section'] = config_section
        if validation_errors:
            self.details['validation_errors'] = validation_errors
    
    def get_user_message(self) -> str:
        """Get user-friendly configuration error message"""
        if self.config_section:
            return f"Configuration error in {self.config_section}: {self.message}"
        else:
            return f"Configuration error: {self.message}"


class InstallationError(InstallerError):
    """Installation process errors"""
    
    def __init__(
        self,
        message: str,
        installation_stage: Optional[str] = None,
        exit_code: Optional[int] = None,
        **kwargs
    ):
        super().__init__(
            message,
            category=ErrorCategory.INSTALLATION,
            severity=ErrorSeverity.HIGH,
            **kwargs
        )
        self.installation_stage = installation_stage
        self.exit_code = exit_code
        if installation_stage:
            self.details['installation_stage'] = installation_stage
        if exit_code is not None:
            self.details['exit_code'] = exit_code
    
    def get_user_message(self) -> str:
        """Get user-friendly installation error message"""
        if self.installation_stage:
            return f"Installation failed during {self.installation_stage}: {self.message}"
        else:
            return f"Installation error: {self.message}"


class ValidationError(InstallerError):
    """Input validation errors"""
    
    def __init__(
        self,
        message: str,
        field_name: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message,
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.LOW,
            **kwargs
        )
        self.field_name = field_name
        if field_name:
            self.details['field_name'] = field_name
    
    def get_user_message(self) -> str:
        """Get user-friendly validation error message"""
        if self.field_name:
            return f"Invalid {self.field_name}: {self.message}"
        else:
            return f"Validation error: {self.message}"


class FilesystemError(InstallerError):
    """Filesystem and disk operation errors"""
    
    def __init__(
        self,
        message: str,
        path: Optional[str] = None,
        operation: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message,
            category=ErrorCategory.FILESYSTEM,
            **kwargs
        )
        self.path = path
        self.operation = operation
        if path:
            self.details['path'] = path
        if operation:
            self.details['operation'] = operation
    
    def get_user_message(self) -> str:
        """Get user-friendly filesystem error message"""
        if self.operation and self.path:
            return f"Failed to {self.operation} {self.path}: {self.message}"
        elif self.path:
            return f"Filesystem error with {self.path}: {self.message}"
        else:
            return f"Filesystem error: {self.message}"