#!/bin/bash
# Script to ensure microcode is properly installed and available

set -e

echo "Installing and configuring microcode..."

# Reinstall microcode packages to ensure they're properly installed
pacman -S --noconfirm intel-ucode amd-ucode

# Regenerate initramfs to include microcode
mkinitcpio -P

# Verify microcode files exist
if [[ -f /boot/intel-ucode.img ]]; then
    echo "Intel microcode found: $(ls -lh /boot/intel-ucode.img)"
else
    echo "Warning: Intel microcode not found"
fi

if [[ -f /boot/amd-ucode.img ]]; then
    echo "AMD microcode found: $(ls -lh /boot/amd-ucode.img)"
else
    echo "Warning: AMD microcode not found"
fi

echo "Microcode installation completed."