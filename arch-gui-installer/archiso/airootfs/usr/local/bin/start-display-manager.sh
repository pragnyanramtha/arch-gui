#!/bin/bash
# Display manager startup script with hardware detection

set -e

# Setup environment
export WLR_NO_HARDWARE_CURSORS=1
export XDG_RUNTIME_DIR="/tmp/runtime-root"
export WAYLAND_DISPLAY="wayland-0"
export XDG_SESSION_TYPE="wayland"
export XDG_CURRENT_DESKTOP="sway"

# Create runtime directory
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

# Wait for NetworkManager to be ready
echo "Waiting for NetworkManager to start..."
while ! systemctl is-active --quiet NetworkManager; do
    sleep 1
done

echo "Starting Sway compositor for GUI installer..."

# Create sway config that launches the GUI installer
cat > /tmp/sway-installer.config << 'EOF'
# Sway configuration for GUI installer
output * bg #1e1e2e solid_color

# Input configuration
input type:keyboard {
    xkb_layout us
}

input type:touchpad {
    tap enabled
    natural_scroll enabled
}

# Auto-start the GUI installer
exec /usr/local/bin/arch-gui-installer

# Basic key bindings for emergency use
bindsym Alt+F4 kill
bindsym Ctrl+Alt+t exec alacritty
EOF

# Start sway with installer configuration
exec sway --config /tmp/sway-installer.config