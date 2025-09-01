#!/bin/bash
# Test script to verify releng profile setup

set -e

RELENG_DIR="releng"

echo "🔍 Testing Arch GUI Installer releng profile setup..."

# Check essential files
echo "📁 Checking essential files..."
required_files=(
    "$RELENG_DIR/profiledef.sh"
    "$RELENG_DIR/packages.x86_64"
    "$RELENG_DIR/bootstrap_packages.x86_64"
    "$RELENG_DIR/pacman.conf"
    "$RELENG_DIR/airootfs/usr/local/bin/arch-gui-installer"
    "$RELENG_DIR/airootfs/usr/local/bin/start-display-manager.sh"
    "$RELENG_DIR/airootfs/etc/sway/config"
    "$RELENG_DIR/airootfs/etc/systemd/system/arch-gui-installer.service"
)

missing_files=()
for file in "${required_files[@]}"; do
    if [[ ! -f "$file" ]]; then
        missing_files+=("$file")
    fi
done

if [[ ${#missing_files[@]} -gt 0 ]]; then
    echo "❌ Missing required files:"
    printf '   %s\n' "${missing_files[@]}"
    exit 1
fi

echo "✅ All essential files present"

# Check package counts
echo "📦 Checking package configuration..."
total_packages=$(grep -v '^#' "$RELENG_DIR/packages.x86_64" | grep -v '^$' | wc -l)
gui_packages=$(grep -A 20 "# GUI installer additions" "$RELENG_DIR/packages.x86_64" | grep -v '^#' | grep -v '^$' | wc -l)
echo "   Total packages: $total_packages"
echo "   GUI packages added: $gui_packages"

# Check for essential GUI packages
essential_gui_packages=(
    "sway"
    "gtk4"
    "python"
    "networkmanager"
)

missing_packages=()
for pkg in "${essential_gui_packages[@]}"; do
    if ! grep -q "^$pkg$" "$RELENG_DIR/packages.x86_64"; then
        missing_packages+=("$pkg")
    fi
done

if [[ ${#missing_packages[@]} -gt 0 ]]; then
    echo "❌ Missing essential GUI packages:"
    printf '   %s\n' "${missing_packages[@]}"
    exit 1
fi

echo "✅ All essential GUI packages present"

# Check profiledef.sh configuration
echo "⚙️  Checking profile configuration..."
if grep -q "arch-gui-installer" "$RELENG_DIR/profiledef.sh"; then
    echo "✅ Profile name correctly set to arch-gui-installer"
else
    echo "❌ Profile name not set correctly"
    exit 1
fi

# Check file permissions in profiledef.sh
if grep -q "/usr/local/bin/arch-gui-installer" "$RELENG_DIR/profiledef.sh"; then
    echo "✅ GUI installer file permissions configured"
else
    echo "❌ GUI installer file permissions not configured"
    exit 1
fi

# Check if archiso tools are available
echo "🛠️  Checking build tools..."
if command -v mkarchiso >/dev/null 2>&1; then
    echo "✅ mkarchiso available"
    mkarchiso_version=$(mkarchiso -h 2>&1 | head -1 || echo "unknown")
    echo "   Version: $mkarchiso_version"
else
    echo "❌ mkarchiso not found. Install with: sudo pacman -S archiso"
    exit 1
fi

echo ""
echo "🎉 Releng profile setup validation completed successfully!"
echo ""
echo "📋 Summary:"
echo "   • Profile: arch-gui-installer (based on releng)"
echo "   • Total packages: $total_packages"
echo "   • GUI packages: $gui_packages"
echo "   • Build tool: mkarchiso available"
echo ""
echo "🚀 Ready to build ISO with: ./build-arch-gui-iso.sh"