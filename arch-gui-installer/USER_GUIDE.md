# Arch GUI Installer - User Guide

## Table of Contents
1. [Overview](#overview)
2. [System Requirements](#system-requirements)
3. [Getting Started](#getting-started)
4. [Installation Process](#installation-process)
5. [Troubleshooting](#troubleshooting)
6. [Advanced Options](#advanced-options)
7. [Post-Installation](#post-installation)
8. [FAQ](#faq)

## Overview

The Arch GUI Installer is a simplified graphical installer for Arch Linux that provides:

- **Automatic Hardware Detection**: Detects USB speed and optimizes performance accordingly
- **Simplified Configuration**: Minimal user input required with sensible defaults
- **Pre-configured Desktop**: Includes end_4 dotfiles with Hyprland desktop environment
- **Error-Proof Operation**: Comprehensive error handling and recovery mechanisms
- **Offline Capable**: All components included in the ISO (no internet required for basic installation)

### Key Features

✅ **Automatic USB Speed Detection** - Optimizes interface based on storage speed  
✅ **Network Configuration** - Easy WiFi and Ethernet setup  
✅ **Auto-Partitioning** - Intelligent disk partitioning with encryption options  
✅ **User Account Setup** - Simple username and password configuration  
✅ **Pre-configured Rice** - Beautiful Hyprland desktop with end_4 dotfiles  
✅ **Error Recovery** - Automatic error detection and recovery  

## System Requirements

### Minimum Requirements
- **Memory**: 1GB RAM (2GB+ recommended)
- **Storage**: 8GB available disk space (16GB+ recommended)
- **Architecture**: x86_64 (64-bit)
- **Boot**: UEFI or BIOS support
- **USB**: Any USB 2.0+ port for installation media

### Recommended Requirements
- **Memory**: 4GB+ RAM for optimal performance
- **Storage**: 32GB+ SSD/NVMe for best experience
- **Network**: WiFi or Ethernet for package updates
- **USB**: USB 3.0+ for faster installation

### Hardware Compatibility
- **Graphics**: Intel, AMD, or NVIDIA (basic drivers included)
- **Network**: Most WiFi and Ethernet adapters supported
- **Storage**: SATA, NVMe, eMMC, and USB storage devices
- **Boot**: UEFI Secure Boot compatible

## Getting Started

### 1. Download the ISO

Download the latest Arch GUI Installer ISO from the releases page:
```
arch-gui-installer-YYYY.MM.DD.iso
```

### 2. Create Installation Media

**Using `dd` (Linux/macOS):**
```bash
sudo dd if=arch-gui-installer-YYYY.MM.DD.iso of=/dev/sdX bs=4M status=progress
sudo sync
```

**Using Rufus (Windows):**
1. Download and run Rufus
2. Select your USB drive
3. Select the ISO file
4. Use DD image mode
5. Click Start

**Using Balena Etcher (Cross-platform):**
1. Download and install Balena Etcher
2. Select the ISO file
3. Select your USB drive
4. Click Flash

### 3. Boot from USB

1. Insert the USB drive into your target computer
2. Restart and enter BIOS/UEFI settings (usually F2, F12, or Del)
3. Set USB drive as first boot priority
4. Save and exit BIOS/UEFI
5. The installer will boot automatically

## Installation Process

The installation process consists of 6 simple steps:

### Step 1: Network Configuration
- **WiFi Setup**: Select your network and enter password
- **Ethernet**: Automatically detected if connected
- **Offline Mode**: Skip if no internet connection available

**Tips:**
- Internet connection enables package updates during installation
- Offline installation uses packages included in the ISO
- Network can be configured later if skipped

### Step 2: Welcome Screen
- Displays detected hardware information
- Shows USB speed and performance optimizations applied
- Confirms system readiness for installation

### Step 3: Disk Selection
- **Automatic Partitioning**: Recommended for most users
- **Encryption**: Optional full-disk encryption with LUKS
- **Target Disk**: Select installation destination

**Partitioning Scheme (Automatic):**
- EFI System Partition: 512MB (UEFI systems)
- Boot Partition: 1GB (BIOS systems)
- Root Partition: Remaining space
- Swap: Automatically sized based on RAM

### Step 4: User Account
- **Username**: Create your user account
- **Password**: Set a secure password
- **Admin Rights**: User automatically added to sudo group

**Password Requirements:**
- Minimum 8 characters recommended
- Mix of letters, numbers, and symbols
- Avoid common passwords

### Step 5: Installation Confirmation
- Review all settings before installation
- Displays summary of:
  - Target disk and partitioning
  - User account information
  - Network configuration
  - Desktop environment (Hyprland with end_4 rice)

### Step 6: Installation Progress
- Real-time progress display
- Installation phases:
  1. Disk partitioning and formatting
  2. Base system installation
  3. Bootloader configuration
  4. User account creation
  5. Desktop environment setup
  6. Dotfiles installation

**Installation Time:**
- USB 2.0: 15-30 minutes
- USB 3.0+: 8-15 minutes
- NVMe/SSD: 5-10 minutes

## Troubleshooting

### Common Issues

#### 1. Boot Issues

**Problem**: ISO won't boot or shows black screen
**Solutions:**
- Verify ISO integrity with checksum
- Try different USB port (USB 2.0 if USB 3.0 fails)
- Disable Secure Boot in BIOS/UEFI
- Use different USB creation tool (try Rufus DD mode)

**Problem**: "No bootable device" error
**Solutions:**
- Ensure USB drive is set as first boot priority
- Try Legacy/BIOS mode instead of UEFI
- Check if USB drive is properly created

#### 2. Hardware Detection Issues

**Problem**: Hardware not detected correctly
**Solutions:**
- Check system logs: `journalctl -b`
- Try different USB port for better detection
- Ensure all hardware is properly connected
- Update BIOS/UEFI firmware if available

**Problem**: USB speed detection fails
**Solutions:**
- Installer will use conservative defaults
- Performance may be reduced but installation will continue
- Try different USB port or cable

#### 3. Network Issues

**Problem**: WiFi network not found
**Solutions:**
- Ensure WiFi is enabled in BIOS/UEFI
- Check if network is broadcasting (not hidden)
- Try connecting to different network
- Use Ethernet connection if available

**Problem**: Cannot connect to WiFi
**Solutions:**
- Verify password is correct
- Check network security type (WPA2 recommended)
- Try restarting NetworkManager: `systemctl restart NetworkManager`
- Use manual network configuration if needed

#### 4. Installation Failures

**Problem**: Installation stops or fails
**Solutions:**
- Check available disk space (minimum 8GB)
- Verify target disk is not corrupted
- Try different target disk
- Check installation logs in `/tmp/arch-gui-installer.log`

**Problem**: Bootloader installation fails
**Solutions:**
- Ensure target disk has proper partition table
- For UEFI: Verify EFI partition exists and is mounted
- For BIOS: Ensure MBR is not corrupted
- Try manual bootloader installation

#### 5. GUI Issues

**Problem**: GUI doesn't start or crashes
**Solutions:**
- Check graphics drivers: `lspci | grep VGA`
- Try different display manager: `systemctl start sway`
- Check system resources: `free -h` and `df -h`
- Review error logs: `journalctl -u arch-gui-installer`

**Problem**: Display resolution issues
**Solutions:**
- GUI automatically adjusts to display
- Try different display connection (HDMI, VGA, etc.)
- Check monitor compatibility
- Use external monitor if laptop display fails

### Advanced Troubleshooting

#### Accessing Logs
```bash
# Installation log
tail -f /tmp/arch-gui-installer.log

# System journal
journalctl -b -f

# Hardware information
lshw -short
lsblk
lsusb
```

#### Manual Network Configuration
```bash
# List network interfaces
ip link show

# Connect to WiFi manually
iwctl station wlan0 connect "NetworkName"

# Check connection
ping -c 3 google.com
```

#### Recovery Mode
If the installer fails completely:

1. **Drop to Shell**: Press `Ctrl+Alt+F2` for terminal
2. **Manual Installation**: Use standard Arch installation process
3. **Rescue Mode**: Boot from different media and chroot into system
4. **Hardware Test**: Run `memtest86+` to check RAM

#### Performance Optimization

**For Slow USB Drives:**
- Use USB 3.0 port if available
- Close unnecessary applications
- Ensure adequate free space on target disk

**For Low Memory Systems:**
- Close browser tabs and applications
- Use swap file during installation
- Consider text-mode installation

## Advanced Options

### Custom Partitioning
While the installer uses automatic partitioning by default, you can manually partition before running the installer:

```bash
# Example manual partitioning
fdisk /dev/sdX
# Create partitions as needed
# Then run the installer
```

### Offline Installation
The installer works completely offline using packages included in the ISO:

- All essential packages included
- Desktop environment pre-configured
- No internet required for basic installation
- Network can be configured post-installation

### Encryption Setup
Full-disk encryption is available during installation:

- Uses LUKS encryption
- Password required at boot
- Protects all data on disk
- Slight performance impact

### Custom Configuration
Advanced users can modify the installation:

```bash
# Access installer configuration
/usr/local/share/arch-gui-installer/config/

# Modify package lists
/usr/local/share/arch-gui-installer/packages/

# Custom dotfiles
/usr/local/share/arch-gui-installer/dotfiles/
```

## Post-Installation

### First Boot
After installation completes:

1. **Remove USB Drive**: Safely eject installation media
2. **Reboot System**: System will restart automatically
3. **Login**: Use the username and password you created
4. **Desktop Environment**: Hyprland with end_4 rice loads automatically

### Initial Setup
On first login:

1. **Network**: Configure WiFi if not done during installation
2. **Updates**: Run system updates
   ```bash
   sudo pacman -Syu
   ```
3. **Additional Software**: Install additional packages as needed
4. **Customization**: Modify dotfiles and configuration

### Desktop Environment
The installed system includes:

- **Window Manager**: Hyprland (Wayland compositor)
- **Status Bar**: Waybar with custom configuration
- **Application Launcher**: Wofi
- **Terminal**: Foot terminal emulator
- **Notifications**: Mako notification daemon
- **File Manager**: Thunar (can be installed post-installation)

### Customization
The end_4 dotfiles provide:

- **Themes**: Dark theme with custom colors
- **Keybindings**: Vim-like navigation
- **Workspaces**: Multiple workspace configuration
- **Applications**: Pre-configured application settings

### Package Management
Standard Arch Linux package management:

```bash
# Update system
sudo pacman -Syu

# Install packages
sudo pacman -S package-name

# Search packages
pacman -Ss search-term

# Remove packages
sudo pacman -R package-name
```

### AUR Support
Enable AUR (Arch User Repository) support:

```bash
# Install yay AUR helper
git clone https://aur.archlinux.org/yay.git
cd yay
makepkg -si

# Install AUR packages
yay -S aur-package-name
```

## FAQ

### General Questions

**Q: Is this official Arch Linux?**
A: This is an unofficial installer that installs official Arch Linux with a pre-configured desktop environment.

**Q: Can I use this for servers?**
A: This installer is designed for desktop use. For servers, use the official Arch Linux installation process.

**Q: Is internet required?**
A: No, the installer works offline. Internet connection enables package updates and additional features.

**Q: How much disk space is needed?**
A: Minimum 8GB, recommended 16GB+. The base installation uses about 4-6GB.

### Technical Questions

**Q: What packages are included?**
A: Base Arch Linux system, Hyprland, essential utilities, and development tools. See `packages.x86_64` for complete list.

**Q: Can I customize the installation?**
A: Yes, advanced users can modify configuration files and package lists before building custom ISO.

**Q: Is Secure Boot supported?**
A: Yes, the installer is compatible with UEFI Secure Boot.

**Q: What filesystems are supported?**
A: ext4 (default), btrfs, and other standard Linux filesystems.

### Troubleshooting Questions

**Q: Installation failed, what now?**
A: Check logs in `/tmp/arch-gui-installer.log`, ensure hardware compatibility, and try again with different settings.

**Q: GUI won't start after installation?**
A: Check graphics drivers, try different display connection, or use text mode login to troubleshoot.

**Q: How do I get help?**
A: Check this guide, review logs, search Arch Linux documentation, or ask in community forums.

**Q: Can I dual boot with Windows?**
A: Yes, but requires manual partitioning. Backup important data before attempting dual boot setup.

### Performance Questions

**Q: Why is installation slow?**
A: USB 2.0 drives are slower. Use USB 3.0+ for better performance. Installation time varies by hardware.

**Q: How do I optimize performance?**
A: Use SSD/NVMe storage, ensure adequate RAM, use USB 3.0+ installation media, and keep system updated.

**Q: Can I run this on old hardware?**
A: Yes, minimum requirements are modest. Performance may be reduced on very old hardware.

---

## Support and Resources

- **Documentation**: [Arch Linux Wiki](https://wiki.archlinux.org/)
- **Community**: [Arch Linux Forums](https://bbs.archlinux.org/)
- **IRC**: #archlinux on Libera.Chat
- **Reddit**: r/archlinux

For issues specific to this installer, check the project repository and issue tracker.

---

*This guide covers the essential information for using the Arch GUI Installer. For advanced topics and detailed technical information, refer to the official Arch Linux documentation.*