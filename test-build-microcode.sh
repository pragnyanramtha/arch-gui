#!/bin/bash
# Test build to verify microcode files are created

set -e

echo "Testing microcode in build output..."

# Check if there's a previous build
if [[ -d "out/work" ]]; then
    echo "Checking previous build for microcode files..."
    
    # Check if microcode files exist in the ISO structure
    if [[ -f "out/work/iso/arch/boot/intel-ucode.img" ]]; then
        echo "✓ Intel microcode found in ISO: $(ls -lh out/work/iso/arch/boot/intel-ucode.img)"
    else
        echo "✗ Intel microcode missing from ISO boot directory"
    fi
    
    if [[ -f "out/work/iso/arch/boot/amd-ucode.img" ]]; then
        echo "✓ AMD microcode found in ISO: $(ls -lh out/work/iso/arch/boot/amd-ucode.img)"
    else
        echo "✗ AMD microcode missing from ISO boot directory"
    fi
    
    # Check if microcode files exist in the airootfs
    if [[ -f "out/work/x86_64/airootfs/boot/intel-ucode.img" ]]; then
        echo "✓ Intel microcode found in airootfs: $(ls -lh out/work/x86_64/airootfs/boot/intel-ucode.img)"
    else
        echo "✗ Intel microcode missing from airootfs boot directory"
    fi
    
    if [[ -f "out/work/x86_64/airootfs/boot/amd-ucode.img" ]]; then
        echo "✓ AMD microcode found in airootfs: $(ls -lh out/work/x86_64/airootfs/boot/amd-ucode.img)"
    else
        echo "✗ AMD microcode missing from airootfs boot directory"
    fi
    
    # Check initramfs for microcode
    echo "Checking if initramfs contains microcode..."
    if [[ -f "out/work/x86_64/airootfs/boot/initramfs-linux.img" ]]; then
        if bsdtar -tf "out/work/x86_64/airootfs/boot/initramfs-linux.img" | grep -q "early_cpio\|microcode"; then
            echo "✓ Initramfs contains microcode"
        else
            echo "✗ Initramfs does not contain microcode"
        fi
    fi
    
else
    echo "No previous build found. Run a build first to test microcode inclusion."
fi

echo "Build microcode test completed."