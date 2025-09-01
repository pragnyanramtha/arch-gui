# Arch GUI Installer - Troubleshooting Guide

## Quick Diagnostic Commands

Before diving into specific issues, run these commands to gather system information:

```bash
# System information
uname -a
lscpu
free -h
lsblk
lsusb
lspci

# Network status
ip addr show
nmcli general status
ping -c 3 8.8.8.8

# Installer logs
tail -50 /tmp/arch-gui-installer.log
journalctl -b | tail -50

# Hardware detection
dmesg | grep -i error
dmesg | grep -i fail
```

## Boot and Hardware Issues

### Issue: ISO Won't Boot

**Symptoms:**
- Black screen after selecting boot option
- System hangs during boot
- "No bootable device" error

**Diagnostic Steps:**
```bash
# Check USB drive integrity
sudo fdisk -l /dev/sdX  # Replace X with your USB drive
sudo file -s /dev/sdX1

# Verify ISO checksum (if available)
sha256sum arch-gui-installer-*.iso
```

**Solutions:**

1. **USB Creation Issues:**
   ```bash
   # Re-create USB with different method
   # Method 1: dd (Linux/macOS)
   sudo dd if=arch-gui-installer.iso of=/dev/sdX bs=4M status=progress oflag=sync
   
   # Method 2: Use Ventoy (recommended)
   # Download Ventoy, install to USB, copy ISO to USB
   ```

2. **BIOS/UEFI Settings:**
   - Disable Secure Boot temporarily
   - Enable Legacy/CSM mode if UEFI fails
   - Set USB as first boot priority
   - Disable Fast Boot in Windows

3. **Hardware Compatibility:**
   ```bash
   # Try different USB port (USB 2.0 if 3.0 fails)
   # Use different USB drive
   # Test on different computer to isolate issue
   ```

### Issue: Hardware Detection Failures

**Symptoms:**
- "Hardware detection failed" message
- Incorrect USB speed detection
- Missing network interfaces

**Diagnostic Steps:**
```bash
# Check hardware detection logs
grep -i "hardware" /tmp/arch-gui-installer.log
grep -i "usb" /tmp/arch-gui-installer.log

# Manual hardware check
lsusb -t
lsblk -f
ip link show
```

**Solutions:**

1. **USB Speed Detection:**
   ```bash
   # Manual USB speed check
   lsusb -v | grep -E "bcdUSB|MaxPower"
   
   # Check USB controller
   lspci | grep -i usb
   ```

2. **Network Hardware:**
   ```bash
   # Check network interfaces
   ip link show
   lspci | grep -i network
   lsusb | grep -i wireless
   
   # Load network drivers manually
   modprobe iwlwifi  # For Intel WiFi
   modprobe ath9k    # For Atheros WiFi
   ```

3. **Storage Detection:**
   ```bash
   # Check storage devices
   lsblk -S
   fdisk -l
   
   # Check for errors
   dmesg | grep -i "sd\|nvme\|mmc"
   ```

## Network Configuration Issues

### Issue: WiFi Network Not Found

**Symptoms:**
- Network list is empty
- Specific network not visible
- "No networks found" message

**Diagnostic Steps:**
```bash
# Check WiFi interface
ip link show
iwconfig

# Scan for networks manually
iwlist scan | grep ESSID

# Check NetworkManager status
systemctl status NetworkManager
nmcli device status
```

**Solutions:**

1. **Interface Issues:**
   ```bash
   # Bring interface up
   ip link set wlan0 up
   
   # Restart NetworkManager
   systemctl restart NetworkManager
   
   # Manual scan
   nmcli device wifi rescan
   nmcli device wifi list
   ```

2. **Driver Issues:**
   ```bash
   # Check loaded modules
   lsmod | grep -E "iwl|ath|rtl|mt"
   
   # Load specific drivers
   modprobe iwlwifi
   modprobe ath9k
   modprobe rtl8192cu
   
   # Check for firmware
   dmesg | grep -i firmware
   ```

3. **Hidden Networks:**
   ```bash
   # Connect to hidden network
   nmcli device wifi connect "HIDDEN_SSID" password "PASSWORD" hidden yes
   ```

### Issue: Cannot Connect to WiFi

**Symptoms:**
- Authentication failures
- Connection timeout
- "Failed to connect" errors

**Diagnostic Steps:**
```bash
# Check connection attempts
journalctl -u NetworkManager | tail -20

# Test with manual connection
wpa_passphrase "SSID" "password" > /tmp/wpa.conf
wpa_supplicant -B -i wlan0 -c /tmp/wpa.conf
dhcpcd wlan0
```

**Solutions:**

1. **Authentication Issues:**
   ```bash
   # Verify password and security type
   nmcli device wifi list
   
   # Try different security protocols
   nmcli device wifi connect "SSID" password "PASSWORD"
   
   # Manual WPA configuration
   wpa_passphrase "SSID" "password" >> /etc/wpa_supplicant/wpa_supplicant.conf
   ```

2. **DHCP Issues:**
   ```bash
   # Manual IP configuration
   ip addr add 192.168.1.100/24 dev wlan0
   ip route add default via 192.168.1.1
   echo "nameserver 8.8.8.8" > /etc/resolv.conf
   ```

## Installation Process Issues

### Issue: Installation Fails or Stops

**Symptoms:**
- Installation progress stops
- Error messages during installation
- System becomes unresponsive

**Diagnostic Steps:**
```bash
# Check installation logs
tail -f /tmp/arch-gui-installer.log

# Check system resources
free -h
df -h
iostat 1 5

# Check for errors
dmesg | grep -i error
journalctl -b | grep -i error
```

**Solutions:**

1. **Disk Space Issues:**
   ```bash
   # Check available space
   df -h /
   df -h /tmp
   
   # Clean temporary files
   rm -rf /tmp/*
   
   # Check target disk space
   lsblk
   fdisk -l /dev/sdX
   ```

2. **Memory Issues:**
   ```bash
   # Check memory usage
   free -h
   ps aux --sort=-%mem | head -10
   
   # Create swap if needed
   fallocate -l 1G /swapfile
   chmod 600 /swapfile
   mkswap /swapfile
   swapon /swapfile
   ```

3. **Disk Errors:**
   ```bash
   # Check disk health
   smartctl -a /dev/sdX
   
   # Check filesystem
   fsck /dev/sdX1
   
   # Test disk write
   dd if=/dev/zero of=/dev/sdX bs=1M count=100 oflag=direct
   ```

### Issue: Partitioning Failures

**Symptoms:**
- "Failed to create partitions" error
- Disk not recognized
- Partition table errors

**Diagnostic Steps:**
```bash
# Check disk status
lsblk -f
fdisk -l /dev/sdX
parted /dev/sdX print

# Check for existing partitions
wipefs -a /dev/sdX  # WARNING: This erases all data
```

**Solutions:**

1. **Disk Preparation:**
   ```bash
   # Clear partition table (WARNING: Data loss)
   sgdisk --zap-all /dev/sdX
   
   # Create new partition table
   parted /dev/sdX mklabel gpt  # For UEFI
   parted /dev/sdX mklabel msdos  # For BIOS
   ```

2. **Manual Partitioning:**
   ```bash
   # UEFI system example
   parted /dev/sdX mkpart ESP fat32 1MiB 513MiB
   parted /dev/sdX set 1 esp on
   parted /dev/sdX mkpart primary ext4 513MiB 100%
   
   # Format partitions
   mkfs.fat -F32 /dev/sdX1
   mkfs.ext4 /dev/sdX2
   ```

### Issue: Bootloader Installation Fails

**Symptoms:**
- "GRUB installation failed" error
- System won't boot after installation
- Missing bootloader

**Diagnostic Steps:**
```bash
# Check EFI variables (UEFI systems)
efibootmgr -v

# Check boot partition
lsblk -f
mount | grep boot

# Check GRUB installation
grub-install --version
```

**Solutions:**

1. **UEFI Systems:**
   ```bash
   # Mount EFI partition
   mkdir -p /mnt/boot/efi
   mount /dev/sdX1 /mnt/boot/efi
   
   # Install GRUB
   grub-install --target=x86_64-efi --efi-directory=/mnt/boot/efi --bootloader-id=GRUB
   
   # Generate config
   grub-mkconfig -o /mnt/boot/grub/grub.cfg
   ```

2. **BIOS Systems:**
   ```bash
   # Install GRUB to MBR
   grub-install --target=i386-pc /dev/sdX
   
   # Generate config
   grub-mkconfig -o /mnt/boot/grub/grub.cfg
   ```

## GUI and Display Issues

### Issue: GUI Won't Start

**Symptoms:**
- Black screen after boot
- GUI crashes immediately
- "Display server failed" error

**Diagnostic Steps:**
```bash
# Check display environment
echo $DISPLAY
echo $WAYLAND_DISPLAY

# Check graphics drivers
lspci | grep -i vga
lsmod | grep -E "i915|amdgpu|nouveau|nvidia"

# Check Sway status
systemctl --user status sway
journalctl --user -u sway
```

**Solutions:**

1. **Graphics Driver Issues:**
   ```bash
   # Load graphics drivers
   modprobe i915      # Intel
   modprobe amdgpu    # AMD
   modprobe nouveau   # NVIDIA (open source)
   
   # Check driver loading
   dmesg | grep -i "drm\|gpu"
   ```

2. **Wayland/Sway Issues:**
   ```bash
   # Start Sway manually
   sway
   
   # Check Sway configuration
   sway --validate
   
   # Use different compositor
   wayfire
   ```

3. **Fallback to Console:**
   ```bash
   # Switch to text mode
   systemctl set-default multi-user.target
   
   # Start GUI manually when needed
   startx
   ```

### Issue: Display Resolution Problems

**Symptoms:**
- Wrong resolution
- Display not detected
- Multiple monitor issues

**Diagnostic Steps:**
```bash
# Check connected displays
swaymsg -t get_outputs

# Check available modes
xrandr  # If X11 is available
wlr-randr  # For Wayland
```

**Solutions:**

1. **Resolution Configuration:**
   ```bash
   # Set resolution in Sway
   swaymsg output HDMI-A-1 mode 1920x1080@60Hz
   
   # Add to Sway config
   echo "output HDMI-A-1 mode 1920x1080@60Hz" >> ~/.config/sway/config
   ```

2. **Multiple Monitors:**
   ```bash
   # Configure multiple displays
   swaymsg output DP-1 pos 0 0
   swaymsg output HDMI-A-1 pos 1920 0
   ```

## Performance Issues

### Issue: Slow Performance

**Symptoms:**
- GUI is sluggish
- High CPU usage
- Long response times

**Diagnostic Steps:**
```bash
# Check system load
uptime
top
htop

# Check I/O usage
iotop
iostat 1 5

# Check memory usage
free -h
cat /proc/meminfo
```

**Solutions:**

1. **CPU Optimization:**
   ```bash
   # Check CPU governor
   cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
   
   # Set performance governor
   echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor
   ```

2. **Memory Optimization:**
   ```bash
   # Clear caches
   sync
   echo 3 > /proc/sys/vm/drop_caches
   
   # Adjust swappiness
   echo 10 > /proc/sys/vm/swappiness
   ```

3. **I/O Optimization:**
   ```bash
   # Check disk scheduler
   cat /sys/block/sda/queue/scheduler
   
   # Set appropriate scheduler
   echo mq-deadline > /sys/block/sda/queue/scheduler  # For SSDs
   echo bfq > /sys/block/sda/queue/scheduler  # For HDDs
   ```

## Recovery Procedures

### Emergency Shell Access

If the GUI fails completely:

```bash
# Switch to TTY
Ctrl+Alt+F2

# Login as root or user
# Check system status
systemctl status
journalctl -b

# Restart display manager
systemctl restart sway
```

### System Recovery

If the system won't boot:

1. **Boot from USB again**
2. **Mount the installed system:**
   ```bash
   mount /dev/sdX2 /mnt
   mount /dev/sdX1 /mnt/boot  # If separate boot partition
   arch-chroot /mnt
   ```

3. **Fix bootloader:**
   ```bash
   grub-install /dev/sdX
   grub-mkconfig -o /boot/grub/grub.cfg
   ```

4. **Fix network:**
   ```bash
   systemctl enable NetworkManager
   ```

### Data Recovery

If installation corrupted data:

```bash
# Mount disk in read-only mode
mount -o ro /dev/sdX2 /mnt

# Copy important files
cp -r /mnt/home/user/Documents /backup/

# Check filesystem
fsck -f /dev/sdX2
```

## Advanced Diagnostics

### System Validation

Run comprehensive system check:

```bash
# Run built-in validator
python3 /usr/local/share/arch-gui-installer/validation/final_validator.py

# Check hardware compatibility
lshw -html > hardware-report.html

# Generate system report
inxi -Fxz > system-report.txt
```

### Performance Profiling

```bash
# CPU profiling
perf top

# Memory profiling
valgrind --tool=massif program

# I/O profiling
iotop -a
```

### Network Diagnostics

```bash
# Comprehensive network test
ping -c 10 8.8.8.8
traceroute google.com
nslookup google.com
speedtest-cli

# WiFi signal strength
iwconfig wlan0
watch -n 1 cat /proc/net/wireless
```

## Getting Help

### Log Collection

Before seeking help, collect these logs:

```bash
# Create diagnostic bundle
mkdir -p /tmp/arch-gui-installer-logs
cp /tmp/arch-gui-installer.log /tmp/arch-gui-installer-logs/
journalctl -b > /tmp/arch-gui-installer-logs/journal.log
dmesg > /tmp/arch-gui-installer-logs/dmesg.log
lshw > /tmp/arch-gui-installer-logs/hardware.log
tar -czf arch-gui-installer-diagnostics.tar.gz -C /tmp arch-gui-installer-logs/
```

### Community Resources

- **Arch Linux Wiki**: Most comprehensive resource
- **Arch Linux Forums**: Community support
- **IRC**: #archlinux on Libera.Chat
- **Reddit**: r/archlinux
- **Stack Overflow**: Technical questions

### Reporting Issues

When reporting issues, include:

1. **System Information**: Hardware specs, BIOS/UEFI version
2. **Installation Media**: How USB was created, which tool used
3. **Error Messages**: Exact error text and when it occurs
4. **Logs**: Relevant log files and diagnostic output
5. **Steps to Reproduce**: What you were doing when error occurred

---

*This troubleshooting guide covers the most common issues. For complex problems, consult the Arch Linux documentation and community resources.*