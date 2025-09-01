# Build Scripts Documentation

This directory contains the build automation scripts for the Arch GUI Installer project.

## Scripts Overview

### build-iso.sh
**Purpose**: Main ISO build script with comprehensive validation and error handling.

**Features**:
- System requirements validation
- Dependency checking
- Configuration validation
- Automated ISO building with mkarchiso
- Checksum generation (SHA256, MD5)
- Detailed logging and reporting
- Error handling and cleanup

**Usage**:
```bash
sudo ./scripts/build-iso.sh
```

**Requirements**:
- Must be run as root (sudo)
- Arch Linux system
- archiso and dependencies installed
- Minimum 4GB free disk space

**Output**:
- ISO file in `out/` directory
- Build logs in `out/logs/`
- Checksums and build report

### test-iso.sh
**Purpose**: Automated testing script for generated ISO files.

**Features**:
- ISO structure validation
- Boot process testing in QEMU
- UEFI boot mode testing
- Automated test reporting
- Multiple test scenarios

**Usage**:
```bash
# Full test suite
./scripts/test-iso.sh

# Structure test only
./scripts/test-iso.sh --structure

# Boot test only (requires KVM)
./scripts/test-iso.sh --boot
```

**Requirements**:
- Generated ISO file in `out/` directory
- QEMU for boot testing (optional)
- KVM support recommended for performance

**Output**:
- Test logs in `out/logs/`
- Test reports in `out/`

### validate-config.sh
**Purpose**: Comprehensive configuration and environment validation.

**Features**:
- System requirements checking
- Build dependency validation
- Project structure verification
- Configuration file validation
- Source code syntax checking
- Network connectivity testing
- Detailed reporting

**Usage**:
```bash
# Full validation
./scripts/validate-config.sh

# Quick validation (essential checks only)
./scripts/validate-config.sh --quick

# Generate report only
./scripts/validate-config.sh --report
```

**Requirements**:
- Arch Linux system
- Project files in correct structure

**Output**:
- Validation results to console
- Detailed report in project root

### setup-dev-env.sh
**Purpose**: Development environment setup script.

**Features**:
- Install required packages
- Set up development tools
- Configure build environment

**Usage**:
```bash
./scripts/setup-dev-env.sh
```

## Build Workflow

### Recommended Build Process

1. **Environment Setup** (first time only):
   ```bash
   ./scripts/setup-dev-env.sh
   ```

2. **Validate Configuration**:
   ```bash
   ./scripts/validate-config.sh
   ```

3. **Build ISO**:
   ```bash
   sudo ./scripts/build-iso.sh
   ```

4. **Test ISO**:
   ```bash
   ./scripts/test-iso.sh
   ```

### Using Makefile

Alternatively, use the provided Makefile:

```bash
# Complete workflow
make all

# Individual steps
make validate
make build
make test
```

## Script Dependencies

### System Dependencies
- **Arch Linux**: Required host system
- **archiso**: Core ISO building tool
- **arch-install-scripts**: Installation utilities
- **squashfs-tools**: Filesystem compression
- **libisoburn**: ISO creation library
- **dosfstools**: FAT filesystem tools
- **lynx**: Text browser (archiso dependency)

### Optional Dependencies
- **qemu-desktop**: Virtual machine for testing
- **expect**: Automated interaction for testing
- **cdrtools**: CD/DVD tools for testing

### Install Dependencies
```bash
# Required packages
sudo pacman -S archiso arch-install-scripts squashfs-tools libisoburn dosfstools lynx git make

# Optional packages (for testing)
sudo pacman -S qemu-desktop expect cdrtools
```

## Configuration Files

The scripts work with these key configuration files:

- `archiso/profiledef.sh`: ISO profile definition
- `archiso/packages.x86_64`: Package list
- `archiso/pacman.conf`: Pacman configuration
- `archiso/airootfs/`: Live system file overlay

## Output Structure

After running the scripts, the output structure will be:

```
out/
├── arch-gui-installer-YYYY.MM.DD-x86_64.iso     # Generated ISO
├── arch-gui-installer-YYYY.MM.DD-x86_64.iso.sha256  # SHA256 checksum
├── arch-gui-installer-YYYY.MM.DD-x86_64.iso.md5     # MD5 checksum
├── build-report-YYYYMMDD-HHMMSS.txt             # Build report
├── test-report-YYYYMMDD-HHMMSS.txt              # Test report
├── validation-report-YYYYMMDD-HHMMSS.txt        # Validation report
├── logs/
│   ├── build-YYYYMMDD-HHMMSS.log                # Build log
│   └── test-YYYYMMDD-HHMMSS.log                 # Test log
└── work/                                         # Temporary build files
```

## Error Handling

### Common Issues and Solutions

1. **Permission Errors**:
   ```bash
   # Ensure scripts are executable
   chmod +x scripts/*.sh
   
   # Run build script with sudo
   sudo ./scripts/build-iso.sh
   ```

2. **Missing Dependencies**:
   ```bash
   # Install missing packages
   sudo pacman -S archiso arch-install-scripts squashfs-tools
   ```

3. **Disk Space Issues**:
   ```bash
   # Clean previous builds
   make clean
   
   # Check available space
   df -h .
   ```

4. **Configuration Errors**:
   ```bash
   # Validate configuration
   ./scripts/validate-config.sh
   
   # Check specific files
   bash -n archiso/profiledef.sh
   ```

### Log Analysis

Check logs for detailed error information:

```bash
# View latest build log
tail -f out/logs/build-*.log

# Search for errors
grep -i error out/logs/build-*.log

# View validation results
cat validation-report-*.txt
```

## Testing

### Test Types

1. **Structure Tests**: Validate ISO file structure and contents
2. **Boot Tests**: Test ISO boot process in virtual machine
3. **UEFI Tests**: Test UEFI boot compatibility

### Test Requirements

- **KVM Support**: Required for efficient boot testing
- **Memory**: Minimum 2GB for VM testing
- **QEMU**: Virtual machine software

### Manual Testing

For manual testing beyond automated scripts:

```bash
# Boot ISO in QEMU
qemu-system-x86_64 -enable-kvm -m 2048 -cdrom out/arch-gui-installer-*.iso

# Write to USB for physical testing
sudo dd if=out/arch-gui-installer-*.iso of=/dev/sdX bs=4M status=progress
```

## Customization

### Adding Packages

Edit `archiso/packages.x86_64`:
```bash
echo "new-package-name" >> archiso/packages.x86_64
sort -u archiso/packages.x86_64 -o archiso/packages.x86_64
```

### Modifying Configuration

Edit configuration files in `archiso/`:
- `profiledef.sh`: ISO metadata and build options
- `pacman.conf`: Package manager configuration
- `airootfs/`: Live system file overlay

### Custom Scripts

Add custom functionality by:
1. Modifying existing scripts
2. Adding new scripts to this directory
3. Updating the Makefile accordingly

## Continuous Integration

For automated builds:

```bash
#!/bin/bash
# CI script example
set -e

# Validate
./scripts/validate-config.sh --quick

# Build
sudo ./scripts/build-iso.sh

# Test (if testing environment available)
if [[ -r /dev/kvm ]]; then
    ./scripts/test-iso.sh --structure
fi

# Archive results
tar -czf artifacts.tar.gz out/*.iso out/*.sha256 out/*.md5
```

## Support

For issues with the build scripts:

1. Run validation script: `./scripts/validate-config.sh`
2. Check build logs in `out/logs/`
3. Review error messages and suggested solutions
4. Consult the main BUILD.md documentation

## Version History

- **v1.0**: Basic build script with archiso integration
- **v1.1**: Added comprehensive validation and error handling
- **v1.2**: Added automated testing capabilities
- **v1.3**: Enhanced reporting and documentation