#!/usr/bin/env python3
"""
Arch GUI Installer - Main Application Entry Point

A simplified GUI installer for Arch Linux with automatic hardware detection
and minimal user configuration options.
"""

import sys
import gi
import logging
import time
from pathlib import Path

# Apply early performance optimizations
from performance_optimizer import apply_startup_optimizations, get_performance_optimizer

# Apply startup optimizations before importing heavy modules
startup_opts = apply_startup_optimizations()

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib
from gui.installer_app import InstallerApplication

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/arch-gui-installer.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def main():
    """Main application entry point"""
    start_time = time.time()
    logger.info("Starting Arch GUI Installer with performance optimizations")
    
    # Get performance optimizer
    perf_optimizer = get_performance_optimizer()
    
    # Log startup optimizations
    logger.info("Startup optimizations applied", startup_opts)
    
    # Detect hardware for performance tuning
    try:
        from hardware.detector import HardwareDetector
        hw_detector = HardwareDetector()
        hw_info = hw_detector.get_hardware_info()
        
        # Apply USB speed-specific optimizations
        usb_opts = perf_optimizer.optimize_for_usb_speed(hw_info.storage_speed.value)
        logger.info(f"USB speed optimizations applied for {hw_info.storage_speed.value}", usb_opts)
        
    except Exception as e:
        logger.warning(f"Hardware detection failed, using default optimizations: {e}")
    
    # Initialize Adwaita
    Adw.init()
    
    # Apply memory optimizations after GUI toolkit initialization
    with perf_optimizer.performance_monitor("gui_initialization"):
        memory_opts = perf_optimizer.optimize_memory_usage()
        logger.info("Memory optimizations applied", memory_opts)
        
        # Create and run the application
        app = InstallerApplication()
    
    # Measure startup performance
    startup_time = time.time() - start_time
    logger.info(f"Application startup completed in {startup_time:.2f} seconds")
    
    # Run the application
    with perf_optimizer.performance_monitor("application_runtime"):
        exit_status = app.run(sys.argv)
    
    # Generate performance report
    perf_report = perf_optimizer.generate_performance_report()
    logger.info("Performance Report:\n" + perf_report)
    
    logger.info(f"Application exited with status: {exit_status}")
    return exit_status

if __name__ == "__main__":
    sys.exit(main())