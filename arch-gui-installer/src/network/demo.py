#!/usr/bin/env python3
"""Demo application for testing the network configuration GUI."""

import sys
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, Gio
from gui import NetworkConfigurationWindow


class NetworkConfigApp(Adw.Application):
    """Demo application for network configuration."""
    
    def __init__(self):
        super().__init__(application_id="org.archlinux.installer.network-demo")
        self.connect("activate", self.on_activate)
    
    def on_activate(self, app):
        """Handle application activation."""
        window = NetworkConfigurationWindow(app)
        window.present()


def main():
    """Main entry point."""
    app = NetworkConfigApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())