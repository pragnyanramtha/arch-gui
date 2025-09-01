# Arch GUI Installer - Build Documentation

This document provides comprehensive instructions for building the Arch GUI Installer ISO, including requirements, build process, testing, and troubleshooting.

## Table of Contents

- [System Requirements](#system-requirements)
- [Build Dependencies](#build-dependencies)
- [Build Process](#build-process)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Advanced Configuration](#advanced-configuration)

## System Requirements

### Host System
- **Operating System**: Arch Linux (required)
- **Architecture**: x86_64
- **Memory**: Minimum 4GB RAM (8GB recommended)
- **Disk Space**: Minimum 8GB free space (for build artifacts and temporary files)
- **Network**: Internet connection (for package downloads)

### Privileges
- Root access (sudo) is required for the build process
- The build process uses `mkarchiso` which requires root privileges

## Build Dependencies

### Required Packages

Install the following packages on your Arch Linux system:

```bash
sudo pacman -S archiso arch-install-scripts squashfs-tools libisoburn dosfstools lynx git make
```

### Optional Packages (for testing)

```bash
sudo pacman -S qemu-desktop expect cdrtools
```

### Package Descriptions

- **archiso**: Core tool for building Arch Linux ISOs
- **arch-install-scripts**: Installation scripts (genfstab, arch-chroot, etc.)
- **squashfs-tools**: Tools for creating compressed filesystem images
- **libisoburn**: Library for burning ISO images
- **dosfstools**: FAT filesystem utilities
- **lynx**: Text-based web browser (used by archiso)
- **git**: Version control system
- **make**: Build automation tool
- **qemu-desktop**: Virtual machine for testing (optional)
- **expect**: Automated interaction tool for testing (optional)
- **cdrtools**: CD/DVD creation tools for testing (optional)

## Build Process

### Quick Start

1. **Validate your system**:
   ```bash
   ./scripts/validate-config.sh
   ```

2. **Build the ISO**:
   ```bash
   make build
   # or directly:
   sudo ./scripts/build-iso.sh
   ```

3. **Test the ISO** (optional):
   ```bash
   ./scripts/test-iso.sh
   ```

### Detailed Build Steps

#### Step 1: Environment Validation

Before building, validate your environment:

```bash
# Run comprehensive validation
./scripts/validate-config.sh

# Or run quick validation
./scripts/validate-config.sh --quick
```

This will check:
- System requirements (Arch Linux, disk space, memory)
- Build dependencies (required packages)
- Project structure (files and directories)
- Configuration files (syntax and content)
- Source code (Python syntax)
- File permissions
- Network connectivity

#### Step 2: Build Configuration

The build uses the following key files:

- `archiso/profiledef.sh`: ISO profile definition
- `archiso/packages.x86_64`: Package list for the ISO
- `archiso/pacman.conf`: Pacman configuration
- `archiso/airootfs/`: File overlay for the live system

#### Step 3: ISO Build

Run the build script with root privileges:

```bash
sudo ./scripts/build-iso.sh
```

The build process will:
1. Validate system requirements and dependencies
2. Validate archiso configuration
3. Clean previous build artifacts
4. Run `mkarchiso` to build the ISO
5. Generate checksums (SHA256 and MD5)
6. Create a build report

#### Step 4: Build Output

After successful build, you'll find:

```
out/
├── arch-gui-installer-YYYY.MM.DD-x86_64.iso    # The ISO file
├── arch-gui-installer-YYYY.MM.DD-x86_64.iso.sha256  # SHA256 checksum
├── arch-gui-installer-YYYY.MM.DD-x86_64.iso.md5     # MD5 checksum
├── build-report-YYYYMMDD-HHMMSS.txt            # Build report
├── logs/
│   └── build-YYYYMMDD-HHMMSS.log               # Detailed build log
└── work/                                        # Temporary build files
```

## Testing

### Automated Testing

Test the generated ISO:

```bash
./scripts/test-iso.sh
```

This will:
- Validate ISO structure
- Test boot process in QEMU (if KVM available)
- Test UEFI boot mode
- Generate a test report

### Manual Testing

1. **Virtual Machine Testing**:
   ```bash
   # Boot in QEMU
   qemu-system-x86_64 -enable-kvm -m 2048 -cdrom out/arch-gui-installer-*.iso
   ```

2. **Physical Hardware Testing**:
   - Write ISO to USB drive: `dd if=out/arch-gui-installer-*.iso of=/dev/sdX bs=4M status=progress`
   - Boot from USB drive
   - Test installation process

### Test Scenarios

- Boot from USB 2.0 drive (tests lightweight display manager)
- Boot from USB 3.0+ drive (tests full Hyprland experience)
- Network configuration (WiFi and Ethernet)
- Disk partitioning and installation
- Post-installation configuration

## Troubleshooting

### Common Build Issues

#### 1. Permission Denied
```
Error: This script must be run as root (use sudo)
```
**Solution**: Run the build script with sudo:
```bash
sudo ./scripts/build-iso.sh
```

#### 2. Missing Dependencies
```
Error: Missing required package: archiso
```
**Solution**: Install missing packages:
```bash
sudo pacman -S archiso arch-install-scripts squashfs-tools libisoburn dosfstools lynx
```

#### 3. Insufficient Disk Space
```
Error: Insufficient disk space. Need 4GB, have 2GB
```
**Solution**: Free up disk space or use a different build location:
```bash
# Clean previous builds
make clean
# Or manually remove old files
sudo rm -rf out/work
rm -f out/*.iso
```

#### 4. Network Issues
```
Warning: Cannot access Arch Linux mirrors
```
**Solution**: Check internet connection and DNS:
```bash
ping archlinux.org
curl -I https://archlinux.org/mirrorlist/
```

#### 5. Configuration Errors
```
Error: profiledef.sh has syntax errors
```
**Solution**: Check and fix syntax in configuration files:
```bash
bash -n archiso/profiledef.sh
```

### Build Log Analysis

Check the build log for detailed error information:
```bash
# View latest build log
tail -f out/logs/build-*.log

# Search for errors
grep -i error out/logs/build-*.log
```

### Recovery Steps

1. **Clean build environment**:
   ```bash
   make clean
   sudo rm -rf out/work
   ```

2. **Validate configuration**:
   ```bash
   ./scripts/validate-config.sh
   ```

3. **Check system resources**:
   ```bash
   df -h .          # Check disk space
   free -h          # Check memory
   ```

4. **Update system**:
   ```bash
   sudo pacman -Syu
   ```

## Advanced Configuration

### Customizing the ISO

#### Adding Packages

Edit `archiso/packages.x86_64` to add or remove packages:
```bash
# Add a package
echo "your-package-name" >> archiso/packages.x86_64

# Remove duplicates and sort
sort -u archiso/packages.x86_64 -o archiso/packages.x86_64
```

#### Modifying Boot Configuration

Edit boot configuration files:
- `archiso/efiboot/loader/entries/`: UEFI boot entries
- `archiso/syslinux/syslinux.cfg`: BIOS boot configuration

#### Customizing Live Environment

Modify files in `archiso/airootfs/` to customize the live environment:
- System configuration files
- User dotfiles
- Custom scripts and applications

### Build Optimization

#### Parallel Builds

Enable parallel compression for faster builds:
```bash
# Edit archiso/profiledef.sh
airootfs_image_tool_options=('-comp' 'xz' '-Xbcj' 'x86' '-b' '1M' '-Xdict-size' '1M' '-T' '0')
```

#### Memory Usage

Adjust memory usage for large builds:
```bash
# Increase available memory for build process
export TMPDIR=/path/to/large/tmpdir
```

### Continuous Integration

For automated builds, use the validation and build scripts:

```bash
#!/bin/bash
# CI build script
set -e

# Validate environment
./scripts/validate-config.sh --quick

# Build ISO
sudo ./scripts/build-iso.sh

# Test ISO (if testing environment available)
if [[ -r /dev/kvm ]]; then
    ./scripts/test-iso.sh --structure
fi

# Archive artifacts
tar -czf build-artifacts.tar.gz out/*.iso out/*.sha256 out/*.md5
```

## Build Script Reference

### build-iso.sh Options

The build script supports the following features:
- Comprehensive validation before building
- Detailed logging with timestamps
- Automatic cleanup of previous builds
- Checksum generation
- Build reporting

### validate-config.sh Options

```bash
./scripts/validate-config.sh [options]

Options:
  --help, -h     Show help message
  --quick        Run only essential checks
  --report       Generate detailed report only
```

### test-iso.sh Options

```bash
./scripts/test-iso.sh [options]

Options:
  --help, -h     Show help message
  --structure    Test only ISO structure
  --boot         Test only boot process
```

## Support and Contributing

### Getting Help

1. Check the build logs in `out/logs/`
2. Run validation script: `./scripts/validate-config.sh`
3. Review this documentation
4. Check the project README.md

### Reporting Issues

When reporting build issues, include:
- Output of `./scripts/validate-config.sh`
- Relevant build log excerpts
- System information (`uname -a`, `free -h`, `df -h`)
- Steps to reproduce the issue

### Contributing

1. Test your changes with the validation script
2. Ensure builds complete successfully
3. Test the generated ISO
4. Update documentation as needed

## Version History

- **v1.0**: Initial build system with basic archiso integration
- **v1.1**: Added comprehensive validation and testing
- **v1.2**: Enhanced error handling and reporting
- **v1.3**: Added automated testing capabilities

---

For more information, see the main project README.md and the requirements/design documents in `.kiro/specs/arch-gui-installer/`.