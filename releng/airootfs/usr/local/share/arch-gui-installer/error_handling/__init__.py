"""
Error handling and recovery system for Arch GUI Installer.

This module provides comprehensive error handling, logging, and recovery
mechanisms for all installer components.
"""

from .error_handler import ErrorHandler, setup_error_handling
from .logger import InstallerLogger, LogLevel, setup_logging, get_logger
from .recovery import RecoveryManager, RecoveryAction, RecoveryStrategy
from .exceptions import ErrorSeverity, ErrorCategory
from .exceptions import (
    InstallerError,
    NetworkError,
    HardwareError,
    ConfigurationError,
    InstallationError,
    ValidationError
)

__all__ = [
    'ErrorHandler',
    'setup_error_handling',
    'ErrorSeverity', 
    'ErrorCategory',
    'InstallerLogger',
    'LogLevel',
    'setup_logging',
    'get_logger',
    'RecoveryManager',
    'RecoveryAction',
    'RecoveryStrategy',
    'InstallerError',
    'NetworkError',
    'HardwareError',
    'ConfigurationError',
    'InstallationError',
    'ValidationError'
]