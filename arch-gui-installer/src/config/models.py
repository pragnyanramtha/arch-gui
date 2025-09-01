"""
Data models for configuration generation.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class StorageSpeed(Enum):
    """Storage interface speed categories"""
    USB2 = "USB2"
    USB3 = "USB3"
    NVME = "NVMe"
    SATA = "SATA"


class GraphicsType(Enum):
    """Graphics card types"""
    INTEL = "intel"
    AMD = "amd"
    NVIDIA = "nvidia"
    UNKNOWN = "unknown"


@dataclass
class GraphicsInfo:
    """Graphics hardware information"""
    type: GraphicsType
    driver: str
    vendor: str
    model: str


@dataclass
class HardwareInfo:
    """Hardware detection information"""
    storage_speed: StorageSpeed
    memory_gb: int
    cpu_cores: int
    graphics: GraphicsInfo
    boot_mode: str  # "uefi" or "bios"


@dataclass
class NetworkConfig:
    """Network configuration from GUI"""
    connection_type: str  # "wifi" or "ethernet"
    ssid: Optional[str] = None
    device: Optional[str] = None
    connection_name: Optional[str] = None
    is_connected: bool = False


@dataclass
class PartitionConfig:
    """Disk partitioning configuration"""
    selected_disk: str
    partition_scheme: str  # "auto" or "manual"
    filesystem: str  # "ext4" or "btrfs"
    enable_encryption: bool = False
    swap_size: Optional[int] = None  # In MB, None for auto


@dataclass
class UserConfig:
    """User account configuration"""
    username: str
    password_hash: str
    is_admin: bool
    shell: str = "/bin/bash"


@dataclass
class DesktopConfig:
    """Desktop environment configuration"""
    enable_end4_rice: bool = True
    display_manager: str = "sddm"
    additional_packages: List[str] = field(default_factory=list)
    custom_configs: Dict[str, str] = field(default_factory=dict)


@dataclass
class GUIConfig:
    """Complete GUI configuration data"""
    hardware: HardwareInfo
    network: NetworkConfig
    partitions: PartitionConfig
    user: UserConfig
    desktop: DesktopConfig
    
    # Additional metadata
    installation_mode: str = "gui"
    locale: str = "en_US.UTF-8"
    timezone: str = "UTC"
    keyboard_layout: str = "us"
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'GUIConfig':
        """Create GUIConfig from dictionary data"""
        # Extract hardware info
        hardware_data = data.get('hardware_info', {})
        graphics_data = hardware_data.get('graphics', {})
        
        graphics = GraphicsInfo(
            type=GraphicsType(graphics_data.get('type', 'unknown')),
            driver=graphics_data.get('driver', ''),
            vendor=graphics_data.get('vendor', ''),
            model=graphics_data.get('model', '')
        )
        
        hardware = HardwareInfo(
            storage_speed=StorageSpeed(hardware_data.get('storage_speed', 'USB2')),
            memory_gb=hardware_data.get('memory_gb', 4),
            cpu_cores=hardware_data.get('cpu_cores', 2),
            graphics=graphics,
            boot_mode=hardware_data.get('boot_mode', 'uefi')
        )
        
        # Extract network config
        network_data = data.get('network_config', {})
        network = NetworkConfig(
            connection_type=network_data.get('connection_type', 'ethernet'),
            ssid=network_data.get('ssid'),
            device=network_data.get('device'),
            connection_name=network_data.get('connection_name'),
            is_connected=network_data.get('is_connected', False)
        )
        
        # Extract partition config
        partition_data = data.get('disk_config', {})
        partitions = PartitionConfig(
            selected_disk=partition_data.get('selected_disk', 'sda'),
            partition_scheme=partition_data.get('partition_scheme', 'auto'),
            filesystem=partition_data.get('filesystem', 'ext4'),
            enable_encryption=partition_data.get('enable_encryption', False),
            swap_size=partition_data.get('swap_size')
        )
        
        # Extract user config
        user_data = data.get('user_config', {})
        user = UserConfig(
            username=user_data.get('username', 'user'),
            password_hash=user_data.get('password_hash', ''),
            is_admin=user_data.get('is_admin', True),
            shell=user_data.get('shell', '/bin/bash')
        )
        
        # Extract desktop config
        desktop_data = data.get('desktop_config', {})
        desktop = DesktopConfig(
            enable_end4_rice=desktop_data.get('enable_end4_rice', True),
            display_manager=desktop_data.get('display_manager', 'sddm'),
            additional_packages=desktop_data.get('additional_packages', []),
            custom_configs=desktop_data.get('custom_configs', {})
        )
        
        return cls(
            hardware=hardware,
            network=network,
            partitions=partitions,
            user=user,
            desktop=desktop,
            installation_mode=data.get('installation_mode', 'gui'),
            locale=data.get('locale', 'en_US.UTF-8'),
            timezone=data.get('timezone', 'UTC'),
            keyboard_layout=data.get('keyboard_layout', 'us')
        )