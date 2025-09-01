# Arch GUI Installer

Custom Arch Linux ISO with graphical installer and end_4 dotfiles configuration.

## Development Environment Setup

This project uses archiso to create a custom Arch Linux ISO with:
- Graphical installer interface
- Automatic hardware detection
- Pre-configured end_4 dotfiles
- Hyprland desktop environment

## Build Requirements

- Arch Linux system
- archiso package installed
- sudo privileges for ISO building

## Directory Structure

- `archiso/` - archiso profile configuration
- `src/` - GUI installer source code
- `dotfiles/` - end_4 dotfiles configuration
- `scripts/` - Build and utility scripts

## Building the ISO

```bash
sudo ./scripts/build-iso.sh
```

The resulting ISO will be created in the `out/` directory.