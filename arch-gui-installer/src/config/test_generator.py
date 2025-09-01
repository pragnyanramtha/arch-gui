"""
Unit tests for the archinstall configuration generator.
"""

import unittest
import json
import tempfile
import os
from unittest.mock import patch, MagicMock

from .generator import ConfigGenerator, ValidationError
from .models import (
    GUIConfig, PartitionConfig, UserConfig, NetworkConfig, 
    DesktopConfig, HardwareInfo, StorageSpeed, GraphicsInfo, GraphicsType
)


class TestConfigGenerator(unittest.TestCase):
    """Test cases for ConfigGenerator class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.generator = ConfigGenerator()
        self.sample_gui_config = self._create_sample_gui_config()
    
    def _create_sample_gui_config(self) -> GUIConfig:
        """Create a sample GUI configuration for testing"""
        hardware = HardwareInfo(
            storage_speed=StorageSpeed.USB3,
            memory_gb=8,
            cpu_cores=4,
            graphics=GraphicsInfo(
                type=GraphicsType.INTEL,
                driver="i915",
                vendor="Intel",
                model="Intel HD Graphics"
            ),
            boot_mode="uefi"
        )
        
        network = NetworkConfig(
            connection_type="wifi",
            ssid="TestNetwork",
            device="wlan0",
            connection_name="TestNetwork",
            is_connected=True
        )
        
        partitions = PartitionConfig(
            selected_disk="sda",
            partition_scheme="auto",
            filesystem="ext4",
            enable_encryption=False,
            swap_size=None
        )
        
        user = UserConfig(
            username="testuser",
            password_hash="$6$salt$hash",
            is_admin=True,
            shell="/bin/bash"
        )
        
        desktop = DesktopConfig(
            enable_end4_rice=True,
            display_manager="sddm",
            additional_packages=["vim", "htop"],
            custom_configs={}
        )
        
        return GUIConfig(
            hardware=hardware,
            network=network,
            partitions=partitions,
            user=user,
            desktop=desktop,
            installation_mode="gui",
            locale="en_US.UTF-8",
            timezone="UTC",
            keyboard_layout="us"
        )
    
    def test_base_config_template(self):
        """Test that base configuration template is properly structured"""
        template = self.generator._get_base_config_template()
        
        self.assertIn("version", template)
        self.assertIn("config", template)
        self.assertIsInstance(template["config"], dict)
        
        # Check required sections exist
        config = template["config"]
        required_keys = [
            "bootloader", "disk_config", "hostname", "kernels",
            "locale_config", "network_config", "user_config"
        ]
        
        for key in required_keys:
            self.assertIn(key, config)
    
    def test_validate_config_valid(self):
        """Test validation with valid configuration"""
        is_valid, errors = self.generator.validate_config(self.sample_gui_config)
        
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
    
    def test_validate_config_missing_hardware(self):
        """Test validation with missing hardware info"""
        config = self.sample_gui_config
        config.hardware = None
        
        is_valid, errors = self.generator.validate_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Hardware information is missing", errors)
    
    def test_validate_config_insufficient_memory(self):
        """Test validation with insufficient memory"""
        config = self.sample_gui_config
        config.hardware.memory_gb = 0
        
        is_valid, errors = self.generator.validate_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Insufficient memory detected (minimum 1GB required)", errors)
    
    def test_validate_config_no_network(self):
        """Test validation with no network connection"""
        config = self.sample_gui_config
        config.network.is_connected = False
        
        is_valid, errors = self.generator.validate_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Network connection is required for installation", errors)
    
    def test_validate_config_missing_disk(self):
        """Test validation with missing disk selection"""
        config = self.sample_gui_config
        config.partitions.selected_disk = ""
        
        is_valid, errors = self.generator.validate_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("No disk selected for installation", errors)
    
    def test_validate_config_invalid_filesystem(self):
        """Test validation with invalid filesystem"""
        config = self.sample_gui_config
        config.partitions.filesystem = "invalid"
        
        is_valid, errors = self.generator.validate_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Invalid filesystem selection", errors)
    
    def test_validate_config_short_username(self):
        """Test validation with too short username"""
        config = self.sample_gui_config
        config.user.username = "ab"
        
        is_valid, errors = self.generator.validate_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Username must be at least 3 characters", errors)
    
    def test_generate_archinstall_config_basic(self):
        """Test basic archinstall configuration generation"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        
        self.assertIsInstance(config, dict)
        self.assertIn("config", config)
        
        arch_config = config["config"]
        
        # Check basic settings
        self.assertEqual(arch_config["hostname"], "archlinux")
        self.assertEqual(arch_config["timezone"], "UTC")
        self.assertEqual(arch_config["bootloader"], "Grub")
        
        # Check locale configuration
        self.assertIn("locale_config", arch_config)
        locale_config = arch_config["locale_config"]
        self.assertEqual(locale_config["kb_layout"], "us")
        self.assertEqual(locale_config["sys_lang"], "en_US")
    
    def test_generate_archinstall_config_disk_uefi(self):
        """Test disk configuration generation for UEFI system"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        
        disk_config = config["config"]["disk_config"]
        self.assertIn("/dev/sda", disk_config)
        
        partitions = disk_config["/dev/sda"]["partitions"]
        self.assertGreater(len(partitions), 0)
        
        # Check for EFI boot partition
        boot_partition = partitions[0]
        self.assertTrue(boot_partition["boot"])
        self.assertEqual(boot_partition["filesystem"]["format"], "fat32")
        self.assertEqual(boot_partition["mountpoint"], "/boot")
    
    def test_generate_archinstall_config_disk_bios(self):
        """Test disk configuration generation for BIOS system"""
        config = self.sample_gui_config
        config.hardware.boot_mode = "bios"
        
        arch_config = self.generator.generate_archinstall_config(config)
        
        disk_config = arch_config["config"]["disk_config"]
        partitions = disk_config["/dev/sda"]["partitions"]
        
        # Check for BIOS boot partition
        boot_partition = partitions[0]
        self.assertTrue(boot_partition["boot"])
        self.assertIsNone(boot_partition["filesystem"])
        self.assertEqual(boot_partition["size"], "1MiB")
    
    def test_generate_archinstall_config_encryption(self):
        """Test disk encryption configuration"""
        config = self.sample_gui_config
        config.partitions.enable_encryption = True
        
        arch_config = self.generator.generate_archinstall_config(config)
        
        # Check encryption configuration
        self.assertIn("disk_encryption", arch_config["config"])
        encryption_config = arch_config["config"]["disk_encryption"]
        self.assertEqual(encryption_config["encryption_type"], "luks")
        self.assertIn("/dev/sda2", encryption_config["partitions"])
    
    def test_generate_archinstall_config_user(self):
        """Test user configuration generation"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        
        user_config = config["config"]["user_config"]
        self.assertIn("testuser", user_config)
        
        user_info = user_config["testuser"]
        self.assertEqual(user_info["!password"], "$6$salt$hash")
        self.assertTrue(user_info["sudo"])
    
    def test_calculate_swap_size_small_memory(self):
        """Test swap size calculation for small memory systems"""
        config = self.sample_gui_config
        config.hardware.memory_gb = 2
        
        swap_size = self.generator._calculate_swap_size(config)
        self.assertEqual(swap_size, 2048)  # 2GB
    
    def test_calculate_swap_size_medium_memory(self):
        """Test swap size calculation for medium memory systems"""
        config = self.sample_gui_config
        config.hardware.memory_gb = 8
        
        swap_size = self.generator._calculate_swap_size(config)
        self.assertEqual(swap_size, 2048)  # 2GB
    
    def test_calculate_swap_size_large_memory(self):
        """Test swap size calculation for large memory systems"""
        config = self.sample_gui_config
        config.hardware.memory_gb = 32
        
        swap_size = self.generator._calculate_swap_size(config)
        self.assertEqual(swap_size, 8192)  # 8GB max
    
    def test_calculate_swap_size_custom(self):
        """Test custom swap size"""
        config = self.sample_gui_config
        config.partitions.swap_size = 4096
        
        swap_size = self.generator._calculate_swap_size(config)
        self.assertEqual(swap_size, 4096)
    
    def test_get_graphics_packages_intel(self):
        """Test Intel graphics packages"""
        packages = self.generator._get_graphics_packages(GraphicsType.INTEL)
        
        self.assertIn("mesa", packages)
        self.assertIn("intel-media-driver", packages)
        self.assertIn("vulkan-intel", packages)
    
    def test_get_graphics_packages_amd(self):
        """Test AMD graphics packages"""
        packages = self.generator._get_graphics_packages(GraphicsType.AMD)
        
        self.assertIn("mesa", packages)
        self.assertIn("xf86-video-amdgpu", packages)
        self.assertIn("vulkan-radeon", packages)
    
    def test_get_graphics_packages_nvidia(self):
        """Test NVIDIA graphics packages"""
        packages = self.generator._get_graphics_packages(GraphicsType.NVIDIA)
        
        self.assertIn("nvidia", packages)
        self.assertIn("nvidia-utils", packages)
        self.assertIn("nvidia-settings", packages)
    
    def test_get_graphics_packages_unknown(self):
        """Test unknown graphics packages"""
        packages = self.generator._get_graphics_packages(GraphicsType.UNKNOWN)
        
        self.assertIn("mesa", packages)
        self.assertEqual(len(packages), 1)
    
    def test_packages_configuration(self):
        """Test package configuration generation"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        
        packages = config["config"]["packages"]
        
        # Check essential packages are included
        essential_packages = [
            "hyprland", "sway", "sddm", "networkmanager",
            "pipewire", "alacritty", "firefox"
        ]
        
        for package in essential_packages:
            self.assertIn(package, packages)
        
        # Check additional packages are included
        self.assertIn("vim", packages)
        self.assertIn("htop", packages)
    
    def test_post_install_hooks(self):
        """Test post-installation custom commands"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        
        custom_commands = config["config"]["custom-commands"]
        
        # Check essential services are enabled
        self.assertIn("systemctl enable NetworkManager", custom_commands)
        self.assertIn("systemctl enable sddm", custom_commands)
        
        # Check user directory creation
        user_commands = [cmd for cmd in custom_commands if "testuser" in cmd]
        self.assertGreater(len(user_commands), 0)
    
    def test_save_and_load_config_file(self):
        """Test saving and loading configuration to/from file"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_file = f.name
        
        try:
            # Save configuration
            self.generator.save_config_to_file(config, temp_file)
            self.assertTrue(os.path.exists(temp_file))
            
            # Load configuration
            loaded_config = self.generator.load_config_from_file(temp_file)
            
            # Compare configurations
            self.assertEqual(config, loaded_config)
            
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
    
    def test_save_config_invalid_path(self):
        """Test saving configuration to invalid path"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        
        with self.assertRaises(ValidationError):
            self.generator.save_config_to_file(config, "/invalid/path/config.json")
    
    def test_load_config_nonexistent_file(self):
        """Test loading configuration from nonexistent file"""
        with self.assertRaises(ValidationError):
            self.generator.load_config_from_file("/nonexistent/config.json")
    
    def test_validate_archinstall_config_valid(self):
        """Test validation of valid archinstall configuration"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        
        is_valid, errors = self.generator.validate_archinstall_config(config)
        
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
    
    def test_validate_archinstall_config_missing_config(self):
        """Test validation of archinstall config missing main config section"""
        config = {"version": "2.8.0"}
        
        is_valid, errors = self.generator.validate_archinstall_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Missing 'config' section", errors)
    
    def test_validate_archinstall_config_missing_sections(self):
        """Test validation of archinstall config missing required sections"""
        config = {
            "config": {
                "hostname": "test"
            }
        }
        
        is_valid, errors = self.generator.validate_archinstall_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Missing required section: disk_config", errors)
        self.assertIn("Missing required section: user_config", errors)
    
    def test_validate_archinstall_config_empty_disk(self):
        """Test validation of archinstall config with empty disk config"""
        config = {
            "config": {
                "disk_config": {},
                "user_config": {"user": {"!password": "hash"}},
                "locale_config": {"kb_layout": "us"},
                "bootloader": "Grub"
            }
        }
        
        is_valid, errors = self.generator.validate_archinstall_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Disk configuration is empty", errors)
    
    def test_validate_archinstall_config_invalid_bootloader(self):
        """Test validation of archinstall config with invalid bootloader"""
        config = self.generator.generate_archinstall_config(self.sample_gui_config)
        config["config"]["bootloader"] = "invalid"
        
        is_valid, errors = self.generator.validate_archinstall_config(config)
        
        self.assertFalse(is_valid)
        self.assertIn("Invalid bootloader: invalid", errors)
    
    def test_generate_config_validation_error(self):
        """Test that invalid GUI config raises ValidationError"""
        config = self.sample_gui_config
        config.user.username = ""  # Invalid username
        
        with self.assertRaises(ValidationError) as context:
            self.generator.generate_archinstall_config(config)
        
        self.assertIn("Configuration validation failed", str(context.exception))


class TestConfigModels(unittest.TestCase):
    """Test cases for configuration data models"""
    
    def test_gui_config_creation(self):
        """Test GUIConfig creation with all fields"""
        hardware = HardwareInfo(
            storage_speed=StorageSpeed.NVME,
            memory_gb=16,
            cpu_cores=8,
            graphics=GraphicsInfo(
                type=GraphicsType.AMD,
                driver="amdgpu",
                vendor="AMD",
                model="RX 6800"
            ),
            boot_mode="uefi"
        )
        
        network = NetworkConfig(
            connection_type="ethernet",
            device="eth0",
            is_connected=True
        )
        
        partitions = PartitionConfig(
            selected_disk="nvme0n1",
            partition_scheme="auto",
            filesystem="btrfs",
            enable_encryption=True
        )
        
        user = UserConfig(
            username="archuser",
            password_hash="$6$test$hash",
            is_admin=False
        )
        
        desktop = DesktopConfig(
            enable_end4_rice=False,
            display_manager="gdm",
            additional_packages=["code", "discord"]
        )
        
        gui_config = GUIConfig(
            hardware=hardware,
            network=network,
            partitions=partitions,
            user=user,
            desktop=desktop,
            locale="de_DE.UTF-8",
            timezone="Europe/Berlin",
            keyboard_layout="de"
        )
        
        # Test all fields are set correctly
        self.assertEqual(gui_config.hardware.storage_speed, StorageSpeed.NVME)
        self.assertEqual(gui_config.network.connection_type, "ethernet")
        self.assertEqual(gui_config.partitions.filesystem, "btrfs")
        self.assertEqual(gui_config.user.username, "archuser")
        self.assertFalse(gui_config.desktop.enable_end4_rice)
        self.assertEqual(gui_config.locale, "de_DE.UTF-8")
    
    def test_storage_speed_enum(self):
        """Test StorageSpeed enum values"""
        self.assertEqual(StorageSpeed.USB2.value, "USB2")
        self.assertEqual(StorageSpeed.USB3.value, "USB3")
        self.assertEqual(StorageSpeed.NVME.value, "NVMe")
        self.assertEqual(StorageSpeed.SATA.value, "SATA")
    
    def test_graphics_type_enum(self):
        """Test GraphicsType enum values"""
        self.assertEqual(GraphicsType.INTEL.value, "intel")
        self.assertEqual(GraphicsType.AMD.value, "amd")
        self.assertEqual(GraphicsType.NVIDIA.value, "nvidia")
        self.assertEqual(GraphicsType.UNKNOWN.value, "unknown")


if __name__ == '__main__':
    unittest.main()