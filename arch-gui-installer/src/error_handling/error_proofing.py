#!/usr/bin/env python3
"""
Error-proofing system for Arch GUI Installer.

Provides proactive error prevention, automatic recovery, and fail-safe mechanisms.
"""

import os
import sys
import logging
import functools
import traceback
from typing import Any, Callable, Dict, List, Optional, Type, Union
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum

from .exceptions import (
    InstallerError, HardwareError, NetworkError, ValidationError,
    ConfigurationError, InstallationError
)
from .logger import get_logger

logger = get_logger()

class ErrorProofingLevel(Enum):
    """Error-proofing protection levels."""
    MINIMAL = "minimal"      # Basic error handling only
    STANDARD = "standard"    # Standard error-proofing
    AGGRESSIVE = "aggressive" # Maximum error prevention
    PARANOID = "paranoid"    # Extreme error-proofing with multiple fallbacks

@dataclass
class ErrorProofingConfig:
    """Configuration for error-proofing system."""
    level: ErrorProofingLevel = ErrorProofingLevel.STANDARD
    auto_recovery: bool = True
    fail_safe_mode: bool = True
    backup_on_failure: bool = True
    max_retry_attempts: int = 3
    retry_delay_seconds: float = 1.0
    enable_logging: bool = True
    enable_user_prompts: bool = True

class ErrorProofingSystem:
    """Comprehensive error-proofing system."""
    
    def __init__(self, config: Optional[ErrorProofingConfig] = None):
        self.config = config or ErrorProofingConfig()
        self.error_history: List[Dict[str, Any]] = []
        self.recovery_attempts: Dict[str, int] = {}
        self.fail_safe_active = False
        
    def error_proof(self, 
                   operation_name: str,
                   expected_exceptions: Optional[List[Type[Exception]]] = None,
                   fallback_function: Optional[Callable] = None,
                   critical: bool = False):
        """
        Decorator for error-proofing functions.
        
        Args:
            operation_name: Name of the operation for logging
            expected_exceptions: List of expected exception types
            fallback_function: Function to call if main function fails
            critical: Whether this is a critical operation
        """
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                return self._execute_with_error_proofing(
                    func, operation_name, expected_exceptions, 
                    fallback_function, critical, *args, **kwargs
                )
            return wrapper
        return decorator
    
    def _execute_with_error_proofing(self,
                                   func: Callable,
                                   operation_name: str,
                                   expected_exceptions: Optional[List[Type[Exception]]],
                                   fallback_function: Optional[Callable],
                                   critical: bool,
                                   *args, **kwargs) -> Any:
        """Execute function with comprehensive error-proofing."""
        
        attempt_count = 0
        max_attempts = self.config.max_retry_attempts if not critical else self.config.max_retry_attempts * 2
        
        while attempt_count < max_attempts:
            try:
                # Pre-execution validation
                if self.config.level in [ErrorProofingLevel.AGGRESSIVE, ErrorProofingLevel.PARANOID]:
                    self._pre_execution_checks(operation_name, func, args, kwargs)
                
                # Execute the function
                result = func(*args, **kwargs)
                
                # Post-execution validation
                if self.config.level == ErrorProofingLevel.PARANOID:
                    self._post_execution_checks(operation_name, result)
                
                # Reset retry count on success
                if operation_name in self.recovery_attempts:
                    del self.recovery_attempts[operation_name]
                
                return result
                
            except Exception as e:
                attempt_count += 1
                self._handle_execution_error(
                    e, operation_name, attempt_count, max_attempts,
                    expected_exceptions, fallback_function, critical
                )
                
                if attempt_count >= max_attempts:
                    # Final attempt failed
                    if fallback_function:
                        logger.warning(f"Executing fallback for {operation_name}")
                        try:
                            return fallback_function(*args, **kwargs)
                        except Exception as fallback_error:
                            logger.error(f"Fallback also failed for {operation_name}: {fallback_error}")
                    
                    # If critical operation, activate fail-safe mode
                    if critical:
                        self._activate_fail_safe_mode(operation_name, e)
                    
                    raise e
                
                # Wait before retry
                if self.config.retry_delay_seconds > 0:
                    import time
                    time.sleep(self.config.retry_delay_seconds * attempt_count)
    
    def _pre_execution_checks(self, operation_name: str, func: Callable, args: tuple, kwargs: dict):
        """Perform pre-execution validation checks."""
        try:
            # Check system resources
            self._check_system_resources()
            
            # Validate function arguments
            self._validate_function_arguments(func, args, kwargs)
            
            # Check for known problematic conditions
            self._check_problematic_conditions(operation_name)
            
        except Exception as e:
            logger.warning(f"Pre-execution check failed for {operation_name}: {e}")
            if self.config.level == ErrorProofingLevel.PARANOID:
                raise ValidationError(f"Pre-execution validation failed: {e}")
    
    def _post_execution_checks(self, operation_name: str, result: Any):
        """Perform post-execution validation checks."""
        try:
            # Validate result is not None for critical operations
            if result is None and "critical" in operation_name.lower():
                logger.warning(f"Critical operation {operation_name} returned None")
            
            # Check system state after execution
            self._check_system_state()
            
        except Exception as e:
            logger.warning(f"Post-execution check failed for {operation_name}: {e}")
    
    def _handle_execution_error(self,
                              error: Exception,
                              operation_name: str,
                              attempt_count: int,
                              max_attempts: int,
                              expected_exceptions: Optional[List[Type[Exception]]],
                              fallback_function: Optional[Callable],
                              critical: bool):
        """Handle execution errors with appropriate recovery strategies."""
        
        # Log the error
        error_info = {
            'operation': operation_name,
            'attempt': attempt_count,
            'max_attempts': max_attempts,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'critical': critical,
            'traceback': traceback.format_exc()
        }
        
        self.error_history.append(error_info)
        self.recovery_attempts[operation_name] = attempt_count
        
        logger.error(f"Error in {operation_name} (attempt {attempt_count}/{max_attempts}): {error}")
        
        # Check if this is an expected error
        if expected_exceptions and any(isinstance(error, exc_type) for exc_type in expected_exceptions):
            logger.info(f"Expected error type in {operation_name}, attempting recovery")
        
        # Apply recovery strategies based on error type
        if isinstance(error, NetworkError):
            self._handle_network_error(error, operation_name)
        elif isinstance(error, HardwareError):
            self._handle_hardware_error(error, operation_name)
        elif isinstance(error, ConfigurationError):
            self._handle_configuration_error(error, operation_name)
        elif isinstance(error, ValidationError):
            self._handle_validation_error(error, operation_name)
        else:
            self._handle_generic_error(error, operation_name)
        
        # If we're not at max attempts, prepare for retry
        if attempt_count < max_attempts:
            logger.info(f"Retrying {operation_name} in {self.config.retry_delay_seconds * attempt_count} seconds")
    
    def _handle_network_error(self, error: NetworkError, operation_name: str):
        """Handle network-related errors."""
        logger.info("Applying network error recovery strategies")
        
        # Try to restart NetworkManager
        try:
            import subprocess
            subprocess.run(['systemctl', 'restart', 'NetworkManager'], 
                         capture_output=True, timeout=30)
            logger.info("NetworkManager restarted")
        except Exception as e:
            logger.warning(f"Failed to restart NetworkManager: {e}")
    
    def _handle_hardware_error(self, error: HardwareError, operation_name: str):
        """Handle hardware-related errors."""
        logger.info("Applying hardware error recovery strategies")
        
        # Force hardware re-detection
        try:
            # Clear any cached hardware information
            if hasattr(self, '_hardware_cache'):
                delattr(self, '_hardware_cache')
            logger.info("Hardware cache cleared for re-detection")
        except Exception as e:
            logger.warning(f"Failed to clear hardware cache: {e}")
    
    def _handle_configuration_error(self, error: ConfigurationError, operation_name: str):
        """Handle configuration-related errors."""
        logger.info("Applying configuration error recovery strategies")
        
        # Try to reset to default configuration
        if self.config.auto_recovery:
            try:
                self._reset_to_default_config(operation_name)
            except Exception as e:
                logger.warning(f"Failed to reset configuration: {e}")
    
    def _handle_validation_error(self, error: ValidationError, operation_name: str):
        """Handle validation errors."""
        logger.info("Applying validation error recovery strategies")
        
        # For validation errors, we typically can't auto-recover
        # Log detailed information for debugging
        logger.error(f"Validation failed in {operation_name}: {error}")
    
    def _handle_generic_error(self, error: Exception, operation_name: str):
        """Handle generic errors."""
        logger.info("Applying generic error recovery strategies")
        
        # Force garbage collection to free memory
        import gc
        gc.collect()
        
        # Check if we're running out of resources
        self._check_system_resources()
    
    def _check_system_resources(self):
        """Check system resources and warn if low."""
        try:
            import psutil
            
            # Check memory
            memory = psutil.virtual_memory()
            if memory.percent > 90:
                logger.warning(f"High memory usage: {memory.percent}%")
                if self.config.level in [ErrorProofingLevel.AGGRESSIVE, ErrorProofingLevel.PARANOID]:
                    raise HardwareError("System memory critically low", "memory", recoverable=True)
            
            # Check disk space
            disk = psutil.disk_usage('/')
            if disk.percent > 95:
                logger.warning(f"High disk usage: {disk.percent}%")
                if self.config.level == ErrorProofingLevel.PARANOID:
                    raise HardwareError("System disk space critically low", "storage", recoverable=True)
                    
        except ImportError:
            # psutil not available, skip resource checks
            pass
        except Exception as e:
            logger.warning(f"Resource check failed: {e}")
    
    def _validate_function_arguments(self, func: Callable, args: tuple, kwargs: dict):
        """Validate function arguments."""
        try:
            # Basic validation - check for None values in critical arguments
            if args and any(arg is None for arg in args):
                logger.warning(f"Function {func.__name__} called with None arguments")
            
            # Check for empty strings in string arguments
            string_args = [arg for arg in args if isinstance(arg, str)]
            if any(not arg.strip() for arg in string_args):
                logger.warning(f"Function {func.__name__} called with empty string arguments")
                
        except Exception as e:
            logger.warning(f"Argument validation failed: {e}")
    
    def _check_problematic_conditions(self, operation_name: str):
        """Check for known problematic conditions."""
        try:
            # Check if we've had recent failures for this operation
            recent_failures = self.recovery_attempts.get(operation_name, 0)
            if recent_failures > 2:
                logger.warning(f"Operation {operation_name} has failed {recent_failures} times recently")
            
            # Check system load
            try:
                load_avg = os.getloadavg()[0]  # 1-minute load average
                cpu_count = os.cpu_count() or 1
                if load_avg > cpu_count * 2:
                    logger.warning(f"High system load: {load_avg} (CPU count: {cpu_count})")
            except (AttributeError, OSError):
                pass  # getloadavg not available on all systems
                
        except Exception as e:
            logger.warning(f"Problematic condition check failed: {e}")
    
    def _check_system_state(self):
        """Check overall system state."""
        try:
            # Check if critical processes are running
            critical_processes = ['NetworkManager']
            
            import subprocess
            for process in critical_processes:
                try:
                    result = subprocess.run(['pgrep', process], 
                                          capture_output=True, text=True, timeout=5)
                    if result.returncode != 0:
                        logger.warning(f"Critical process not running: {process}")
                except subprocess.TimeoutExpired:
                    logger.warning(f"Timeout checking process: {process}")
                except Exception as e:
                    logger.warning(f"Failed to check process {process}: {e}")
                    
        except Exception as e:
            logger.warning(f"System state check failed: {e}")
    
    def _reset_to_default_config(self, operation_name: str):
        """Reset configuration to defaults for recovery."""
        logger.info(f"Resetting configuration for {operation_name}")
        
        # This would reset specific configurations based on the operation
        # For now, just log the attempt
        logger.info(f"Configuration reset attempted for {operation_name}")
    
    def _activate_fail_safe_mode(self, operation_name: str, error: Exception):
        """Activate fail-safe mode for critical failures."""
        if self.fail_safe_active:
            return  # Already in fail-safe mode
        
        self.fail_safe_active = True
        logger.critical(f"Activating fail-safe mode due to critical failure in {operation_name}: {error}")
        
        # Implement fail-safe measures
        try:
            # 1. Save current state
            self._save_emergency_state()
            
            # 2. Switch to minimal functionality mode
            self._enable_minimal_mode()
            
            # 3. Notify user
            if self.config.enable_user_prompts:
                self._notify_user_fail_safe()
                
        except Exception as e:
            logger.critical(f"Failed to activate fail-safe mode: {e}")
    
    def _save_emergency_state(self):
        """Save current state for emergency recovery."""
        try:
            import json
            import tempfile
            from datetime import datetime
            
            emergency_state = {
                'timestamp': datetime.now().isoformat(),
                'error_history': self.error_history[-10:],  # Last 10 errors
                'recovery_attempts': self.recovery_attempts.copy(),
                'config': {
                    'level': self.config.level.value,
                    'auto_recovery': self.config.auto_recovery,
                    'fail_safe_mode': self.config.fail_safe_mode
                }
            }
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', 
                                           prefix='arch-gui-installer-emergency-', 
                                           delete=False) as f:
                json.dump(emergency_state, f, indent=2)
                logger.info(f"Emergency state saved to: {f.name}")
                
        except Exception as e:
            logger.error(f"Failed to save emergency state: {e}")
    
    def _enable_minimal_mode(self):
        """Enable minimal functionality mode."""
        logger.info("Enabling minimal functionality mode")
        
        # Set environment variables for minimal mode
        os.environ['ARCH_GUI_INSTALLER_MINIMAL_MODE'] = '1'
        os.environ['GTK_DEBUG'] = ''  # Disable GTK debugging
        
        # Reduce logging level to reduce I/O
        logging.getLogger().setLevel(logging.WARNING)
    
    def _notify_user_fail_safe(self):
        """Notify user that fail-safe mode is active."""
        try:
            # Try to show a simple notification
            message = ("Arch GUI Installer has entered fail-safe mode due to critical errors. "
                      "Some features may be limited. Check logs for details.")
            
            # Try to use notify-send if available
            import subprocess
            try:
                subprocess.run(['notify-send', 'Arch GUI Installer', message], 
                             timeout=5, capture_output=True)
            except (subprocess.TimeoutExpired, FileNotFoundError):
                # Fallback to console output
                print(f"\n⚠️  FAIL-SAFE MODE ACTIVE: {message}\n")
                
        except Exception as e:
            logger.error(f"Failed to notify user of fail-safe mode: {e}")
    
    @contextmanager
    def safe_operation(self, operation_name: str, critical: bool = False):
        """Context manager for safe operations."""
        logger.info(f"Starting safe operation: {operation_name}")
        
        try:
            # Pre-operation checks
            if self.config.level in [ErrorProofingLevel.AGGRESSIVE, ErrorProofingLevel.PARANOID]:
                self._check_system_resources()
            
            yield
            
            logger.info(f"Safe operation completed: {operation_name}")
            
        except Exception as e:
            logger.error(f"Safe operation failed: {operation_name}: {e}")
            
            # Handle the error
            self._handle_execution_error(
                e, operation_name, 1, 1, None, None, critical
            )
            
            if critical:
                self._activate_fail_safe_mode(operation_name, e)
            
            raise
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics and system health information."""
        total_errors = len(self.error_history)
        
        if total_errors == 0:
            return {
                'total_errors': 0,
                'error_rate': 0.0,
                'most_common_errors': [],
                'system_health': 'excellent'
            }
        
        # Count error types
        error_types = {}
        for error in self.error_history:
            error_type = error['error_type']
            error_types[error_type] = error_types.get(error_type, 0) + 1
        
        # Calculate error rate (errors per operation)
        total_operations = len(set(error['operation'] for error in self.error_history))
        error_rate = total_errors / max(total_operations, 1)
        
        # Determine system health
        if error_rate < 0.1:
            health = 'excellent'
        elif error_rate < 0.3:
            health = 'good'
        elif error_rate < 0.5:
            health = 'fair'
        else:
            health = 'poor'
        
        return {
            'total_errors': total_errors,
            'error_rate': error_rate,
            'most_common_errors': sorted(error_types.items(), key=lambda x: x[1], reverse=True)[:5],
            'system_health': health,
            'fail_safe_active': self.fail_safe_active,
            'active_recovery_attempts': len(self.recovery_attempts)
        }

# Global error-proofing system instance
_error_proofing_system = None

def get_error_proofing_system(config: Optional[ErrorProofingConfig] = None) -> ErrorProofingSystem:
    """Get the global error-proofing system instance."""
    global _error_proofing_system
    if _error_proofing_system is None:
        _error_proofing_system = ErrorProofingSystem(config)
    return _error_proofing_system

def error_proof(operation_name: str, 
               expected_exceptions: Optional[List[Type[Exception]]] = None,
               fallback_function: Optional[Callable] = None,
               critical: bool = False):
    """Decorator for error-proofing functions."""
    system = get_error_proofing_system()
    return system.error_proof(operation_name, expected_exceptions, fallback_function, critical)

def safe_operation(operation_name: str, critical: bool = False):
    """Context manager for safe operations."""
    system = get_error_proofing_system()
    return system.safe_operation(operation_name, critical)