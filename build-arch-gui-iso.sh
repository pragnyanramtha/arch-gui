#!/bin/bash
# Build Arch GUI Installer ISO from releng profile

set -e

# Configuration
PROJECT_DIR="$(pwd)"
RELENG_DIR="$PROJECT_DIR/releng"
OUTPUT_DIR="$PROJECT_DIR/out"

echo "Building Arch GUI Installer ISO from releng profile..."
echo "Project directory: $PROJECT_DIR"
echo "Releng profile: $RELENG_DIR"
echo "Output directory: $OUTPUT_DIR"

# Check if we're running as root or can sudo
if [[ $EUID -eq 0 ]]; then
    SUDO=""
else
    SUDO="sudo"
    echo "This script requires root privileges for mkarchiso."
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Clean previous builds
if [[ -d "$OUTPUT_DIR/work" ]]; then
    echo "Cleaning previous build artifacts..."
    $SUDO rm -rf "$OUTPUT_DIR/work"
fi

# Remove old ISOs
rm -f "$OUTPUT_DIR"/*.iso

# Check if we have the required files
if [[ ! -f "$RELENG_DIR/profiledef.sh" ]]; then
    echo "Error: profiledef.sh not found in $RELENG_DIR"
    exit 1
fi

if [[ ! -f "$RELENG_DIR/packages.x86_64" ]]; then
    echo "Error: packages.x86_64 not found in $RELENG_DIR"
    exit 1
fi

# Check if archiso tools are available
if ! command -v mkarchiso >/dev/null 2>&1; then
    echo "Error: mkarchiso not found. Please install archiso package:"
    echo "  sudo pacman -S archiso"
    exit 1
fi

# Copy GUI installer source files to releng airootfs
echo "Copying GUI installer files..."
mkdir -p "$RELENG_DIR/airootfs/usr/local/share/arch-gui-installer"

# Copy essential Python modules
if [[ -d "arch-gui-installer/src" ]]; then
    echo "Copying installer source files..."
    cp -r arch-gui-installer/src/* "$RELENG_DIR/airootfs/usr/local/share/arch-gui-installer/"
    
    # Remove test files and cache to reduce size
    find "$RELENG_DIR/airootfs/usr/local/share/arch-gui-installer" -name "test_*.py" -delete
    find "$RELENG_DIR/airootfs/usr/local/share/arch-gui-installer" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
    find "$RELENG_DIR/airootfs/usr/local/share/arch-gui-installer" -name "*.pyc" -delete
else
    echo "Warning: arch-gui-installer/src directory not found. GUI installer may not work."
fi

# Enable the GUI installer service
echo "Enabling GUI installer service..."
mkdir -p "$RELENG_DIR/airootfs/etc/systemd/system/graphical.target.wants"
ln -sf /etc/systemd/system/arch-gui-installer.service "$RELENG_DIR/airootfs/etc/systemd/system/graphical.target.wants/arch-gui-installer.service"

# Enable NetworkManager
mkdir -p "$RELENG_DIR/airootfs/etc/systemd/system/multi-user.target.wants"
ln -sf /usr/lib/systemd/system/NetworkManager.service "$RELENG_DIR/airootfs/etc/systemd/system/multi-user.target.wants/NetworkManager.service"

echo "Building ISO with mkarchiso..."
echo "This may take several minutes..."

# Build the ISO
cd "$RELENG_DIR"
$SUDO mkarchiso -v -w "$OUTPUT_DIR/work" -o "$OUTPUT_DIR" .

# Check if ISO was created
ISO_FILE=$(find "$OUTPUT_DIR" -name "*.iso" -type f | head -1)

if [[ -n "$ISO_FILE" ]]; then
    ISO_SIZE=$(du -h "$ISO_FILE" | cut -f1)
    echo ""
    echo "🎉 Success! Generated ISO: $(basename "$ISO_FILE") (${ISO_SIZE})"
    echo "📍 Location: $ISO_FILE"
    
    # Generate checksums
    cd "$OUTPUT_DIR"
    echo "Generating checksums..."
    sha256sum "$(basename "$ISO_FILE")" > "$(basename "$ISO_FILE").sha256"
    md5sum "$(basename "$ISO_FILE")" > "$(basename "$ISO_FILE").md5"
    
    echo ""
    echo "✅ Build completed successfully!"
    echo "📁 Files created:"
    ls -la "$OUTPUT_DIR"/*.iso "$OUTPUT_DIR"/*.sha256 "$OUTPUT_DIR"/*.md5 2>/dev/null || true
    
    echo ""
    echo "🚀 You can now:"
    echo "   1. Test the ISO in a virtual machine"
    echo "   2. Write it to a USB drive with: dd if=$ISO_FILE of=/dev/sdX bs=4M status=progress"
    echo "   3. Boot from the USB drive to use the GUI installer"
else
    echo "❌ Error: No ISO file found after build"
    echo "Check the build logs above for errors."
    exit 1
fi