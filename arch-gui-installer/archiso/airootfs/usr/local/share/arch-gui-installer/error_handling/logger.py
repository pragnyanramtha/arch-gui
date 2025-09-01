"""
Comprehensive logging system for the Arch GUI Installer.

Provides structured logging with multiple output formats and destinations
for troubleshooting and debugging.
"""

import logging
import logging.handlers
import json
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Union
from enum import Enum

from .exceptions import InstallerError, ErrorSeverity, ErrorCategory


class LogLevel(Enum):
    """Log levels with numeric values"""
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


class InstallerLogger:
    """Comprehensive logging system for the installer"""
    
    def __init__(
        self,
        name: str = "arch-gui-installer",
        log_dir: str = "/tmp/arch-gui-installer/logs",
        console_level: LogLevel = LogLevel.INFO,
        file_level: LogLevel = LogLevel.DEBUG,
        max_file_size: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5
    ):
        self.name = name
        self.log_dir = Path(log_dir)
        self.console_level = console_level
        self.file_level = file_level
        self.max_file_size = max_file_size
        self.backup_count = backup_count
        
        # Create log directory
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)  # Capture all levels
        
        # Clear any existing handlers
        self.logger.handlers.clear()
        
        # Set up handlers
        self._setup_console_handler()
        self._setup_file_handler()
        self._setup_error_file_handler()
        self._setup_json_handler()
        
        # Log startup
        self.info("Installer logging system initialized", {
            'log_dir': str(self.log_dir),
            'console_level': console_level.name,
            'file_level': file_level.name
        })
    
    def _setup_console_handler(self):
        """Set up console logging handler"""
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.console_level.value)
        
        # Console formatter with colors
        console_formatter = ColoredFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        
        self.logger.addHandler(console_handler)
    
    def _setup_file_handler(self):
        """Set up rotating file handler for general logs"""
        log_file = self.log_dir / "installer.log"
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=self.max_file_size,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(self.file_level.value)
        
        # File formatter with more detail
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        
        self.logger.addHandler(file_handler)
    
    def _setup_error_file_handler(self):
        """Set up separate file handler for errors only"""
        error_file = self.log_dir / "errors.log"
        
        error_handler = logging.handlers.RotatingFileHandler(
            error_file,
            maxBytes=self.max_file_size,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        
        # Error formatter with stack traces
        error_formatter = ErrorFormatter()
        error_handler.setFormatter(error_formatter)
        
        self.logger.addHandler(error_handler)
    
    def _setup_json_handler(self):
        """Set up JSON structured logging handler"""
        json_file = self.log_dir / "installer.json"
        
        json_handler = logging.handlers.RotatingFileHandler(
            json_file,
            maxBytes=self.max_file_size,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        json_handler.setLevel(logging.DEBUG)
        
        # JSON formatter
        json_formatter = JsonFormatter()
        json_handler.setFormatter(json_formatter)
        
        self.logger.addHandler(json_handler)
    
    def debug(self, message: str, extra: Optional[Dict[str, Any]] = None):
        """Log debug message"""
        self._log(LogLevel.DEBUG, message, extra)
    
    def info(self, message: str, extra: Optional[Dict[str, Any]] = None):
        """Log info message"""
        self._log(LogLevel.INFO, message, extra)
    
    def warning(self, message: str, extra: Optional[Dict[str, Any]] = None):
        """Log warning message"""
        self._log(LogLevel.WARNING, message, extra)
    
    def error(self, message: str, extra: Optional[Dict[str, Any]] = None, exc_info: bool = True):
        """Log error message"""
        self._log(LogLevel.ERROR, message, extra, exc_info=exc_info)
    
    def critical(self, message: str, extra: Optional[Dict[str, Any]] = None, exc_info: bool = True):
        """Log critical message"""
        self._log(LogLevel.CRITICAL, message, extra, exc_info=exc_info)
    
    def log_exception(self, exception: Exception, context: Optional[Dict[str, Any]] = None):
        """Log an exception with full context"""
        extra = {
            'exception_type': type(exception).__name__,
            'exception_message': str(exception),
            'context': context or {}
        }
        
        # Add installer-specific error details
        if isinstance(exception, InstallerError):
            extra.update({
                'error_category': exception.category.value,
                'error_severity': exception.severity.value,
                'recoverable': exception.recoverable,
                'error_details': exception.details
            })
        
        self.error(f"Exception occurred: {exception}", extra, exc_info=True)
    
    def log_installer_error(self, error: InstallerError, context: Optional[Dict[str, Any]] = None):
        """Log an installer-specific error"""
        extra = {
            'error_category': error.category.value,
            'error_severity': error.severity.value,
            'recoverable': error.recoverable,
            'error_details': error.details,
            'context': context or {}
        }
        
        level = self._severity_to_log_level(error.severity)
        self._log(level, f"Installer error: {error.message}", extra, exc_info=True)
    
    def log_recovery_attempt(self, error: InstallerError, recovery_action: str, success: bool):
        """Log a recovery attempt"""
        extra = {
            'original_error': error.message,
            'error_category': error.category.value,
            'recovery_action': recovery_action,
            'recovery_success': success
        }
        
        if success:
            self.info(f"Recovery successful: {recovery_action}", extra)
        else:
            self.warning(f"Recovery failed: {recovery_action}", extra)
    
    def log_user_action(self, action: str, details: Optional[Dict[str, Any]] = None):
        """Log user actions for audit trail"""
        extra = {
            'action_type': 'user_action',
            'action': action,
            'details': details or {}
        }
        self.info(f"User action: {action}", extra)
    
    def log_system_state(self, state: Dict[str, Any]):
        """Log system state information"""
        extra = {
            'log_type': 'system_state',
            'state': state
        }
        self.info("System state snapshot", extra)
    
    def _log(self, level: LogLevel, message: str, extra: Optional[Dict[str, Any]] = None, exc_info: bool = False):
        """Internal logging method"""
        # Add timestamp and session info to extra data
        log_extra = {
            'timestamp': datetime.now().isoformat(),
            'session_id': getattr(self, 'session_id', 'unknown'),
            **(extra or {})
        }
        
        self.logger.log(level.value, message, extra=log_extra, exc_info=exc_info)
    
    def _severity_to_log_level(self, severity: ErrorSeverity) -> LogLevel:
        """Convert error severity to log level"""
        mapping = {
            ErrorSeverity.LOW: LogLevel.WARNING,
            ErrorSeverity.MEDIUM: LogLevel.ERROR,
            ErrorSeverity.HIGH: LogLevel.ERROR,
            ErrorSeverity.CRITICAL: LogLevel.CRITICAL
        }
        return mapping.get(severity, LogLevel.ERROR)
    
    def set_session_id(self, session_id: str):
        """Set session ID for tracking"""
        self.session_id = session_id
        self.info(f"Session started: {session_id}")
    
    def get_log_files(self) -> Dict[str, Path]:
        """Get paths to all log files"""
        return {
            'general': self.log_dir / "installer.log",
            'errors': self.log_dir / "errors.log",
            'json': self.log_dir / "installer.json"
        }
    
    def get_recent_errors(self, count: int = 10) -> list:
        """Get recent error messages from log"""
        errors = []
        error_file = self.log_dir / "errors.log"
        
        if error_file.exists():
            try:
                with open(error_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    # Get last 'count' lines
                    recent_lines = lines[-count:] if len(lines) > count else lines
                    errors = [line.strip() for line in recent_lines if line.strip()]
            except Exception as e:
                self.warning(f"Failed to read recent errors: {e}")
        
        return errors


class ColoredFormatter(logging.Formatter):
    """Colored console formatter"""
    
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'       # Reset
    }
    
    def format(self, record):
        log_color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        record.levelname = f"{log_color}{record.levelname}{self.COLORS['RESET']}"
        return super().format(record)


class ErrorFormatter(logging.Formatter):
    """Formatter for error logs with stack traces"""
    
    def format(self, record):
        # Standard formatting
        formatted = super().format(record)
        
        # Add stack trace if available
        if record.exc_info:
            formatted += '\n' + ''.join(traceback.format_exception(*record.exc_info))
        
        # Add extra context if available
        if hasattr(record, 'context') and record.context:
            formatted += f"\nContext: {json.dumps(record.context, indent=2)}"
        
        return formatted


class JsonFormatter(logging.Formatter):
    """JSON formatter for structured logging"""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info and record.exc_info[0] is not None:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': ''.join(traceback.format_exception(*record.exc_info))
            }
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created',
                          'msecs', 'relativeCreated', 'thread', 'threadName',
                          'processName', 'process', 'getMessage', 'exc_info',
                          'exc_text', 'stack_info']:
                log_entry[key] = value
        
        return json.dumps(log_entry, default=str)


# Global logger instance
_global_logger: Optional[InstallerLogger] = None


def get_logger(name: Optional[str] = None) -> InstallerLogger:
    """Get global logger instance"""
    global _global_logger
    
    if _global_logger is None:
        _global_logger = InstallerLogger(name or "arch-gui-installer")
    
    return _global_logger


def setup_logging(
    log_dir: str = "/tmp/arch-gui-installer/logs",
    console_level: LogLevel = LogLevel.INFO,
    file_level: LogLevel = LogLevel.DEBUG
) -> InstallerLogger:
    """Set up global logging configuration"""
    global _global_logger
    
    _global_logger = InstallerLogger(
        log_dir=log_dir,
        console_level=console_level,
        file_level=file_level
    )
    
    return _global_logger