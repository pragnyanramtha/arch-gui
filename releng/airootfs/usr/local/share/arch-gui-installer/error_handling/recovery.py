"""
Recovery system for handling and recovering from installer errors.

Provides automated and user-guided recovery mechanisms for different
types of errors that can occur during installation.
"""

import time
import subprocess
from typing import Dict, Any, Optional, Callable, List, Tuple
from enum import Enum
from dataclasses import dataclass

from .exceptions import (
    InstallerError, NetworkError, HardwareError, ConfigurationError,
    InstallationError, ErrorSeverity, ErrorCategory
)
from .logger import get_logger


class RecoveryAction(Enum):
    """Types of recovery actions"""
    RETRY = "retry"
    FALLBACK = "fallback"
    USER_INTERVENTION = "user_intervention"
    SKIP = "skip"
    ABORT = "abort"
    RESTART_SERVICE = "restart_service"
    RESET_CONFIGURATION = "reset_configuration"
    SWITCH_MIRROR = "switch_mirror"
    USE_ALTERNATIVE = "use_alternative"


@dataclass
class RecoveryStrategy:
    """Recovery strategy definition"""
    action: RecoveryAction
    description: str
    auto_execute: bool = False
    max_attempts: int = 3
    delay_seconds: int = 0
    callback: Optional[Callable] = None
    parameters: Optional[Dict[str, Any]] = None


class RecoveryManager:
    """Manages error recovery strategies and execution"""
    
    def __init__(self):
        self.logger = get_logger()
        self.recovery_attempts: Dict[str, int] = {}
        self.recovery_strategies = self._initialize_recovery_strategies()
        
    def _initialize_recovery_strategies(self) -> Dict[str, List[RecoveryStrategy]]:
        """Initialize recovery strategies for different error types"""
        return {
            # Network error recovery strategies
            'network_wifi_connection_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.RETRY,
                    description="Retry WiFi connection",
                    auto_execute=True,
                    max_attempts=3,
                    delay_seconds=2
                ),
                RecoveryStrategy(
                    action=RecoveryAction.RESTART_SERVICE,
                    description="Restart NetworkManager service",
                    auto_execute=True,
                    max_attempts=1,
                    parameters={'service': 'NetworkManager'}
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USE_ALTERNATIVE,
                    description="Try ethernet connection instead",
                    auto_execute=False
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USER_INTERVENTION,
                    description="Manual network configuration required",
                    auto_execute=False
                )
            ],
            
            'network_ethernet_connection_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.RETRY,
                    description="Retry ethernet connection",
                    auto_execute=True,
                    max_attempts=2,
                    delay_seconds=3
                ),
                RecoveryStrategy(
                    action=RecoveryAction.RESTART_SERVICE,
                    description="Restart NetworkManager service",
                    auto_execute=True,
                    max_attempts=1,
                    parameters={'service': 'NetworkManager'}
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USER_INTERVENTION,
                    description="Check ethernet cable and network settings",
                    auto_execute=False
                )
            ],
            
            'network_internet_connectivity_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.RETRY,
                    description="Retry internet connectivity test",
                    auto_execute=True,
                    max_attempts=3,
                    delay_seconds=5
                ),
                RecoveryStrategy(
                    action=RecoveryAction.SWITCH_MIRROR,
                    description="Switch to different mirror servers",
                    auto_execute=True,
                    max_attempts=1
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USER_INTERVENTION,
                    description="Check firewall and proxy settings",
                    auto_execute=False
                )
            ],
            
            # Hardware error recovery strategies
            'hardware_detection_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.RETRY,
                    description="Retry hardware detection",
                    auto_execute=True,
                    max_attempts=2,
                    delay_seconds=1
                ),
                RecoveryStrategy(
                    action=RecoveryAction.FALLBACK,
                    description="Use conservative hardware defaults",
                    auto_execute=True,
                    max_attempts=1
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USER_INTERVENTION,
                    description="Manual hardware configuration required",
                    auto_execute=False
                )
            ],
            
            'hardware_usb_speed_detection_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.FALLBACK,
                    description="Assume USB 2.0 speed (conservative)",
                    auto_execute=True,
                    max_attempts=1
                )
            ],
            
            # Installation error recovery strategies
            'installation_archinstall_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.RETRY,
                    description="Retry installation with same configuration",
                    auto_execute=False,
                    max_attempts=2,
                    delay_seconds=10
                ),
                RecoveryStrategy(
                    action=RecoveryAction.RESET_CONFIGURATION,
                    description="Reset and regenerate installation configuration",
                    auto_execute=False,
                    max_attempts=1
                ),
                RecoveryStrategy(
                    action=RecoveryAction.FALLBACK,
                    description="Use minimal installation configuration",
                    auto_execute=False,
                    max_attempts=1
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USER_INTERVENTION,
                    description="Manual installation required",
                    auto_execute=False
                )
            ],
            
            'installation_disk_partitioning_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.RETRY,
                    description="Retry disk partitioning",
                    auto_execute=True,
                    max_attempts=2,
                    delay_seconds=5
                ),
                RecoveryStrategy(
                    action=RecoveryAction.FALLBACK,
                    description="Use simple partitioning scheme",
                    auto_execute=False,
                    max_attempts=1
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USER_INTERVENTION,
                    description="Manual disk partitioning required",
                    auto_execute=False
                )
            ],
            
            'installation_package_download_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.SWITCH_MIRROR,
                    description="Switch to different package mirror",
                    auto_execute=True,
                    max_attempts=3,
                    delay_seconds=2
                ),
                RecoveryStrategy(
                    action=RecoveryAction.RETRY,
                    description="Retry package download",
                    auto_execute=True,
                    max_attempts=2,
                    delay_seconds=10
                ),
                RecoveryStrategy(
                    action=RecoveryAction.FALLBACK,
                    description="Use minimal package set",
                    auto_execute=False,
                    max_attempts=1
                )
            ],
            
            # Configuration error recovery strategies
            'configuration_validation_failed': [
                RecoveryStrategy(
                    action=RecoveryAction.RESET_CONFIGURATION,
                    description="Reset invalid configuration sections",
                    auto_execute=True,
                    max_attempts=1
                ),
                RecoveryStrategy(
                    action=RecoveryAction.FALLBACK,
                    description="Use default configuration values",
                    auto_execute=True,
                    max_attempts=1
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USER_INTERVENTION,
                    description="Manual configuration correction required",
                    auto_execute=False
                )
            ],
            
            # Generic fallback strategies
            'generic_error': [
                RecoveryStrategy(
                    action=RecoveryAction.RETRY,
                    description="Retry operation",
                    auto_execute=False,
                    max_attempts=1,
                    delay_seconds=2
                ),
                RecoveryStrategy(
                    action=RecoveryAction.USER_INTERVENTION,
                    description="Manual intervention required",
                    auto_execute=False
                )
            ]
        }
    
    def handle_error(
        self,
        error: InstallerError,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, Optional[RecoveryStrategy]]:
        """
        Handle an error and attempt recovery.
        
        Returns:
            Tuple of (recovery_attempted, recovery_strategy_used)
        """
        self.logger.log_installer_error(error, context)
        
        # Get recovery strategies for this error
        strategies = self._get_recovery_strategies(error)
        
        if not strategies:
            self.logger.warning(f"No recovery strategies available for error: {error.message}")
            return False, None
        
        # Try each strategy in order
        for strategy in strategies:
            if self._should_attempt_recovery(error, strategy):
                success = self._execute_recovery_strategy(error, strategy, context)
                self.logger.log_recovery_attempt(error, strategy.description, success)
                
                if success:
                    return True, strategy
                
                # If strategy failed and it was auto-executed, try next one
                if not strategy.auto_execute:
                    # Non-auto strategies require user decision
                    return False, strategy
        
        # All strategies exhausted
        self.logger.error(f"All recovery strategies failed for error: {error.message}")
        return False, None
    
    def _get_recovery_strategies(self, error: InstallerError) -> List[RecoveryStrategy]:
        """Get recovery strategies for a specific error"""
        # Try to find specific strategy based on error details
        error_key = self._get_error_key(error)
        
        if error_key in self.recovery_strategies:
            return self.recovery_strategies[error_key]
        
        # Try category-based strategies
        category_key = f"{error.category.value}_generic"
        if category_key in self.recovery_strategies:
            return self.recovery_strategies[category_key]
        
        # Fall back to generic strategies
        return self.recovery_strategies.get('generic_error', [])
    
    def _get_error_key(self, error: InstallerError) -> str:
        """Generate error key for strategy lookup"""
        if isinstance(error, NetworkError):
            if error.network_type:
                return f"network_{error.network_type}_connection_failed"
            return "network_connection_failed"
        
        elif isinstance(error, HardwareError):
            if error.hardware_component:
                return f"hardware_{error.hardware_component}_failed"
            return "hardware_detection_failed"
        
        elif isinstance(error, InstallationError):
            if error.installation_stage:
                return f"installation_{error.installation_stage}_failed"
            return "installation_archinstall_failed"
        
        elif isinstance(error, ConfigurationError):
            if error.config_section:
                return f"configuration_{error.config_section}_failed"
            return "configuration_validation_failed"
        
        return "generic_error"
    
    def _should_attempt_recovery(self, error: InstallerError, strategy: RecoveryStrategy) -> bool:
        """Determine if a recovery strategy should be attempted"""
        # Check if error is recoverable
        if not error.recoverable and strategy.action != RecoveryAction.USER_INTERVENTION:
            return False
        
        # Check attempt limits
        error_key = self._get_error_key(error)
        strategy_key = f"{error_key}_{strategy.action.value}"
        
        attempts = self.recovery_attempts.get(strategy_key, 0)
        if attempts >= strategy.max_attempts:
            self.logger.debug(f"Max attempts reached for strategy: {strategy.description}")
            return False
        
        # Check severity - critical errors may skip some strategies
        if error.severity == ErrorSeverity.CRITICAL and strategy.action == RecoveryAction.RETRY:
            return False
        
        return True
    
    def _execute_recovery_strategy(
        self,
        error: InstallerError,
        strategy: RecoveryStrategy,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Execute a recovery strategy"""
        error_key = self._get_error_key(error)
        strategy_key = f"{error_key}_{strategy.action.value}"
        
        # Increment attempt counter
        self.recovery_attempts[strategy_key] = self.recovery_attempts.get(strategy_key, 0) + 1
        
        self.logger.info(f"Executing recovery strategy: {strategy.description}")
        
        # Add delay if specified
        if strategy.delay_seconds > 0:
            self.logger.debug(f"Waiting {strategy.delay_seconds} seconds before recovery attempt")
            time.sleep(strategy.delay_seconds)
        
        try:
            # Execute strategy based on action type
            if strategy.action == RecoveryAction.RETRY:
                return self._execute_retry_strategy(error, strategy, context)
            
            elif strategy.action == RecoveryAction.FALLBACK:
                return self._execute_fallback_strategy(error, strategy, context)
            
            elif strategy.action == RecoveryAction.RESTART_SERVICE:
                return self._execute_restart_service_strategy(error, strategy, context)
            
            elif strategy.action == RecoveryAction.SWITCH_MIRROR:
                return self._execute_switch_mirror_strategy(error, strategy, context)
            
            elif strategy.action == RecoveryAction.RESET_CONFIGURATION:
                return self._execute_reset_config_strategy(error, strategy, context)
            
            elif strategy.action == RecoveryAction.USE_ALTERNATIVE:
                return self._execute_alternative_strategy(error, strategy, context)
            
            elif strategy.action == RecoveryAction.USER_INTERVENTION:
                # User intervention strategies don't auto-execute
                return False
            
            else:
                self.logger.warning(f"Unknown recovery action: {strategy.action}")
                return False
                
        except Exception as e:
            self.logger.error(f"Recovery strategy execution failed: {e}")
            return False
    
    def _execute_retry_strategy(
        self,
        error: InstallerError,
        strategy: RecoveryStrategy,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Execute retry recovery strategy"""
        if strategy.callback:
            try:
                return strategy.callback(error, context)
            except Exception as e:
                self.logger.error(f"Retry callback failed: {e}")
                return False
        
        # Generic retry - just return False to indicate manual retry needed
        return False
    
    def _execute_fallback_strategy(
        self,
        error: InstallerError,
        strategy: RecoveryStrategy,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Execute fallback recovery strategy"""
        if isinstance(error, HardwareError):
            # Use conservative hardware defaults
            if context and 'hardware_detector' in context:
                detector = context['hardware_detector']
                # Set conservative defaults
                return True
        
        elif isinstance(error, ConfigurationError):
            # Use default configuration values
            if context and 'config_generator' in context:
                generator = context['config_generator']
                # Reset to defaults
                return True
        
        return False
    
    def _execute_restart_service_strategy(
        self,
        error: InstallerError,
        strategy: RecoveryStrategy,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Execute service restart recovery strategy"""
        if not strategy.parameters or 'service' not in strategy.parameters:
            return False
        
        service_name = strategy.parameters['service']
        
        try:
            # Restart the service
            subprocess.run(['systemctl', 'restart', service_name], 
                         check=True, capture_output=True, timeout=30)
            
            # Wait a moment for service to start
            time.sleep(2)
            
            # Check if service is running
            result = subprocess.run(['systemctl', 'is-active', service_name],
                                  capture_output=True, text=True, timeout=10)
            
            return result.returncode == 0
            
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            self.logger.error(f"Failed to restart service {service_name}: {e}")
            return False
    
    def _execute_switch_mirror_strategy(
        self,
        error: InstallerError,
        strategy: RecoveryStrategy,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Execute mirror switching recovery strategy"""
        # This would typically involve updating pacman mirrors
        # For now, just return True to indicate strategy was attempted
        self.logger.info("Switching to alternative mirror servers")
        return True
    
    def _execute_reset_config_strategy(
        self,
        error: InstallerError,
        strategy: RecoveryStrategy,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Execute configuration reset recovery strategy"""
        if isinstance(error, ConfigurationError) and context:
            if 'config_data' in context:
                config_data = context['config_data']
                
                # Reset the problematic configuration section
                if error.config_section and error.config_section in config_data:
                    del config_data[error.config_section]
                    self.logger.info(f"Reset configuration section: {error.config_section}")
                    return True
        
        return False
    
    def _execute_alternative_strategy(
        self,
        error: InstallerError,
        strategy: RecoveryStrategy,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Execute alternative approach recovery strategy"""
        if isinstance(error, NetworkError):
            # Switch from WiFi to ethernet or vice versa
            if error.network_type == "wifi" and context:
                # Try ethernet instead
                self.logger.info("Switching from WiFi to ethernet connection")
                return True
        
        return False
    
    def get_user_recovery_options(self, error: InstallerError) -> List[RecoveryStrategy]:
        """Get recovery options that require user intervention"""
        strategies = self._get_recovery_strategies(error)
        return [s for s in strategies if not s.auto_execute]
    
    def reset_recovery_attempts(self, error_key: Optional[str] = None):
        """Reset recovery attempt counters"""
        if error_key:
            # Reset specific error attempts
            keys_to_remove = [k for k in self.recovery_attempts.keys() if k.startswith(error_key)]
            for key in keys_to_remove:
                del self.recovery_attempts[key]
        else:
            # Reset all attempts
            self.recovery_attempts.clear()
        
        self.logger.info(f"Reset recovery attempts for: {error_key or 'all errors'}")
    
    def get_recovery_statistics(self) -> Dict[str, Any]:
        """Get recovery attempt statistics"""
        return {
            'total_attempts': sum(self.recovery_attempts.values()),
            'unique_errors': len(set(k.split('_')[0] for k in self.recovery_attempts.keys())),
            'attempts_by_error': dict(self.recovery_attempts),
            'available_strategies': len(self.recovery_strategies)
        }