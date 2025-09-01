# GUI Installer Components

This directory contains the GTK4-based GUI installer application for Arch Linux.

## Structure

```
gui/
├── __init__.py                 # Package initialization
├── installer_app.py           # Main GTK4 application with fullscreen sway integration
├── screens/                   # Individual installer screens
│   ├── __init__.py
│   ├── base_screen.py         # Base screen class and navigation system
│   ├── welcome_screen.py      # Welcome screen with hardware detection
│   └── disk_screen.py         # Disk selection with auto-partitioning
└── README.md                  # This file
```

## Key Features

### Main Application (`installer_app.py`)
- **Fullscreen Integration**: Automatically runs in fullscreen mode for sway compatibility
- **Screen Navigation**: Manages transitions between installer screens
- **Configuration Management**: Stores user selections throughout the workflow
- **Keyboard Shortcuts**: F11 to toggle fullscreen, Escape to exit fullscreen, Ctrl+Q to quit

### Screen Management (`base_screen.py`)
- **BaseScreen**: Abstract base class for all installer screens
- **ScreenManager**: Handles screen transitions and state management
- **Navigation**: Automatic back/next button handling with validation
- **Error Handling**: Consistent error dialogs and user feedback

### Welcome Screen (`welcome_screen.py`)
- **Hardware Detection**: Automatically detects USB speed, memory, CPU, and boot device
- **Display Manager Selection**: Shows recommended display manager based on hardware
- **Real-time Updates**: Hardware detection runs asynchronously with progress feedback
- **Feature Overview**: Displays key installer features and capabilities

### Disk Screen (`disk_screen.py`)
- **Disk Detection**: Automatically scans for available storage devices using `lsblk`
- **Auto-partitioning**: Provides automatic partitioning with sensible defaults
- **Filesystem Options**: Supports ext4 (recommended) and Btrfs filesystems
- **Encryption Support**: Optional LUKS disk encryption with user warnings
- **Confirmation Dialog**: Shows destructive action warning before proceeding

## Screen Flow

1. **Welcome** → Hardware detection and feature overview
2. **Disk** → Storage device selection and partitioning options
3. **User** → User account creation (to be implemented)
4. **Confirm** → Installation confirmation (to be implemented)
5. **Install** → Progress monitoring (to be implemented)
6. **Complete** → Success message and reboot (to be implemented)

## Dependencies

- **GTK4**: Modern GUI toolkit
- **Adwaita**: GNOME's design system for consistent styling
- **Python GObject**: Python bindings for GTK
- **Hardware Detector**: Custom hardware detection module

## Usage

```bash
# Run the GUI installer
python3 src/main.py

# Test the structure
python3 src/test_gui.py
```

## Design Principles

- **Minimal Configuration**: Reduce user decisions to essential choices only
- **Automatic Detection**: Hardware and system detection with sensible defaults
- **Error Prevention**: Validation and confirmation dialogs for destructive actions
- **Consistent Experience**: Unified styling and navigation patterns
- **Fullscreen Focus**: Optimized for sway compositor in live ISO environment

## Future Screens

The following screens will be implemented in subsequent tasks:
- User account creation screen
- Installation confirmation screen
- Progress monitoring screen
- Completion and reboot screen