#!/bin/bash
# Validation script for merged archiso profile

set -e

PROFILE_DIR="archiso"

echo "Validating Arch GUI Installer profile integration..."

# Check essential files
echo "Checking essential files..."
required_files=(
    "$PROFILE_DIR/profiledef.sh"
    "$PROFILE_DIR/packages.x86_64"
    "$PROFILE_DIR/bootstrap_packages.x86_64"
    "$PROFILE_DIR/pacman.conf"
    "$PROFILE_DIR/grub/grub.cfg"
    "$PROFILE_DIR/grub/loopback.cfg"
    "$PROFILE_DIR/syslinux/syslinux.cfg"
    "$PROFILE_DIR/syslinux/archiso_head.cfg"
    "$PROFILE_DIR/syslinux/archiso_sys.cfg"
    "$PROFILE_DIR/syslinux/archiso_sys-linux.cfg"
    "$PROFILE_DIR/syslinux/archiso_tail.cfg"
    "$PROFILE_DIR/syslinux/archiso_pxe.cfg"
    "$PROFILE_DIR/syslinux/archiso_pxe-linux.cfg"
    "$PROFILE_DIR/efiboot/loader/loader.conf"
    "$PROFILE_DIR/efiboot/loader/entries/01-archiso-x86_64-linux.conf"
    "$PROFILE_DIR/efiboot/loader/entries/02-archiso-x86_64-speech-linux.conf"
    "$PROFILE_DIR/efiboot/loader/entries/03-archiso-x86_64-memtest86+.conf"
    "$PROFILE_DIR/airootfs/etc/hostname"
    "$PROFILE_DIR/airootfs/etc/locale.conf"
    "$PROFILE_DIR/airootfs/etc/motd"
    "$PROFILE_DIR/airootfs/etc/passwd"
    "$PROFILE_DIR/airootfs/etc/shadow"
    "$PROFILE_DIR/airootfs/etc/mkinitcpio.conf.d/archiso.conf"
    "$PROFILE_DIR/airootfs/etc/mkinitcpio.d/linux.preset"
)

missing_files=()
for file in "${required_files[@]}"; do
    if [[ ! -f "$file" ]]; then
        missing_files+=("$file")
    fi
done

if [[ ${#missing_files[@]} -gt 0 ]]; then
    echo "ERROR: Missing required files:"
    printf '%s\n' "${missing_files[@]}"
    exit 1
fi

echo "✓ All essential files present"

# Check package counts
echo "Checking package configuration..."
total_packages=$(grep -v '^#' "$PROFILE_DIR/packages.x86_64" | grep -v '^$' | wc -l)
echo "✓ Total packages: $total_packages"

# Check for essential packages
essential_packages=(
    "base"
    "linux"
    "linux-firmware"
    "archinstall"
    "arch-install-scripts"
    "grub"
    "syslinux"
    "networkmanager"
    "sway"
    "gtk4"
    "python"
)

missing_packages=()
for pkg in "${essential_packages[@]}"; do
    if ! grep -q "^$pkg$" "$PROFILE_DIR/packages.x86_64"; then
        missing_packages+=("$pkg")
    fi
done

if [[ ${#missing_packages[@]} -gt 0 ]]; then
    echo "WARNING: Missing essential packages:"
    printf '%s\n' "${missing_packages[@]}"
else
    echo "✓ All essential packages present"
fi

# Check profiledef.sh configuration
echo "Checking profile configuration..."
if grep -q "arch-gui-installer" "$PROFILE_DIR/profiledef.sh"; then
    echo "✓ Profile name correctly set"
else
    echo "WARNING: Profile name may not be set correctly"
fi

# Check airootfs structure
echo "Checking airootfs structure..."
if [[ -d "$PROFILE_DIR/airootfs/usr/local/bin" ]]; then
    echo "✓ Custom binary directory exists"
else
    echo "INFO: Custom binary directory not found (may be created during build)"
fi

echo ""
echo "Profile validation completed!"
echo "The merged releng + arch-gui-installer profile appears to be properly configured."
echo "You can now build the ISO using: ./build-iso-simple.sh"