#!/usr/bin/env python3
"""
Arch GUI Installer - Main Application Entry Point

A simplified GUI installer for Arch Linux with automatic hardware detection
and minimal user configuration options.
"""

import sys
import gi
import logging
from pathlib import Path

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
    logger.info("Starting Arch GUI Installer")
    
    # Initialize Adwaita
    Adw.init()
    
    # Create and run the application
    app = InstallerApplication()
    exit_status = app.run(sys.argv)
    
    logger.info(f"Application exited with status: {exit_status}")
    return exit_status

if __name__ == "__main__":
    sys.exit(main())