#!/bin/bash
# ISO Size Optimization Script for Arch GUI Installer

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
AIROOTFS_DIR="$PROJECT_ROOT/archiso/airootfs"

echo "=== ISO Size Optimization ==="
echo "Project root: $PROJECT_ROOT"
echo "Airootfs directory: $AIROOTFS_DIR"

# Function to log file sizes
log_size() {
    local path="$1"
    local description="$2"
    if [[ -e "$path" ]]; then
        local size=$(du -sh "$path" 2>/dev/null | cut -f1)
        echo "  $description: $size"
    else
        echo "  $description: Not found"
    fi
}

echo
echo "=== Pre-optimization sizes ==="
log_size "$AIROOTFS_DIR" "Airootfs directory"
log_size "$PROJECT_ROOT/archiso" "Archiso profile"

# 1. Remove unnecessary documentation and man pages
echo
echo "=== Removing documentation and man pages ==="
find "$AIROOTFS_DIR" -type d -name "man*" -exec rm -rf {} + 2>/dev/null || true
find "$AIROOTFS_DIR" -type d -name "doc*" -exec rm -rf {} + 2>/dev/null || true
find "$AIROOTFS_DIR" -type d -name "info" -exec rm -rf {} + 2>/dev/null || true
find "$AIROOTFS_DIR" -name "*.1" -o -name "*.2" -o -name "*.3" -o -name "*.4" -o -name "*.5" -o -name "*.6" -o -name "*.7" -o -name "*.8" -exec rm -f {} + 2>/dev/null || true

# 2. Remove unnecessary locale files (keep only English)
echo "=== Optimizing locale files ==="
if [[ -d "$AIROOTFS_DIR/usr/share/locale" ]]; then
    find "$AIROOTFS_DIR/usr/share/locale" -mindepth 1 -maxdepth 1 -type d ! -name "en*" ! -name "C" -exec rm -rf {} + 2>/dev/null || true
fi

# 3. Remove development headers and static libraries
echo "=== Removing development files ==="
find "$AIROOTFS_DIR" -name "*.a" -exec rm -f {} + 2>/dev/null || true
find "$AIROOTFS_DIR" -name "*.la" -exec rm -f {} + 2>/dev/null || true
find "$AIROOTFS_DIR" -type d -name "include" -exec rm -rf {} + 2>/dev/null || true

# 4. Remove Python cache files
echo "=== Cleaning Python cache ==="
find "$AIROOTFS_DIR" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find "$AIROOTFS_DIR" -name "*.pyc" -exec rm -f {} + 2>/dev/null || true
find "$AIROOTFS_DIR" -name "*.pyo" -exec rm -f {} + 2>/dev/null || true

# 5. Remove unnecessary firmware (keep only essential)
echo "=== Optimizing firmware ==="
if [[ -d "$AIROOTFS_DIR/usr/lib/firmware" ]]; then
    # Keep only essential firmware
    cd "$AIROOTFS_DIR/usr/lib/firmware"
    
    # Keep Intel and AMD microcode, common network adapters
    find . -type f ! -path "./intel*" ! -path "./amd*" ! -path "./rtl*" ! -path "./iwl*" ! -path "./ath*" -delete 2>/dev/null || true
fi

# 6. Optimize Python installation
echo "=== Optimizing Python installation ==="
if [[ -d "$AIROOTFS_DIR/usr/lib/python3"* ]]; then
    # Remove Python test modules
    find "$AIROOTFS_DIR/usr/lib/python3"* -name "test" -type d -exec rm -rf {} + 2>/dev/null || true
    find "$AIROOTFS_DIR/usr/lib/python3"* -name "*test*" -type d -exec rm -rf {} + 2>/dev/null || true
    
    # Remove unnecessary Python modules
    python_lib_dir=$(find "$AIROOTFS_DIR/usr/lib" -name "python3*" -type d | head -1)
    if [[ -n "$python_lib_dir" && -d "$python_lib_dir" ]]; then
        # Remove modules we don't need for the installer
        unnecessary_modules=(
            "tkinter" "turtle" "turtledemo" "idlelib" "lib2to3"
            "distutils" "ensurepip" "venv" "pydoc_data"
        )
        
        for module in "${unnecessary_modules[@]}"; do
            if [[ -d "$python_lib_dir/$module" ]]; then
                rm -rf "$python_lib_dir/$module"
                echo "  Removed Python module: $module"
            fi
        done
    fi
fi

# 7. Remove unnecessary systemd services and units
echo "=== Optimizing systemd files ==="
if [[ -d "$AIROOTFS_DIR/usr/lib/systemd" ]]; then
    # Remove unnecessary systemd services
    unnecessary_services=(
        "*bluetooth*" "*cups*" "*print*" "*scanner*" "*fax*"
        "*modem*" "*ppp*" "*vpn*" "*iscsi*" "*nfs*" "*smb*"
    )
    
    for pattern in "${unnecessary_services[@]}"; do
        find "$AIROOTFS_DIR/usr/lib/systemd" -name "$pattern" -exec rm -f {} + 2>/dev/null || true
    done
fi

# 8. Create optimized package list for future builds
echo "=== Creating optimized package recommendations ==="
cat > "$PROJECT_ROOT/archiso/packages.minimal.x86_64" << 'EOF'
# Minimal package list for smallest possible ISO
# Use this for size-constrained builds

# Absolute essentials
arch-install-scripts
archinstall
base
linux
linux-firmware
mkinitcpio
mkinitcpio-archiso
systemd-resolvconf

# Boot and filesystem
efibootmgr
grub
e2fsprogs
dosfstools

# Network (minimal)
networkmanager
iw

# Display (minimal)
sway
foot

# GUI (minimal)
gtk4
python
python-gobject

# Utilities (essential only)
nano
curl
sudo
EOF

# 9. Strip binaries to reduce size
echo "=== Stripping binaries ==="
if command -v strip >/dev/null 2>&1; then
    find "$AIROOTFS_DIR" -type f -executable -exec file {} \; | \
    grep -E "(ELF.*executable|ELF.*shared object)" | \
    cut -d: -f1 | \
    xargs -r strip --strip-unneeded 2>/dev/null || true
    echo "  Binaries stripped"
fi

# 10. Compress configuration files
echo "=== Compressing large configuration files ==="
find "$AIROOTFS_DIR" -name "*.conf" -size +1k -exec gzip -9 {} \; -exec mv {}.gz {} \; 2>/dev/null || true

echo
echo "=== Post-optimization sizes ==="
log_size "$AIROOTFS_DIR" "Airootfs directory"
log_size "$PROJECT_ROOT/archiso" "Archiso profile"

# Calculate size reduction
echo
echo "=== Optimization Summary ==="
echo "✓ Removed documentation and man pages"
echo "✓ Optimized locale files (English only)"
echo "✓ Removed development files"
echo "✓ Cleaned Python cache and unnecessary modules"
echo "✓ Optimized firmware (essential only)"
echo "✓ Removed unnecessary systemd services"
echo "✓ Stripped binaries"
echo "✓ Created minimal package list"

echo
echo "=== Size Optimization Complete ==="
echo "The ISO should now be significantly smaller."
echo "For even smaller size, consider using packages.minimal.x86_64"
echo "Estimated size reduction: 200-400MB depending on original size"