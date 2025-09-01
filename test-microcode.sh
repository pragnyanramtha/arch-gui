#!/bin/bash
# Test script to verify microcode is properly included in the ISO

set -e

echo "Testing microcode inclusion in ISO build..."

# Check if microcode packages are in the package list
echo "Checking package lists..."
if grep -q "intel-ucode" arch-gui-installer/archiso/packages.x86_64; then
    echo "✓ intel-ucode found in package list"
else
    echo "✗ intel-ucode missing from package list"
fi

if grep -q "amd-ucode" arch-gui-installer/archiso/packages.x86_64; then
    echo "✓ amd-ucode found in package list"
else
    echo "✗ amd-ucode missing from package list"
fi

# Check boot configurations
echo "Checking boot configurations..."
if grep -q "intel-ucode.img" arch-gui-installer/archiso/grub/grub.cfg; then
    echo "✓ intel-ucode.img found in GRUB config"
else
    echo "✗ intel-ucode.img missing from GRUB config"
fi

if grep -q "intel-ucode.img" arch-gui-installer/archiso/efiboot/loader/entries/01-archiso-x86_64-linux.conf; then
    echo "✓ intel-ucode.img found in systemd-boot config"
else
    echo "✗ intel-ucode.img missing from systemd-boot config"
fi

if grep -q "intel-ucode.img" arch-gui-installer/archiso/syslinux/archiso_sys-linux.cfg; then
    echo "✓ intel-ucode.img found in syslinux config"
else
    echo "✗ intel-ucode.img missing from syslinux config"
fi

# Check mkinitcpio configuration
echo "Checking mkinitcpio configuration..."
if grep -q "microcode" arch-gui-installer/archiso/airootfs/etc/mkinitcpio.conf.d/archiso.conf; then
    echo "✓ microcode hook found in mkinitcpio config"
else
    echo "✗ microcode hook missing from mkinitcpio config"
fi

echo "Microcode configuration test completed."