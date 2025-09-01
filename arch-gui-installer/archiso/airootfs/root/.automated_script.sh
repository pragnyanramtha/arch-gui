#!/bin/bash
# Automated startup script for Arch GUI Installer ISO

# Enable NetworkManager
systemctl enable NetworkManager
systemctl start NetworkManager

# Start display manager based on hardware detection
/usr/local/bin/start-display-manager.sh

# Start GUI installer
systemctl enable arch-gui-installer
systemctl start arch-gui-installer