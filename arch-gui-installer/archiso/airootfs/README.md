# Airootfs Overlay Structure

This directory contains the airootfs overlay for the Arch GUI Installer ISO. Files in this directory will be copied to the live ISO filesystem during the build process.

## Structure Overview

### `/usr/local/bin/`
- `arch-gui-installer` - Main launcher script for the GUI installer
- `start-display-manager.sh` - Display manager startup script that launches Sway with the installer

### `/usr/local/share/arch-gui-installer/`
Complete GUI installer application with all Python modules:

- `main.py` - Main application entry point
- `gui/` - GTK4 GUI components
  - `installer_app.py` - Main application class
  - `screens/` - Individual installer screens
    - `base_screen.py` - Base screen class and navigation
    - `welcome_screen.py` - Welcome screen with hardware detection
    - `disk_screen.py` - Disk selection and partitioning
    - `user_screen.py` - User account creation
    - `progress_screen.py` - Installation progress monitoring
- `config/` - Configuration generation for archinstall
  - `models.py` - Data models
  - `generator.py` - Archinstall config generator
- `hardware/` - Hardware detection
  - `detector.py` - USB speed and hardware detection
- `network/` - Network configuration
  - `manager.py` - NetworkManager backend

### `/etc/systemd/system/`
- `arch-gui-installer.service` - Systemd service for auto-starting the installer
- `multi-user.target.wants/` - Service symlinks for auto-enabling

### `/etc/skel/.config/`
Pre-configured end_4 dotfiles structure:
- `hypr/hyprland.conf` - Hyprland window manager configuration
- `waybar/` - Status bar configuration and styling
- `wofi/` - Application launcher configuration and styling
- `mako/config` - Notification daemon configuration
- `alacritty/alacritty.yml` - Terminal emulator configuration

### `/etc/sway/config`
Sway compositor configuration for the live ISO environment

### `/etc/passwd` and `/etc/shadow`
User account configuration for the live environment

## Features Implemented

1. **Complete GUI Installer Application**
   - GTK4-based interface with Adwaita styling
   - Hardware detection and display manager selection
   - Network configuration with NetworkManager integration
   - Disk selection with automatic partitioning
   - User account creation with validation
   - Real-time installation progress monitoring

2. **Automatic Startup System**
   - Systemd service automatically starts the installer
   - Sway compositor provides the GUI environment
   - NetworkManager is pre-configured and enabled

3. **Pre-configured Desktop Environment**
   - End_4 rice dotfiles in `/etc/skel/`
   - Hyprland configuration with keybindings
   - Waybar status bar with network, audio, and time
   - Wofi application launcher with custom styling
   - Mako notification daemon
   - Alacritty terminal with Catppuccin theme

4. **Archinstall Integration**
   - Configuration generator converts GUI selections to archinstall format
   - Post-installation hooks for dotfiles deployment
   - Automatic service enablement (NetworkManager, SDDM, etc.)

## Installation Flow

1. ISO boots and starts NetworkManager
2. Systemd service launches the display manager script
3. Sway compositor starts in fullscreen mode
4. GUI installer application launches automatically
5. User configures network, disk, and user account
6. Archinstall performs the installation with generated config
7. Post-installation scripts deploy dotfiles and configure services
8. System reboots into fully configured Hyprland desktop

## Requirements Satisfied

This implementation satisfies the following requirements from the spec:

- **5.1, 5.2**: Archiso profile with custom packages and GUI installer
- **3.2, 3.3**: Pre-configured end_4 dotfiles included in overlay
- **1.1, 1.2**: Hardware detection and display manager selection
- **2.1-2.5**: Complete GUI installer workflow
- **3.1-3.5**: Configuration generation and post-installation setup

The airootfs overlay provides a complete, self-contained GUI installer environment that will be embedded in the custom Arch Linux ISO.