#!/usr/bin/env python3
"""
Performance optimization module for the Arch GUI Installer.

Provides startup time optimization, memory usage reduction, and resource management.
"""

import os
import gc
import sys
import time
import psutil
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
from dataclasses import dataclass
from contextlib import contextmanager

logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetrics:
    """Container for performance metrics."""
    startup_time: float
    memory_usage_mb: float
    cpu_usage_percent: float
    disk_io_read_mb: float
    disk_io_write_mb: float
    gui_response_time_ms: float

class PerformanceOptimizer:
    """Optimizes GUI application performance for various hardware configurations."""
    
    def __init__(self):
        self.process = psutil.Process()
        self.startup_time = time.time()
        self.metrics_history: List[PerformanceMetrics] = []
        
    def optimize_startup(self) -> Dict[str, Any]:
        """
        Optimize application startup time.
        
        Returns:
            Dict containing optimization results
        """
        optimizations = {}
        
        # 1. Preload critical modules
        optimizations['preload'] = self._preload_critical_modules()
        
        # 2. Optimize Python imports
        optimizations['imports'] = self._optimize_imports()
        
        # 3. Configure garbage collection
        optimizations['gc'] = self._optimize_garbage_collection()
        
        # 4. Set process priority
        optimizations['priority'] = self._set_process_priority()
        
        # 5. Optimize GTK settings
        optimizations['gtk'] = self._optimize_gtk_settings()
        
        logger.info("Startup optimizations applied", optimizations)
        return optimizations
    
    def _preload_critical_modules(self) -> Dict[str, bool]:
        """Preload critical modules to reduce lazy loading overhead."""
        critical_modules = [
            'gi.repository.Gtk',
            'gi.repository.Adw', 
            'gi.repository.GLib',
            'gi.repository.Gio',
            'json',
            'subprocess',
            'pathlib'
        ]
        
        results = {}
        for module in critical_modules:
            try:
                __import__(module)
                results[module] = True
            except ImportError as e:
                logger.warning(f"Failed to preload {module}: {e}")
                results[module] = False
        
        return results
    
    def _optimize_imports(self) -> Dict[str, Any]:
        """Optimize Python import behavior."""
        # Enable import optimization
        sys.dont_write_bytecode = False  # Allow bytecode caching
        
        # Set module search path optimization
        if '/usr/local/share/arch-gui-installer' not in sys.path:
            sys.path.insert(0, '/usr/local/share/arch-gui-installer')
        
        return {
            'bytecode_enabled': not sys.dont_write_bytecode,
            'path_optimized': True
        }
    
    def _optimize_garbage_collection(self) -> Dict[str, Any]:
        """Configure garbage collection for better performance."""
        # Adjust GC thresholds for GUI applications
        # Reduce frequency of generation 0 collections
        gc.set_threshold(1000, 15, 15)  # Default is (700, 10, 10)
        
        # Enable automatic garbage collection
        gc.enable()
        
        # Force initial cleanup
        collected = gc.collect()
        
        return {
            'thresholds': gc.get_threshold(),
            'initial_cleanup': collected,
            'enabled': gc.isenabled()
        }
    
    def _set_process_priority(self) -> Dict[str, Any]:
        """Set appropriate process priority for GUI responsiveness."""
        try:
            # Set higher priority for GUI responsiveness
            # Use nice value of -5 (higher priority than default)
            current_nice = self.process.nice()
            
            # Only increase priority if we're not already high priority
            if current_nice >= 0:
                try:
                    self.process.nice(-5)
                    new_nice = self.process.nice()
                except psutil.AccessDenied:
                    # Fallback: try to set to 0 (normal priority)
                    try:
                        self.process.nice(0)
                        new_nice = self.process.nice()
                    except psutil.AccessDenied:
                        new_nice = current_nice
            else:
                new_nice = current_nice
            
            return {
                'original_nice': current_nice,
                'new_nice': new_nice,
                'priority_increased': new_nice < current_nice
            }
            
        except Exception as e:
            logger.warning(f"Failed to set process priority: {e}")
            return {'error': str(e)}
    
    def _optimize_gtk_settings(self) -> Dict[str, Any]:
        """Optimize GTK settings for performance."""
        optimizations = {}
        
        # Set environment variables for GTK performance
        gtk_env_vars = {
            'GTK_THEME': 'Adwaita:dark',  # Use built-in theme
            'GDK_BACKEND': 'wayland',     # Prefer Wayland for better performance
            'GTK_CSD': '1',               # Enable client-side decorations
            'GTK_USE_PORTAL': '0',        # Disable portal for faster startup
        }
        
        for var, value in gtk_env_vars.items():
            if var not in os.environ:
                os.environ[var] = value
                optimizations[var] = value
        
        return optimizations
    
    def optimize_memory_usage(self) -> Dict[str, Any]:
        """
        Optimize memory usage throughout application lifecycle.
        
        Returns:
            Dict containing memory optimization results
        """
        initial_memory = self.get_memory_usage()
        
        optimizations = {}
        
        # 1. Clear import caches
        optimizations['import_cache'] = self._clear_import_caches()
        
        # 2. Optimize object references
        optimizations['references'] = self._optimize_object_references()
        
        # 3. Configure memory-efficient settings
        optimizations['settings'] = self._configure_memory_settings()
        
        # 4. Force garbage collection
        optimizations['gc_cleanup'] = gc.collect()
        
        final_memory = self.get_memory_usage()
        optimizations['memory_saved_mb'] = initial_memory - final_memory
        
        logger.info("Memory optimizations applied", optimizations)
        return optimizations
    
    def _clear_import_caches(self) -> Dict[str, int]:
        """Clear various Python import caches."""
        results = {}
        
        # Clear import cache
        if hasattr(sys, '_getframe'):
            # Clear module cache (be careful with this)
            initial_modules = len(sys.modules)
            # Don't actually clear sys.modules as it would break the app
            results['modules_count'] = initial_modules
        
        # Clear importlib caches
        try:
            import importlib
            importlib.invalidate_caches()
            results['importlib_cache_cleared'] = True
        except Exception as e:
            results['importlib_error'] = str(e)
        
        return results
    
    def _optimize_object_references(self) -> Dict[str, Any]:
        """Optimize object references to reduce memory overhead."""
        # Use __slots__ where possible (this is more of a design-time optimization)
        # For runtime, we can clear weak references
        
        import weakref
        
        # Get current reference counts
        ref_count = len(gc.get_objects())
        
        # Clear weak reference callbacks that are no longer needed
        try:
            # This is a conservative approach - just count references
            weak_refs = [obj for obj in gc.get_objects() if isinstance(obj, weakref.ref)]
            
            return {
                'total_objects': ref_count,
                'weak_references': len(weak_refs)
            }
        except Exception as e:
            return {'error': str(e)}
    
    def _configure_memory_settings(self) -> Dict[str, Any]:
        """Configure memory-efficient settings."""
        settings = {}
        
        # Configure Python memory settings
        try:
            # Set memory allocation strategy
            import tracemalloc
            if not tracemalloc.is_tracing():
                # Only enable in debug mode to avoid overhead
                if logger.isEnabledFor(logging.DEBUG):
                    tracemalloc.start()
                    settings['tracemalloc_enabled'] = True
        except ImportError:
            pass
        
        # Configure GTK memory settings via environment
        memory_env_vars = {
            'G_SLICE': 'always-malloc',  # Use system malloc for better memory tracking
            'GTK_DEBUG': '',             # Disable debug output to save memory
        }
        
        for var, value in memory_env_vars.items():
            if var not in os.environ:
                os.environ[var] = value
                settings[var] = value
        
        return settings
    
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        try:
            memory_info = self.process.memory_info()
            return memory_info.rss / (1024 * 1024)  # Convert to MB
        except Exception:
            return 0.0
    
    def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage."""
        try:
            return self.process.cpu_percent()
        except Exception:
            return 0.0
    
    def measure_performance(self) -> PerformanceMetrics:
        """Measure current performance metrics."""
        try:
            memory_usage = self.get_memory_usage()
            cpu_usage = self.get_cpu_usage()
            
            # Measure disk I/O
            try:
                io_counters = self.process.io_counters()
                disk_read_mb = io_counters.read_bytes / (1024 * 1024)
                disk_write_mb = io_counters.write_bytes / (1024 * 1024)
            except (AttributeError, psutil.AccessDenied):
                disk_read_mb = disk_write_mb = 0.0
            
            # Calculate startup time
            startup_time = time.time() - self.startup_time
            
            # GUI response time (placeholder - would need actual GUI timing)
            gui_response_time = 0.0
            
            metrics = PerformanceMetrics(
                startup_time=startup_time,
                memory_usage_mb=memory_usage,
                cpu_usage_percent=cpu_usage,
                disk_io_read_mb=disk_read_mb,
                disk_io_write_mb=disk_write_mb,
                gui_response_time_ms=gui_response_time
            )
            
            self.metrics_history.append(metrics)
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to measure performance: {e}")
            return PerformanceMetrics(0, 0, 0, 0, 0, 0)
    
    @contextmanager
    def performance_monitor(self, operation_name: str):
        """Context manager for monitoring operation performance."""
        start_time = time.time()
        start_memory = self.get_memory_usage()
        
        try:
            yield
        finally:
            end_time = time.time()
            end_memory = self.get_memory_usage()
            
            duration = end_time - start_time
            memory_delta = end_memory - start_memory
            
            logger.info(f"Performance: {operation_name}", {
                'duration_ms': duration * 1000,
                'memory_delta_mb': memory_delta
            })
    
    def optimize_for_usb_speed(self, usb_speed: str) -> Dict[str, Any]:
        """
        Apply USB speed-specific optimizations.
        
        Args:
            usb_speed: USB speed classification (e.g., "2.0", "3.0")
            
        Returns:
            Dict containing applied optimizations
        """
        optimizations = {}
        
        if usb_speed in ['1.0', '1.1', '2.0']:
            # Aggressive optimizations for slow storage
            optimizations.update(self._optimize_for_slow_storage())
        else:
            # Standard optimizations for fast storage
            optimizations.update(self._optimize_for_fast_storage())
        
        logger.info(f"USB speed optimizations applied for {usb_speed}", optimizations)
        return optimizations
    
    def _optimize_for_slow_storage(self) -> Dict[str, Any]:
        """Optimizations specific to slow USB storage."""
        return {
            'disk_cache': self._enable_aggressive_caching(),
            'preload': self._preload_essential_data(),
            'compression': self._enable_memory_compression(),
            'io_priority': self._set_io_priority('low')
        }
    
    def _optimize_for_fast_storage(self) -> Dict[str, Any]:
        """Optimizations for fast storage."""
        return {
            'disk_cache': self._enable_standard_caching(),
            'io_priority': self._set_io_priority('normal')
        }
    
    def _enable_aggressive_caching(self) -> bool:
        """Enable aggressive disk caching for slow storage."""
        try:
            # Set environment variables for aggressive caching
            os.environ['PYTHONDONTWRITEBYTECODE'] = '0'  # Enable bytecode caching
            return True
        except Exception:
            return False
    
    def _enable_standard_caching(self) -> bool:
        """Enable standard caching for fast storage."""
        return True  # Default behavior
    
    def _preload_essential_data(self) -> Dict[str, bool]:
        """Preload essential data into memory for slow storage."""
        results = {}
        
        # Preload configuration files
        config_files = [
            '/usr/local/share/arch-gui-installer/config',
            '/etc/arch-gui-installer'
        ]
        
        for config_path in config_files:
            try:
                path = Path(config_path)
                if path.exists():
                    # Read files into memory (they'll be cached)
                    for file_path in path.rglob('*.py'):
                        with open(file_path, 'r') as f:
                            f.read()
                    results[str(path)] = True
                else:
                    results[str(path)] = False
            except Exception as e:
                logger.warning(f"Failed to preload {config_path}: {e}")
                results[str(config_path)] = False
        
        return results
    
    def _enable_memory_compression(self) -> bool:
        """Enable memory compression if available."""
        # This would typically be a system-level setting
        # For now, just return True as a placeholder
        return True
    
    def _set_io_priority(self, priority: str) -> bool:
        """Set I/O priority for the process."""
        try:
            if priority == 'low':
                # Set lower I/O priority to avoid blocking system
                self.process.ionice(psutil.IOPRIO_CLASS_IDLE)
            else:
                # Normal I/O priority
                self.process.ionice(psutil.IOPRIO_CLASS_NONE)
            return True
        except (AttributeError, psutil.AccessDenied):
            return False
    
    def generate_performance_report(self) -> str:
        """Generate a performance report."""
        if not self.metrics_history:
            return "No performance metrics available."
        
        latest = self.metrics_history[-1]
        
        report = f"""
Performance Report
==================

Startup Time: {latest.startup_time:.2f} seconds
Memory Usage: {latest.memory_usage_mb:.1f} MB
CPU Usage: {latest.cpu_usage_percent:.1f}%
Disk I/O Read: {latest.disk_io_read_mb:.1f} MB
Disk I/O Write: {latest.disk_io_write_mb:.1f} MB

Metrics History: {len(self.metrics_history)} measurements

Recommendations:
- Memory usage {'optimal' if latest.memory_usage_mb < 512 else 'high - consider optimization'}
- Startup time {'good' if latest.startup_time < 5 else 'slow - consider optimization'}
- CPU usage {'normal' if latest.cpu_usage_percent < 50 else 'high - check for background tasks'}
"""
        
        return report.strip()

# Global performance optimizer instance
_performance_optimizer = None

def get_performance_optimizer() -> PerformanceOptimizer:
    """Get the global performance optimizer instance."""
    global _performance_optimizer
    if _performance_optimizer is None:
        _performance_optimizer = PerformanceOptimizer()
    return _performance_optimizer

def apply_startup_optimizations() -> Dict[str, Any]:
    """Apply startup optimizations. Call this early in main()."""
    optimizer = get_performance_optimizer()
    return optimizer.optimize_startup()

def apply_memory_optimizations() -> Dict[str, Any]:
    """Apply memory optimizations. Call this after GUI initialization."""
    optimizer = get_performance_optimizer()
    return optimizer.optimize_memory_usage()