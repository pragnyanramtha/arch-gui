#!/bin/bash
# Display Manager Startup Script for Arch GUI Installer

set -e

# Configure environment
export XDG_RUNTIME_DIR="/tmp/runtime-root"
export WAYLAND_DISPLAY="wayland-0"
export GDK_BACKEND="wayland"

# Create runtime directory
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

# Detect hardware and choose appropriate display manager
USB_SPEED=$(python3 -c "
import sys
sys.path.insert(0, '/usr/local/share/arch-gui-installer')
from hardware.detector import detect_usb_speed
print(detect_usb_speed())
" 2>/dev/null || echo "3.0")

echo "Detected USB speed: $USB_SPEED"

# Start appropriate display manager
if [[ "$USB_SPEED" == "2.0" ]] || [[ "$USB_SPEED" == "1.1" ]]; then
    echo "Starting lightweight Sway for slower USB drives..."
    # Start sway with minimal configuration
    exec sway -c /etc/sway/config
else
    echo "Starting Hyprland for faster systems..."
    # Try Hyprland first, fallback to Sway
    if command -v hyprland >/dev/null 2>&1; then
        exec hyprland
    else
        echo "Hyprland not available, falling back to Sway..."
        exec sway -c /etc/sway/config
    fi
fi