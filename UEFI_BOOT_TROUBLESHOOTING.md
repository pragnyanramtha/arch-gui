# UEFI Boot Troubleshooting Guide

## Current Status
- ✅ Boot screen appears (microcode issue fixed)
- ❌ Cannot boot in UEFI mode

## Troubleshooting Steps

### 1. Try Different Boot Entries
When you see the boot menu, try these options:
- **Arch Linux GUI Installer (x86_64, UEFI)** - Standard boot
- **Arch Linux GUI Installer - Debug Mode** - Shows detailed boot messages
- **Arch Linux GUI Installer with speakup screen reader** - Alternative boot path

### 2. Manual Boot Parameters
If the automatic boot fails, try pressing 'e' to edit boot parameters and add:
- `nomodeset` - Disable graphics drivers
- `acpi=off` - Disable ACPI
- `noapic` - Disable APIC
- `copytoram=y` - Copy entire ISO to RAM

Example: `archisobasedir=arch archisolabel=ARCH_GUI_202501 nomodeset copytoram=y`

### 3. UEFI Firmware Settings
Check your UEFI settings:
- Disable Secure Boot (if enabled)
- Enable Legacy/CSM mode as fallback
- Check boot order priority
- Try different USB ports (USB 2.0 vs 3.0)

### 4. ISO Writing Method
If still having issues, try different methods to write the ISO:
- Use `dd` command: `sudo dd if=arch-gui-installer.iso of=/dev/sdX bs=4M status=progress`
- Use Ventoy (creates multiboot USB)
- Use Rufus with DD mode (Windows)
- Use Etcher (cross-platform)

### 5. Hardware Compatibility
Some systems have specific requirements:
- Try different USB ports
- Use USB 2.0 port instead of 3.0
- Check if system supports UEFI boot from USB
- Some older UEFI implementations have quirks

## Debug Information
If boot fails, note:
- Exact error message
- Where in the boot process it stops
- Hardware specifications (CPU, motherboard)
- UEFI firmware version

## Quick Fixes to Try
1. **Use Debug Mode**: Select the debug boot entry to see detailed messages
2. **Add nomodeset**: Edit boot entry and add `nomodeset` parameter
3. **Try copytoram**: Add `copytoram=y` to load everything into RAM
4. **Disable Secure Boot**: In UEFI settings, disable Secure Boot
5. **Use different USB port**: Try USB 2.0 port instead of 3.0