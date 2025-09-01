#!/bin/bash
# Customize airootfs script for Arch Linux install medium

set -e -u

# Set locale
sed -i 's/#\(en_US\.UTF-8\)/\1/' /etc/locale.gen
locale-gen

# Set timezone
ln -sf /usr/share/zoneinfo/UTC /etc/localtime

# Enable services
systemctl enable NetworkManager
systemctl enable arch-gui-installer.service

# Install and configure microcode
echo "Configuring microcode..."
if pacman -Q intel-ucode &>/dev/null; then
    echo "Intel microcode package is installed"
fi
if pacman -Q amd-ucode &>/dev/null; then
    echo "AMD microcode package is installed"
fi

# Regenerate initramfs to ensure microcode is included
mkinitcpio -P

# Verify microcode files
echo "Checking for microcode files..."
ls -la /boot/*ucode* 2>/dev/null || echo "No microcode files found in /boot"

echo "Airootfs customization completed."