#!/bin/bash
# Development environment setup script

set -e

echo "Setting up Arch GUI Installer development environment..."

# Check if running on Arch Linux
if ! command -v pacman &> /dev/null; then
    echo "Warning: This script is designed for Arch Linux"
    echo "Some packages may not be available on other distributions"
fi

# Install required packages for development
echo "Installing development dependencies..."

if command -v pacman &> /dev/null; then
    # Arch Linux package installation
    sudo pacman -S --needed \
        archiso \
        python \
        python-gobject \
        python-cairo \
        gtk4 \
        git \
        base-devel
else
    echo "Please install the following packages manually:"
    echo "- archiso (or equivalent ISO building tools)"
    echo "- python3"
    echo "- python3-gi (PyGObject)"
    echo "- python3-cairo"
    echo "- libgtk-4-dev"
    echo "- git"
    echo "- build-essential"
fi

# Set up project structure permissions
echo "Setting up project permissions..."
find arch-gui-installer/archiso/airootfs -type f -name "*.sh" -exec chmod +x {} \;
chmod +x arch-gui-installer/scripts/*.sh

echo "Development environment setup completed!"
echo ""
echo "Next steps:"
echo "1. Review the archiso configuration in archiso/"
echo "2. Build the ISO with: sudo ./scripts/build-iso.sh"
echo "3. Test the ISO in a virtual machine"