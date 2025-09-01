# Post-Installation Configuration Manager

The Post-Installation Configuration Manager is responsible for copying configurations from the ISO environment to the newly installed system after archinstall completes. This ensures that the user gets a fully configured Hyprland desktop with end_4 rice immediately upon first boot.

## Overview

The `PostInstallationManager` class handles the chroot-based configuration copying system that:

1. **Prepares chroot environment** - Mounts necessary filesystems for chroot operations
2. **Copies Hyprland configuration** - Transfers window manager config from ISO to user home
3. **Copies end_4 dotfiles** - Installs complete desktop rice configuration
4. **Sets up grub bootloader** - Configures UEFI/BIOS boot with proper grub settings
5. **Configures display manager** - Sets up SDDM for Hyprland wayland sessions
6. **Installs dependencies** - Ensures all required packages for end_4 rice are installed
7. **Sets proper permissions** - Fixes ownership and permissions for user configuration files
8. **Cleans up environment** - Unmounts chroot filesystems

## Usage

### Basic Usage

```python
from config.post_install import PostInstallationManager
from config.models import GUIConfig

# Initialize manager (uses standard archinstall paths)
manager = PostInstallationManager()

# Run post-installation configuration
result = manager.run_post_installation(gui_config)

if result.success:
    print("Post-installation completed successfully!")
else:
    print(f"Failed tasks: {result.failed_tasks}")
    print(f"Errors: {result.error_messages}")
```

### Custom Paths

```python
# For testing or custom installation paths
manager = PostInstallationManager(
    target_root="/custom/target",  # Where new system is mounted
    iso_root="/custom/iso"         # ISO environment root
)
```

### Integration with Main Installer

```python
def complete_installation(gui_config: GUIConfig):
    # 1. Generate archinstall config
    generator = ConfigGenerator()
    archinstall_config = generator.generate_archinstall_config(gui_config)
    
    # 2. Run archinstall (base system installation)
    install_result = run_archinstall(archinstall_config)
    
    if install_result.success:
        # 3. Run post-installation configuration
        post_install_manager = PostInstallationManager()
        post_result = post_install_manager.run_post_installation(gui_config)
        
        return post_result.success
    
    return False
```

## Configuration Sources

The manager expects the following configuration sources on the ISO:

### Hyprland Configuration
- **Source**: `/etc/skel/.config/hypr/`
- **Target**: `~/.config/hypr/`
- **Contains**: `hyprland.conf` and related Hyprland configuration files

### End_4 Dotfiles
- **Source**: `/etc/skel/.config/`
- **Target**: `~/.config/`
- **Contains**: 
  - `waybar/` - Status bar configuration
  - `kitty/` - Terminal emulator configuration  
  - `wofi/` - Application launcher configuration
  - `mako/` - Notification daemon configuration
  - Other application configurations

### Wallpapers
- **Source**: `/usr/share/backgrounds/end4/`
- **Target**: `~/Pictures/Wallpapers/`
- **Contains**: End_4 wallpaper collection

## Fallback Behavior

If ISO configurations are missing, the manager creates minimal fallback configurations:

### Basic Hyprland Config
- Creates a functional `hyprland.conf` with essential keybindings
- Includes basic window management and workspace configuration
- Sets up autostart for waybar and mako

### Minimal Dotfiles
- Creates basic waybar configuration with system information
- Sets up minimal kitty terminal configuration
- Provides fallback styling and themes

## Error Handling

The manager provides comprehensive error handling:

### Recoverable Errors
- Missing ISO configuration files → Creates fallback configurations
- Mount failures → Logs warnings but continues
- Individual task failures → Continues with remaining tasks

### Critical Errors
- Chroot environment setup failure → Stops execution
- Permission setting failures → Logs errors but continues
- Exception during execution → Returns detailed error information

### Error Reporting

```python
result = manager.run_post_installation(config)

print(f"Success: {result.success}")
print(f"Completed: {result.completed_tasks}")
print(f"Failed: {result.failed_tasks}")
print(f"Errors: {result.error_messages}")
```

## Dependencies Installation

The manager automatically installs required packages for end_4 rice:

### Core Desktop Components
- `waybar` - Status bar
- `wofi` - Application launcher
- `kitty` - Terminal emulator
- `mako` - Notification daemon

### System Integration
- `sddm` - Display manager
- `network-manager-applet` - Network management GUI
- `blueman` - Bluetooth management
- `pavucontrol` - Audio control

### Utilities
- `grim` + `slurp` - Screenshot tools
- `wl-clipboard` - Wayland clipboard
- `brightnessctl` - Brightness control
- `playerctl` - Media control

### Fonts
- `ttf-font-awesome` - Icon fonts
- `ttf-jetbrains-mono` - Monospace font
- `noto-fonts` + `noto-fonts-emoji` - System fonts

## File Permissions

The manager ensures proper file ownership and permissions:

- **User home directory**: Owned by user:user with 755 permissions
- **Configuration files**: Owned by user:user with 644 permissions
- **Executable scripts**: Set with 755 permissions where needed
- **Directory permissions**: Set to 755 for proper access

## Testing

### Unit Tests
```bash
cd arch-gui-installer/src
python -m unittest config.test_post_install -v
```

### Integration Tests
```bash
python -m unittest config.test_post_install_integration -v
```

### Example Usage
```bash
python config/post_install_example.py
```

## Logging

The manager provides detailed logging:

- **INFO**: Major operation status
- **DEBUG**: Detailed file operations
- **WARNING**: Non-critical issues
- **ERROR**: Critical failures

Logs are written to both console and `/tmp/post_install.log` during execution.

## Requirements Mapping

This implementation satisfies the following requirements from the specification:

- **3.2**: Chroot-based configuration copying system
- **3.3**: Hyprland configuration transfer from ISO to installed system  
- **3.4**: End_4 dotfiles copying functionality with proper permissions
- **4.1**: Grub and display manager setup automation
- **4.2**: System boot into fully configured Hyprland desktop

## Architecture Integration

The PostInstallationManager integrates with the overall installer architecture:

1. **GUI Installer** → Collects user preferences
2. **ConfigGenerator** → Creates archinstall configuration
3. **Archinstall** → Installs base system
4. **PostInstallationManager** → Configures desktop environment ← **This component**
5. **System Reboot** → User boots into configured desktop

This ensures a seamless transition from installation to a fully configured desktop environment.