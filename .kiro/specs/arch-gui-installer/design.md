# Design Document

## Overview

The Arch GUI Installer is a custom Arch Linux ISO built with archiso that provides a simplified graphical installation experience. The system focuses on minimal user input and maximum automation:

1. **Live ISO Environment**: Automatic USB speed detection with appropriate display manager (sway fullscreen for USB 2.0 and below)
2. **Simplified Configuration**: Minimal options to reduce user confusion, automatic config.json generation for archinstall
3. **Automated Installation**: archinstall handles all installation logic, followed by chroot-based configuration copying

The design prioritizes error-proof operation and user satisfaction through automation and sensible defaults.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    A[Custom Arch ISO Boot] --> B[Hardware Detection]
    B --> C{USB Speed Check}
    C -->|Fast Storage| D[Hyprland GUI]
    C -->|Slow Storage| E[Lightweight GUI]
    D --> F[GUI Installer App]
    E --> F
    F --> G[Config Generation]
    G --> H[Archinstall Execution]
    H --> I[Chroot Environment]
    I --> J[Dotfiles Installation]
    J --> K[Dependency Installation]
    K --> L[System Configuration]
    L --> M[Reboot to Configured System]
```

### Component Architecture

```mermaid
graph LR
    subgraph "Live ISO"
        A[Boot Manager] --> B[Hardware Detector]
        B --> C[Display Manager Selector]
        C --> D[GUI Installer]
        D --> E[Config Generator]
    end
    
    subgraph "Installation Engine"
        F[Archinstall Wrapper] --> G[Partition Manager]
        G --> H[Base System Install]
        H --> I[Chroot Manager]
    end
    
    subgraph "Post-Install"
        J[Dotfiles Manager] --> K[Dependency Installer]
        K --> L[Configuration Applier]
        L --> M[Service Manager]
    end
    
    E --> F
    I --> J
```

## archiso Integration

This project leverages the official Arch Linux `archiso` tool for ISO creation, ensuring compatibility and maintainability:

**archiso Configuration**:
- Custom `packages.x86_64` with Hyprland, sway, GTK4, python-gobject, NetworkManager, and all GUI dependencies
- Pre-configured `airootfs` overlay with end_4 dotfiles and GUI installer application
- Custom `profiledef.sh` for automated startup with NetworkManager enabled
- All GUI components bundled in ISO (no runtime downloads)
- NetworkManager pre-configured for easy GUI integration

**Build Process**:
1. Configure archiso profile with custom packages
2. Add GUI installer to airootfs overlay
3. Include pre-configured Hyprland and end_4 dotfiles
4. Build ISO using standard archiso workflow
5. Test ISO boot and functionality

## Components and Interfaces

### 1. ISO Build System (archiso-based)

**Purpose**: Creates custom Arch ISO using official archiso tools

**Key Components**:
- Standard archiso configuration with custom packages
- Pre-installed Hyprland and end_4 dotfiles on ISO
- Embedded simplified GUI installer
- Sway compositor for ISO environment
- Grub and display manager packages pre-installed

**Interface**:
```bash
# Using archiso build system
./build-custom-arch.sh  # Uses archiso internally
```

### 2. Hardware Detection Service

**Purpose**: Automatically detects USB speed and selects appropriate display manager

**Key Components**:
- USB speed detection via `/sys/block` and `lsusb`
- Automatic display manager selection (sway fullscreen for USB 2.0 and below)
- No user intervention required

**Interface**:
```python
class HardwareDetector:
    def detect_usb_speed(self) -> USBSpeed
    def auto_select_display_manager(self) -> DisplayManager  # sway for USB 2.0-
    def is_error_proof_mode(self) -> bool  # Always True
```

### 3. Display Manager Selector

**Purpose**: Automatically selects display manager with no user input

**Logic**:
- **USB 2.0 and below**: Sway in fullscreen mode (automatic)
- **USB 3.0+**: Sway in fullscreen mode (consistent experience)
- **No user choice**: Eliminates confusion and errors

**Interface**:
```python
class DisplayManagerSelector:
    def auto_select_sway_fullscreen(self, usb_speed: USBSpeed) -> None
    def start_sway_fullscreen(self) -> bool
    def no_user_options(self) -> None  # Simplified approach
```

### 4. GUI Installer Application

**Purpose**: Provides minimal, error-proof interface for essential configuration only

**Technology Stack**:
- **Framework**: GTK4 with Python (pre-installed in ISO, no runtime downloads)
- **Mode**: Fullscreen application in sway
- **Philosophy**: Minimal options, maximum automation, offline-capable

**Simplified Screens**:
1. Network configuration (first priority - using NetworkManager/nmcli)
2. Welcome screen (auto-detects hardware after network is ready)
3. Disk selection (auto-partitioning with sensible defaults)
4. User account setup (username/password only)
5. Installation confirmation
6. Progress monitoring

**Interface**:
```python
class SimplifiedInstallerGUI:
    def configure_network_first(self) -> NetworkConfig  # First screen
    def show_welcome_screen(self) -> None
    def select_disk_auto_partition(self) -> DiskConfig
    def create_user_account(self) -> UserConfig
    def confirm_installation(self) -> bool
    def generate_archinstall_json(self) -> str
```

### 5. Configuration Generator

**Purpose**: Converts GUI selections to archinstall-compatible config.json

**Key Features**:
- Validates user inputs
- Generates archinstall configuration
- Includes post-installation hooks
- Handles edge cases and defaults

**Interface**:
```python
class ConfigGenerator:
    def validate_config(self, gui_config: GUIConfig) -> ValidationResult
    def generate_archinstall_config(self, gui_config: GUIConfig) -> dict
    def add_post_install_hooks(self, config: dict) -> dict
```

### 6. Installation Engine

**Purpose**: Delegates installation to archinstall, handles post-installation configuration

**Components**:
- Direct archinstall execution with generated config.json
- Chroot-based configuration copying (no re-installation of WM)
- Automatic grub and greeter setup
- Progress monitoring only

**Interface**:
```python
class InstallationEngine:
    def execute_archinstall(self, config_json_path: str) -> InstallResult
    def chroot_copy_configs(self, target_root: str) -> bool
    def setup_grub_and_greeter(self, target_root: str) -> bool
    def monitor_archinstall_progress(self) -> Iterator[ProgressUpdate]
```

### 7. Configuration Manager

**Purpose**: Copies pre-configured files from ISO to installed system via chroot

**Key Features**:
- Copies Hyprland configuration from ISO (already present)
- Copies end_4 dotfiles from ISO to user home directory
- Sets up grub configuration automatically
- Configures display manager/greeter automatically

**Interface**:
```python
class ConfigurationManager:
    def copy_hyprland_from_iso(self, target_root: str) -> bool
    def copy_end4_dotfiles_from_iso(self, user: str, target_root: str) -> bool
    def setup_grub_config(self, target_root: str) -> bool
    def setup_display_greeter(self, target_root: str) -> bool
```

### 8. Network Configuration Manager

**Purpose**: Handles network setup as first priority using NetworkManager

**Key Features**:
- GUI interface for WiFi/Ethernet configuration using nmcli backend
- Automatic network detection and connection
- Connection validation before proceeding
- Support for WPA/WPA2 networks with password input

**Interface**:
```python
class NetworkManager:
    def scan_available_networks(self) -> List[Network]
    def connect_to_wifi(self, ssid: str, password: str) -> ConnectionResult
    def connect_to_ethernet(self) -> ConnectionResult
    def validate_internet_connection(self) -> bool
    def get_connection_status(self) -> NetworkStatus
```

**Why NetworkManager over iwctl**:
- Better GUI integration with Python/GTK
- More familiar to users
- Easier programmatic control via nmcli
- Better error handling and status reporting

## Data Models

### Configuration Models

```python
@dataclass
class GUIConfig:
    partitions: PartitionConfig
    users: List[UserConfig]
    network: NetworkConfig
    desktop: DesktopConfig
    hardware: HardwareInfo

@dataclass
class PartitionConfig:
    disk: str
    partition_scheme: str  # "auto", "manual"
    filesystem: str  # "ext4", "btrfs"
    encryption: bool
    swap_size: Optional[int]

@dataclass
class UserConfig:
    username: str
    password_hash: str
    is_admin: bool
    shell: str

@dataclass
class DesktopConfig:
    enable_end4_rice: bool = True
    additional_packages: List[str]
    custom_configs: Dict[str, str]
```

### Hardware Models

```python
@dataclass
class HardwareInfo:
    storage_speed: StorageSpeed
    memory_gb: int
    cpu_cores: int
    graphics: GraphicsInfo
    recommended_display_manager: DisplayManager

@dataclass
class StorageSpeed:
    interface: str  # "USB2", "USB3", "NVMe"
    read_speed_mbps: int
    write_speed_mbps: int
```

## Error Handling

### Error Categories

1. **Hardware Detection Errors**
   - Fallback to conservative defaults
   - Log detailed hardware information
   - Provide manual override options

2. **GUI Startup Errors**
   - Automatic fallback to text installer
   - Clear error messaging
   - Hardware compatibility warnings

3. **Installation Errors**
   - Retry mechanisms for network issues
   - Rollback capabilities for failed installations
   - Detailed error logging with user-friendly messages

4. **Dotfiles Installation Errors**
   - Continue installation with basic configuration
   - Log missing dependencies
   - Provide post-installation recovery scripts

### Error Recovery Strategy

```python
class ErrorHandler:
    def handle_gui_startup_error(self, error: GUIError) -> RecoveryAction
    def handle_installation_error(self, error: InstallError) -> RecoveryAction
    def handle_dotfiles_error(self, error: DotfilesError) -> RecoveryAction
    def create_recovery_script(self, errors: List[Error]) -> str
```

## Testing Strategy

### Unit Testing
- Hardware detection logic
- Configuration generation and validation
- Dotfiles installation procedures
- Error handling mechanisms

### Integration Testing
- GUI installer workflow end-to-end
- Archinstall integration with custom configs
- Dotfiles installation in chroot environment
- Display manager selection and startup

### System Testing
- Full ISO build and boot testing
- Installation on various hardware configurations
- Performance testing on different USB speeds
- End-to-end installation verification

### Test Environments
- Virtual machines with different configurations
- Physical hardware with various USB drive speeds
- Different graphics configurations (Intel, AMD, NVIDIA)
- UEFI and BIOS boot modes

### Automated Testing Pipeline

```mermaid
graph LR
    A[Code Commit] --> B[Unit Tests]
    B --> C[Build ISO]
    C --> D[VM Testing]
    D --> E[Hardware Testing]
    E --> F[Release]
    
    D --> G[Performance Tests]
    D --> H[Compatibility Tests]
    G --> E
    H --> E
```

## Performance Considerations

### USB Drive Optimization
- Minimize disk I/O during GUI operation
- Cache frequently accessed files in RAM
- Use compression for ISO components
- Implement lazy loading for GUI components

### Memory Management
- Target minimum 2GB RAM requirement
- Efficient memory usage in GUI application
- Proper cleanup of temporary files
- Swap file creation during installation

### Display Manager Performance
- Benchmark different compositors on slow storage
- Implement performance monitoring
- Automatic degradation to lighter options
- User override capabilities

## Security Considerations

### ISO Security
- Verify package signatures during build
- Secure boot compatibility
- Minimal attack surface in live environment
- No persistent storage of sensitive data

### Installation Security
- Secure password handling
- Encrypted storage options
- Proper file permissions for dotfiles
- Service hardening in final system

### Network Security
- HTTPS for all downloads
- Package signature verification
- Secure mirror selection
- Optional offline installation mode