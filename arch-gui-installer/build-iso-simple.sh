#!/bin/bash
# Simple ISO build script for Arch GUI Installer

set -e

# Configuration
PROJECT_DIR="$(pwd)"
ARCHISO_DIR="$PROJECT_DIR/archiso"
OUTPUT_DIR="$PROJECT_DIR/out"

echo "Building Arch GUI Installer ISO..."
echo "Project directory: $PROJECT_DIR"
echo "Archiso profile: $ARCHISO_DIR"
echo "Output directory: $OUTPUT_DIR"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Clean previous builds
if [[ -d "$OUTPUT_DIR/work" ]]; then
    echo "Cleaning previous build artifacts..."
    rm -rf "$OUTPUT_DIR/work"
fi

# Remove old ISOs
rm -f "$OUTPUT_DIR"/*.iso

# Check if we have the required files
if [[ ! -f "$ARCHISO_DIR/profiledef.sh" ]]; then
    echo "Error: profiledef.sh not found in $ARCHISO_DIR"
    exit 1
fi

if [[ ! -f "$ARCHISO_DIR/packages.x86_64" ]]; then
    echo "Error: packages.x86_64 not found in $ARCHISO_DIR"
    exit 1
fi

echo "Building ISO with mkarchiso..."
echo "This requires root privileges. You may be prompted for your password."

# Build the ISO
cd "$ARCHISO_DIR"
sudo mkarchiso -v -w "$OUTPUT_DIR/work" -o "$OUTPUT_DIR" .

# Check if ISO was created
ISO_FILE=$(find "$OUTPUT_DIR" -name "*.iso" -type f | head -1)

if [[ -n "$ISO_FILE" ]]; then
    ISO_SIZE=$(du -h "$ISO_FILE" | cut -f1)
    echo "Success! Generated ISO: $(basename "$ISO_FILE") (${ISO_SIZE})"
    echo "Location: $ISO_FILE"
    
    # Generate checksums
    cd "$OUTPUT_DIR"
    echo "Generating checksums..."
    sha256sum "$(basename "$ISO_FILE")" > "$(basename "$ISO_FILE").sha256"
    md5sum "$(basename "$ISO_FILE")" > "$(basename "$ISO_FILE").md5"
    
    echo "Build completed successfully!"
    echo "Files created:"
    ls -la "$OUTPUT_DIR"/*.iso "$OUTPUT_DIR"/*.sha256 "$OUTPUT_DIR"/*.md5
else
    echo "Error: No ISO file found after build"
    exit 1
fi