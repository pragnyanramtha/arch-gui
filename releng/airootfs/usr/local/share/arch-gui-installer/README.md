# GUI Installer Source Code

This directory contains the Python GTK4 GUI installer application for Arch Linux.

## Structure

- `gui/` - GTK4 GUI components (✅ **Implemented**)
  - `installer_app.py` - Main application with fullscreen sway integration
  - `screens/` - Individual installer screens
    - `base_screen.py` - Base screen class and navigation system
    - `welcome_screen.py` - Welcome screen with hardware detection
    - `disk_screen.py` - Disk selection with auto-partitioning
- `hardware/` - Hardware detection modules (✅ **Available**)
- `network/` - Network configuration (✅ **Available**)
- `config/` - Configuration generation (✅ **Implemented**)
- `install/` - Installation engine (⏳ **Planned**)
- `main.py` - Main application entry point (✅ **Implemented**)
- `arch-gui-installer` - Launcher script for archiso environment (✅ **Implemented**)
- `test_gui.py` - Test script for GUI structure validation (✅ **Implemented**)

## Current Status

### ✅ Completed (Task 4)
- **Main GTK4 Application**: Fullscreen sway integration with proper window management
- **Screen Navigation System**: Flexible screen management with history and validation
- **Welcome Screen**: Hardware detection display with real-time updates
- **Disk Selection Screen**: Auto-partitioning options with confirmation dialogs
- **Base Infrastructure**: Reusable screen components and navigation patterns

### ✅ Completed (Task 6)
- **Configuration Generation**: Archinstall-compatible config.json generation
- **Data Models**: Complete configuration data structures
- **Validation System**: Comprehensive input validation and error checking
- **Graphics Driver Support**: Automatic driver selection for Intel/AMD/NVIDIA
- **Post-Installation Hooks**: Automated system configuration and dotfiles setup

### ⏳ Planned (Future Tasks)
- Installation confirmation screen
- Progress monitoring screen
- Installation engine integration

## Usage

```bash
# Run the GUI installer directly
python3 src/main.py

# Run via launcher script (recommended for archiso)
./src/arch-gui-installer

# Test the structure
python3 src/test_gui.py
```

## Key Features

- **Fullscreen Integration**: Optimized for sway compositor in live ISO
- **Hardware Detection**: Automatic USB speed, memory, and CPU detection
- **Auto-partitioning**: Simplified disk setup with sensible defaults
- **Error Prevention**: Validation and confirmation for destructive actions
- **Consistent Styling**: Modern Adwaita design with custom theming
- **Keyboard Shortcuts**: F11 (fullscreen toggle), Escape (exit fullscreen), Ctrl+Q (quit)

## Dependencies

- Python 3.8+
- GTK4 (`python-gobject`)
- Adwaita (`libadwaita`)
- Hardware detection modules (included)

## Development

The GUI installer follows a modular screen-based architecture where each screen handles a specific part of the installation workflow. All screens inherit from `BaseScreen` and are managed by the `ScreenManager` for consistent navigation and state management.
##
 Configuration Generation

The `config/` module provides archinstall configuration generation:

### Features
- **GUI to archinstall conversion**: Converts GUI selections to archinstall-compatible config.json
- **Comprehensive validation**: Input validation and error checking for all configuration sections
- **Hardware-aware configuration**: Automatic graphics driver selection and hardware optimization
- **Flexible partitioning**: Support for UEFI/BIOS, encryption, custom swap sizes
- **Post-installation automation**: Automatic service enablement and dotfiles installation

### Usage Example
```python
from config import ConfigGenerator, GUIConfig
from config.models import PartitionConfig, UserConfig, HardwareInfo

# Create configuration from GUI selections
gui_config = GUIConfig(
    hardware=hardware_info,
    network=network_config,
    partitions=partition_config,
    user=user_config,
    desktop=desktop_config
)

# Generate archinstall configuration
generator = ConfigGenerator()
archinstall_config = generator.generate_archinstall_config(gui_config)

# Save for archinstall execution
generator.save_config_to_file(archinstall_config, "/tmp/config.json")
```

### Testing
```bash
# Run unit tests
python -m unittest config.test_generator -v

# Run example demonstration
python config/example_usage.py
```