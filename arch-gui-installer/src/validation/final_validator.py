#!/usr/bin/env python3
"""
Final validation and error-proofing system for Arch GUI Installer.

Provides comprehensive validation of system state, configuration, and installation readiness.
"""

import os
import sys
import json
import logging
import subprocess
import tempfile
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)

class ValidationLevel(Enum):
    """Validation severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

@dataclass
class ValidationResult:
    """Result of a validation check."""
    check_name: str
    level: ValidationLevel
    passed: bool
    message: str
    details: Optional[Dict[str, Any]] = None
    fix_suggestion: Optional[str] = None

@dataclass
class SystemValidationReport:
    """Complete system validation report."""
    overall_status: bool
    total_checks: int
    passed_checks: int
    failed_checks: int
    critical_failures: int
    results: List[ValidationResult]
    timestamp: str
    system_info: Dict[str, Any]

class FinalValidator:
    """Comprehensive system validator for installation readiness."""
    
    def __init__(self):
        self.results: List[ValidationResult] = []
        
    def validate_system_readiness(self) -> SystemValidationReport:
        """
        Perform comprehensive system validation.
        
        Returns:
            SystemValidationReport: Complete validation report
        """
        logger.info("Starting comprehensive system validation")
        self.results.clear()
        
        # Core system validations
        self._validate_hardware_requirements()
        self._validate_network_connectivity()
        self._validate_storage_requirements()
        self._validate_memory_requirements()
        
        # Installation environment validations
        self._validate_archinstall_availability()
        self._validate_package_manager()
        self._validate_boot_environment()
        
        # GUI system validations
        self._validate_display_system()
        self._validate_gui_dependencies()
        self._validate_python_environment()
        
        # Configuration validations
        self._validate_installer_configuration()
        self._validate_file_permissions()
        self._validate_system_services()
        
        # Security validations
        self._validate_security_requirements()
        
        # Generate report
        return self._generate_report()
    
    def _validate_hardware_requirements(self):
        """Validate minimum hardware requirements."""
        try:
            # Check memory
            with open('/proc/meminfo', 'r') as f:
                for line in f:
                    if line.startswith('MemTotal:'):
                        mem_kb = int(line.split()[1])
                        mem_gb = mem_kb / (1024 * 1024)
                        
                        if mem_gb < 1:
                            self._add_result("hardware_memory", ValidationLevel.CRITICAL, False,
                                           f"Insufficient memory: {mem_gb:.1f}GB (minimum 1GB required)",
                                           fix_suggestion="Add more RAM or use a different installation method")
                        elif mem_gb < 2:
                            self._add_result("hardware_memory", ValidationLevel.WARNING, True,
                                           f"Low memory: {mem_gb:.1f}GB (2GB+ recommended)")
                        else:
                            self._add_result("hardware_memory", ValidationLevel.INFO, True,
                                           f"Memory sufficient: {mem_gb:.1f}GB")
                        break
            
            # Check CPU cores
            cpu_count = os.cpu_count() or 1
            if cpu_count < 1:
                self._add_result("hardware_cpu", ValidationLevel.ERROR, False,
                               "CPU detection failed")
            elif cpu_count == 1:
                self._add_result("hardware_cpu", ValidationLevel.WARNING, True,
                               "Single CPU core detected (may affect performance)")
            else:
                self._add_result("hardware_cpu", ValidationLevel.INFO, True,
                               f"CPU cores: {cpu_count}")
            
            # Check disk space
            statvfs = os.statvfs('/')
            free_space_gb = (statvfs.f_frsize * statvfs.f_bavail) / (1024**3)
            
            if free_space_gb < 0.5:
                self._add_result("hardware_storage", ValidationLevel.CRITICAL, False,
                               f"Insufficient disk space: {free_space_gb:.1f}GB (minimum 0.5GB required)",
                               fix_suggestion="Free up disk space or use a larger storage device")
            else:
                self._add_result("hardware_storage", ValidationLevel.INFO, True,
                               f"Available disk space: {free_space_gb:.1f}GB")
                
        except Exception as e:
            self._add_result("hardware_requirements", ValidationLevel.ERROR, False,
                           f"Hardware validation failed: {e}")
    
    def _validate_network_connectivity(self):
        """Validate network connectivity."""
        try:
            # Check if NetworkManager is available
            nm_available = subprocess.run(['which', 'nmcli'], 
                                        capture_output=True, text=True).returncode == 0
            
            if not nm_available:
                self._add_result("network_manager", ValidationLevel.ERROR, False,
                               "NetworkManager (nmcli) not available",
                               fix_suggestion="Install NetworkManager package")
                return
            
            # Check NetworkManager status
            result = subprocess.run(['nmcli', 'general', 'status'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode != 0:
                self._add_result("network_manager", ValidationLevel.WARNING, False,
                               "NetworkManager not running properly")
            else:
                self._add_result("network_manager", ValidationLevel.INFO, True,
                               "NetworkManager available and running")
            
            # Test internet connectivity
            try:
                result = subprocess.run(['ping', '-c', '1', '-W', '5', '8.8.8.8'],
                                      capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0:
                    self._add_result("network_connectivity", ValidationLevel.INFO, True,
                                   "Internet connectivity available")
                else:
                    self._add_result("network_connectivity", ValidationLevel.WARNING, False,
                                   "No internet connectivity (offline installation only)")
            except subprocess.TimeoutExpired:
                self._add_result("network_connectivity", ValidationLevel.WARNING, False,
                               "Network connectivity test timed out")
                
        except Exception as e:
            self._add_result("network_connectivity", ValidationLevel.ERROR, False,
                           f"Network validation failed: {e}")
    
    def _validate_storage_requirements(self):
        """Validate storage requirements for installation."""
        try:
            # Check available block devices
            result = subprocess.run(['lsblk', '-J'], capture_output=True, text=True, timeout=10)
            
            if result.returncode != 0:
                self._add_result("storage_detection", ValidationLevel.ERROR, False,
                               "Failed to detect storage devices")
                return
            
            try:
                lsblk_data = json.loads(result.stdout)
                devices = lsblk_data.get('blockdevices', [])
                
                suitable_devices = []
                for device in devices:
                    # Check for devices suitable for installation (>= 8GB)
                    if device.get('size'):
                        size_str = device['size']
                        # Parse size (e.g., "16G", "500M")
                        if 'G' in size_str:
                            size_gb = float(size_str.replace('G', ''))
                            if size_gb >= 8:
                                suitable_devices.append(device['name'])
                        elif 'T' in size_str:
                            suitable_devices.append(device['name'])
                
                if not suitable_devices:
                    self._add_result("storage_capacity", ValidationLevel.CRITICAL, False,
                                   "No suitable storage devices found (minimum 8GB required)",
                                   fix_suggestion="Connect a storage device with at least 8GB capacity")
                else:
                    self._add_result("storage_capacity", ValidationLevel.INFO, True,
                                   f"Suitable storage devices found: {', '.join(suitable_devices)}")
                    
            except json.JSONDecodeError:
                self._add_result("storage_detection", ValidationLevel.WARNING, False,
                               "Could not parse storage device information")
                
        except Exception as e:
            self._add_result("storage_requirements", ValidationLevel.ERROR, False,
                           f"Storage validation failed: {e}")
    
    def _validate_memory_requirements(self):
        """Validate memory requirements for GUI installer."""
        try:
            # Check available memory
            with open('/proc/meminfo', 'r') as f:
                mem_info = f.read()
            
            mem_available = None
            for line in mem_info.split('\n'):
                if line.startswith('MemAvailable:'):
                    mem_available = int(line.split()[1]) / 1024  # Convert to MB
                    break
            
            if mem_available is None:
                self._add_result("memory_available", ValidationLevel.WARNING, False,
                               "Could not determine available memory")
                return
            
            if mem_available < 256:
                self._add_result("memory_available", ValidationLevel.CRITICAL, False,
                               f"Insufficient available memory: {mem_available:.0f}MB (minimum 256MB required)",
                               fix_suggestion="Close other applications or add more RAM")
            elif mem_available < 512:
                self._add_result("memory_available", ValidationLevel.WARNING, True,
                               f"Low available memory: {mem_available:.0f}MB (512MB+ recommended)")
            else:
                self._add_result("memory_available", ValidationLevel.INFO, True,
                               f"Available memory: {mem_available:.0f}MB")
                
        except Exception as e:
            self._add_result("memory_requirements", ValidationLevel.ERROR, False,
                           f"Memory validation failed: {e}")
    
    def _validate_archinstall_availability(self):
        """Validate archinstall availability and functionality."""
        try:
            # Check if archinstall is available
            result = subprocess.run(['which', 'archinstall'], 
                                  capture_output=True, text=True)
            
            if result.returncode != 0:
                self._add_result("archinstall_binary", ValidationLevel.CRITICAL, False,
                               "archinstall command not found",
                               fix_suggestion="Install archinstall package")
                return
            
            # Check archinstall version
            result = subprocess.run(['archinstall', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                version = result.stdout.strip()
                self._add_result("archinstall_version", ValidationLevel.INFO, True,
                               f"archinstall version: {version}")
            else:
                self._add_result("archinstall_version", ValidationLevel.WARNING, False,
                               "Could not determine archinstall version")
            
            # Test archinstall configuration validation
            test_config = {
                "version": "2.5.0",
                "disk_layouts": {},
                "hostname": "test",
                "username": "test"
            }
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(test_config, f)
                test_config_path = f.name
            
            try:
                result = subprocess.run(['archinstall', '--config', test_config_path, '--dry-run'],
                                      capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    self._add_result("archinstall_functionality", ValidationLevel.INFO, True,
                                   "archinstall functionality verified")
                else:
                    self._add_result("archinstall_functionality", ValidationLevel.WARNING, False,
                                   "archinstall dry-run test failed")
            finally:
                os.unlink(test_config_path)
                
        except Exception as e:
            self._add_result("archinstall_availability", ValidationLevel.ERROR, False,
                           f"archinstall validation failed: {e}")
    
    def _validate_package_manager(self):
        """Validate package manager functionality."""
        try:
            # Check pacman availability
            result = subprocess.run(['which', 'pacman'], 
                                  capture_output=True, text=True)
            
            if result.returncode != 0:
                self._add_result("pacman_binary", ValidationLevel.CRITICAL, False,
                               "pacman not found")
                return
            
            # Test pacman database
            result = subprocess.run(['pacman', '-Q'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                package_count = len(result.stdout.strip().split('\n'))
                self._add_result("pacman_database", ValidationLevel.INFO, True,
                               f"Package database functional ({package_count} packages)")
            else:
                self._add_result("pacman_database", ValidationLevel.ERROR, False,
                               "Package database not accessible")
                
        except Exception as e:
            self._add_result("package_manager", ValidationLevel.ERROR, False,
                           f"Package manager validation failed: {e}")
    
    def _validate_boot_environment(self):
        """Validate boot environment and UEFI/BIOS setup."""
        try:
            # Check if running in UEFI mode
            uefi_path = Path('/sys/firmware/efi')
            if uefi_path.exists():
                self._add_result("boot_mode", ValidationLevel.INFO, True,
                               "UEFI boot mode detected")
                
                # Check EFI variables
                efi_vars_path = uefi_path / 'efivars'
                if efi_vars_path.exists() and list(efi_vars_path.iterdir()):
                    self._add_result("efi_variables", ValidationLevel.INFO, True,
                                   "EFI variables accessible")
                else:
                    self._add_result("efi_variables", ValidationLevel.WARNING, False,
                                   "EFI variables not accessible")
            else:
                self._add_result("boot_mode", ValidationLevel.INFO, True,
                               "BIOS/Legacy boot mode detected")
            
            # Check boot loader requirements
            if subprocess.run(['which', 'grub-install'], capture_output=True).returncode == 0:
                self._add_result("bootloader", ValidationLevel.INFO, True,
                               "GRUB bootloader available")
            else:
                self._add_result("bootloader", ValidationLevel.WARNING, False,
                               "GRUB bootloader not found")
                
        except Exception as e:
            self._add_result("boot_environment", ValidationLevel.ERROR, False,
                           f"Boot environment validation failed: {e}")
    
    def _validate_display_system(self):
        """Validate display system and Wayland/X11 setup."""
        try:
            # Check for Wayland compositor (sway)
            if subprocess.run(['which', 'sway'], capture_output=True).returncode == 0:
                self._add_result("wayland_compositor", ValidationLevel.INFO, True,
                               "Sway compositor available")
            else:
                self._add_result("wayland_compositor", ValidationLevel.ERROR, False,
                               "Sway compositor not found",
                               fix_suggestion="Install sway package")
            
            # Check display environment
            display_env = os.environ.get('DISPLAY')
            wayland_display = os.environ.get('WAYLAND_DISPLAY')
            
            if wayland_display:
                self._add_result("display_environment", ValidationLevel.INFO, True,
                               f"Wayland display: {wayland_display}")
            elif display_env:
                self._add_result("display_environment", ValidationLevel.INFO, True,
                               f"X11 display: {display_env}")
            else:
                self._add_result("display_environment", ValidationLevel.WARNING, False,
                               "No display environment detected")
                
        except Exception as e:
            self._add_result("display_system", ValidationLevel.ERROR, False,
                           f"Display system validation failed: {e}")
    
    def _validate_gui_dependencies(self):
        """Validate GUI toolkit dependencies."""
        try:
            # Check GTK4 availability
            try:
                import gi
                gi.require_version('Gtk', '4.0')
                gi.require_version('Adw', '1')
                from gi.repository import Gtk, Adw
                
                self._add_result("gtk4_availability", ValidationLevel.INFO, True,
                               "GTK4 and Adwaita available")
            except ImportError as e:
                self._add_result("gtk4_availability", ValidationLevel.CRITICAL, False,
                               f"GTK4/Adwaita not available: {e}",
                               fix_suggestion="Install gtk4 and libadwaita packages")
            
            # Check Python GObject bindings
            try:
                import gi
                self._add_result("python_gobject", ValidationLevel.INFO, True,
                               "Python GObject bindings available")
            except ImportError:
                self._add_result("python_gobject", ValidationLevel.CRITICAL, False,
                               "Python GObject bindings not available",
                               fix_suggestion="Install python-gobject package")
                
        except Exception as e:
            self._add_result("gui_dependencies", ValidationLevel.ERROR, False,
                           f"GUI dependencies validation failed: {e}")
    
    def _validate_python_environment(self):
        """Validate Python environment and required modules."""
        try:
            # Check Python version
            python_version = sys.version_info
            if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
                self._add_result("python_version", ValidationLevel.ERROR, False,
                               f"Python version too old: {python_version.major}.{python_version.minor} (3.8+ required)")
            else:
                self._add_result("python_version", ValidationLevel.INFO, True,
                               f"Python version: {python_version.major}.{python_version.minor}.{python_version.micro}")
            
            # Check required modules
            required_modules = [
                'json', 'subprocess', 'pathlib', 'logging', 'tempfile',
                'psutil', 'requests'
            ]
            
            missing_modules = []
            for module in required_modules:
                try:
                    __import__(module)
                except ImportError:
                    missing_modules.append(module)
            
            if missing_modules:
                self._add_result("python_modules", ValidationLevel.ERROR, False,
                               f"Missing Python modules: {', '.join(missing_modules)}",
                               fix_suggestion=f"Install missing modules: pip install {' '.join(missing_modules)}")
            else:
                self._add_result("python_modules", ValidationLevel.INFO, True,
                               "All required Python modules available")
                
        except Exception as e:
            self._add_result("python_environment", ValidationLevel.ERROR, False,
                           f"Python environment validation failed: {e}")
    
    def _validate_installer_configuration(self):
        """Validate installer configuration and files."""
        try:
            # Check installer files
            installer_paths = [
                '/usr/local/share/arch-gui-installer',
                '/usr/local/bin/arch-gui-installer'
            ]
            
            for path in installer_paths:
                if Path(path).exists():
                    self._add_result(f"installer_file_{Path(path).name}", ValidationLevel.INFO, True,
                                   f"Installer file found: {path}")
                else:
                    self._add_result(f"installer_file_{Path(path).name}", ValidationLevel.WARNING, False,
                                   f"Installer file not found: {path}")
            
            # Check configuration directories
            config_dirs = [
                '/etc/arch-gui-installer',
                '/usr/local/share/arch-gui-installer/config'
            ]
            
            for config_dir in config_dirs:
                if Path(config_dir).exists():
                    self._add_result(f"config_dir_{Path(config_dir).name}", ValidationLevel.INFO, True,
                                   f"Configuration directory found: {config_dir}")
                    
        except Exception as e:
            self._add_result("installer_configuration", ValidationLevel.ERROR, False,
                           f"Installer configuration validation failed: {e}")
    
    def _validate_file_permissions(self):
        """Validate file permissions for installer components."""
        try:
            # Check executable permissions
            executable_files = [
                '/usr/local/bin/arch-gui-installer'
            ]
            
            for exe_file in executable_files:
                path = Path(exe_file)
                if path.exists():
                    if os.access(path, os.X_OK):
                        self._add_result(f"permissions_{path.name}", ValidationLevel.INFO, True,
                                       f"Executable permissions OK: {exe_file}")
                    else:
                        self._add_result(f"permissions_{path.name}", ValidationLevel.ERROR, False,
                                       f"Missing execute permission: {exe_file}",
                                       fix_suggestion=f"chmod +x {exe_file}")
                        
        except Exception as e:
            self._add_result("file_permissions", ValidationLevel.ERROR, False,
                           f"File permissions validation failed: {e}")
    
    def _validate_system_services(self):
        """Validate required system services."""
        try:
            # Check NetworkManager service
            result = subprocess.run(['systemctl', 'is-active', 'NetworkManager'],
                                  capture_output=True, text=True)
            
            if result.returncode == 0 and result.stdout.strip() == 'active':
                self._add_result("service_networkmanager", ValidationLevel.INFO, True,
                               "NetworkManager service active")
            else:
                self._add_result("service_networkmanager", ValidationLevel.WARNING, False,
                               "NetworkManager service not active",
                               fix_suggestion="systemctl start NetworkManager")
                
        except Exception as e:
            self._add_result("system_services", ValidationLevel.ERROR, False,
                           f"System services validation failed: {e}")
    
    def _validate_security_requirements(self):
        """Validate security requirements and configurations."""
        try:
            # Check if running as root (required for installation)
            if os.geteuid() == 0:
                self._add_result("root_privileges", ValidationLevel.INFO, True,
                               "Running with root privileges")
            else:
                self._add_result("root_privileges", ValidationLevel.WARNING, False,
                               "Not running as root (may affect installation)",
                               fix_suggestion="Run installer as root or with sudo")
            
            # Check secure boot status
            try:
                with open('/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c', 'rb') as f:
                    secure_boot_data = f.read()
                    if len(secure_boot_data) > 4 and secure_boot_data[4] == 1:
                        self._add_result("secure_boot", ValidationLevel.INFO, True,
                                       "Secure Boot enabled")
                    else:
                        self._add_result("secure_boot", ValidationLevel.INFO, True,
                                       "Secure Boot disabled")
            except (FileNotFoundError, PermissionError):
                self._add_result("secure_boot", ValidationLevel.INFO, True,
                               "Secure Boot status unknown (BIOS mode or not accessible)")
                
        except Exception as e:
            self._add_result("security_requirements", ValidationLevel.ERROR, False,
                           f"Security validation failed: {e}")
    
    def _add_result(self, check_name: str, level: ValidationLevel, passed: bool, 
                   message: str, details: Optional[Dict[str, Any]] = None,
                   fix_suggestion: Optional[str] = None):
        """Add a validation result."""
        result = ValidationResult(
            check_name=check_name,
            level=level,
            passed=passed,
            message=message,
            details=details,
            fix_suggestion=fix_suggestion
        )
        self.results.append(result)
        
        # Log the result
        log_level = {
            ValidationLevel.INFO: logging.INFO,
            ValidationLevel.WARNING: logging.WARNING,
            ValidationLevel.ERROR: logging.ERROR,
            ValidationLevel.CRITICAL: logging.CRITICAL
        }[level]
        
        status = "PASS" if passed else "FAIL"
        logger.log(log_level, f"[{status}] {check_name}: {message}")
    
    def _generate_report(self) -> SystemValidationReport:
        """Generate comprehensive validation report."""
        import datetime
        
        total_checks = len(self.results)
        passed_checks = sum(1 for r in self.results if r.passed)
        failed_checks = total_checks - passed_checks
        critical_failures = sum(1 for r in self.results if r.level == ValidationLevel.CRITICAL and not r.passed)
        
        overall_status = critical_failures == 0
        
        # Gather system information
        system_info = {
            'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            'platform': sys.platform,
            'architecture': os.uname().machine if hasattr(os, 'uname') else 'unknown'
        }
        
        try:
            with open('/proc/meminfo', 'r') as f:
                for line in f:
                    if line.startswith('MemTotal:'):
                        system_info['memory_total_kb'] = int(line.split()[1])
                        break
        except:
            pass
        
        try:
            system_info['cpu_count'] = os.cpu_count()
        except:
            pass
        
        report = SystemValidationReport(
            overall_status=overall_status,
            total_checks=total_checks,
            passed_checks=passed_checks,
            failed_checks=failed_checks,
            critical_failures=critical_failures,
            results=self.results,
            timestamp=datetime.datetime.now().isoformat(),
            system_info=system_info
        )
        
        return report
    
    def export_report_json(self, report: SystemValidationReport, filepath: str):
        """Export validation report to JSON file."""
        try:
            # Convert dataclasses to dict
            report_dict = asdict(report)
            
            with open(filepath, 'w') as f:
                json.dump(report_dict, f, indent=2, default=str)
                
            logger.info(f"Validation report exported to: {filepath}")
            
        except Exception as e:
            logger.error(f"Failed to export validation report: {e}")
    
    def print_report_summary(self, report: SystemValidationReport):
        """Print a human-readable summary of the validation report."""
        print("\n" + "="*60)
        print("ARCH GUI INSTALLER - SYSTEM VALIDATION REPORT")
        print("="*60)
        
        status_color = "\033[92m" if report.overall_status else "\033[91m"  # Green or Red
        reset_color = "\033[0m"
        
        print(f"Overall Status: {status_color}{'READY' if report.overall_status else 'NOT READY'}{reset_color}")
        print(f"Total Checks: {report.total_checks}")
        print(f"Passed: {report.passed_checks}")
        print(f"Failed: {report.failed_checks}")
        print(f"Critical Failures: {report.critical_failures}")
        print(f"Timestamp: {report.timestamp}")
        
        if report.critical_failures > 0:
            print(f"\n{status_color}CRITICAL ISSUES FOUND:{reset_color}")
            for result in report.results:
                if result.level == ValidationLevel.CRITICAL and not result.passed:
                    print(f"  ❌ {result.check_name}: {result.message}")
                    if result.fix_suggestion:
                        print(f"     💡 Fix: {result.fix_suggestion}")
        
        warnings = [r for r in report.results if r.level == ValidationLevel.WARNING and not r.passed]
        if warnings:
            print(f"\n⚠️  WARNINGS:")
            for result in warnings:
                print(f"  ⚠️  {result.check_name}: {result.message}")
                if result.fix_suggestion:
                    print(f"     💡 Fix: {result.fix_suggestion}")
        
        print("\n" + "="*60)

def main():
    """Main function for standalone validation."""
    validator = FinalValidator()
    report = validator.validate_system_readiness()
    
    # Print summary
    validator.print_report_summary(report)
    
    # Export detailed report
    report_file = f"/tmp/arch-gui-installer-validation-{int(time.time())}.json"
    validator.export_report_json(report, report_file)
    
    # Exit with appropriate code
    sys.exit(0 if report.overall_status else 1)

if __name__ == "__main__":
    main()