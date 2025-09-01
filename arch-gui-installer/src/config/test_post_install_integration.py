#!/usr/bin/env python3
"""
Integration test for post-installation configuration manager.

This test verifies that the PostInstallationManager can be properly imported
and integrated with the existing configuration system.
"""

import unittest
import tempfile
import shutil
from pathlib import Path

from config import (
    PostInstallationManager, PostInstallResult, PostInstallError,
    GUIConfig, UserConfig, DesktopConfig, HardwareInfo, 
    NetworkConfig, PartitionConfig, StorageSpeed, 
    GraphicsInfo, GraphicsType
)


class TestPostInstallIntegration(unittest.TestCase):
    """Integration tests for PostInstallationManager"""
    
    def setUp(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.target_root = Path(self.temp_dir) / "target"
        self.iso_root = Path(self.temp_dir) / "iso"
        
        # Create directory structure
        self.target_root.mkdir(parents=True)
        self.iso_root.mkdir(parents=True)
        
        self.manager = PostInstallationManager(
            target_root=str(self.target_root),
            iso_root=str(self.iso_root)
        )
    
    def tearDown(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir)
    
    def test_import_from_config_module(self):
        """Test that PostInstallationManager can be imported from config module"""
        # This test verifies the __init__.py exports work correctly
        self.assertIsNotNone(PostInstallationManager)
        self.assertIsNotNone(PostInstallResult)
        self.assertIsNotNone(PostInstallError)
    
    def test_manager_initialization(self):
        """Test PostInstallationManager initialization"""
        manager = PostInstallationManager()
        
        # Check default paths
        self.assertEqual(str(manager.target_root), "/mnt")
        self.assertEqual(str(manager.iso_root), "/")
        
        # Check ISO paths are set correctly
        self.assertEqual(
            str(manager.iso_hyprland_config),
            "/etc/skel/.config/hypr"
        )
        self.assertEqual(
            str(manager.iso_end4_dotfiles),
            "/etc/skel/.config"
        )
        self.assertEqual(
            str(manager.iso_wallpapers),
            "/usr/share/backgrounds/end4"
        )
    
    def test_manager_with_custom_paths(self):
        """Test PostInstallationManager with custom paths"""
        custom_target = "/custom/target"
        custom_iso = "/custom/iso"
        
        manager = PostInstallationManager(
            target_root=custom_target,
            iso_root=custom_iso
        )
        
        self.assertEqual(str(manager.target_root), custom_target)
        self.assertEqual(str(manager.iso_root), custom_iso)
    
    def test_config_integration(self):
        """Test integration with GUIConfig data models"""
        # Create a complete GUIConfig
        graphics = GraphicsInfo(
            type=GraphicsType.AMD,
            driver="amdgpu",
            vendor="AMD",
            model="RX 6600"
        )
        
        hardware = HardwareInfo(
            storage_speed=StorageSpeed.NVME,
            memory_gb=16,
            cpu_cores=8,
            graphics=graphics,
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
            enable_encryption=True,
            swap_size=8192
        )
        
        user = UserConfig(
            username="gamer",
            password_hash="$6$test$hash",
            is_admin=True,
            shell="/bin/zsh"
        )
        
        desktop = DesktopConfig(
            enable_end4_rice=True,
            display_manager="sddm",
            additional_packages=["steam", "discord", "obs-studio"],
            custom_configs={"theme": "dark"}
        )
        
        config = GUIConfig(
            hardware=hardware,
            network=network,
            partitions=partitions,
            user=user,
            desktop=desktop,
            locale="en_US.UTF-8",
            timezone="America/Los_Angeles",
            keyboard_layout="us"
        )
        
        # Verify the manager can accept this configuration
        # (We won't run the actual post-installation since we don't have a real environment)
        self.assertIsInstance(config, GUIConfig)
        self.assertEqual(config.user.username, "gamer")
        self.assertEqual(config.desktop.enable_end4_rice, True)
        self.assertEqual(config.hardware.storage_speed, StorageSpeed.NVME)
    
    def test_post_install_result_structure(self):
        """Test PostInstallResult data structure"""
        result = PostInstallResult(
            success=True,
            completed_tasks=["task1", "task2"],
            failed_tasks=[],
            error_messages=[]
        )
        
        self.assertTrue(result.success)
        self.assertEqual(len(result.completed_tasks), 2)
        self.assertEqual(len(result.failed_tasks), 0)
        self.assertEqual(len(result.error_messages), 0)
        
        # Test failure case
        failure_result = PostInstallResult(
            success=False,
            completed_tasks=["task1"],
            failed_tasks=["task2", "task3"],
            error_messages=["Error 1", "Error 2"]
        )
        
        self.assertFalse(failure_result.success)
        self.assertEqual(len(failure_result.completed_tasks), 1)
        self.assertEqual(len(failure_result.failed_tasks), 2)
        self.assertEqual(len(failure_result.error_messages), 2)
    
    def test_post_install_error_exception(self):
        """Test PostInstallError exception"""
        with self.assertRaises(PostInstallError):
            raise PostInstallError("Test error message")
        
        try:
            raise PostInstallError("Test error")
        except PostInstallError as e:
            self.assertEqual(str(e), "Test error")


if __name__ == '__main__':
    # Run integration tests
    unittest.main(verbosity=2)