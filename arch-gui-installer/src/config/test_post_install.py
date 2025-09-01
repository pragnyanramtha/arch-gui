"""
Unit tests for post-installation configuration manager.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
from pathlib import Path
import tempfile
import shutil
import os

from .post_install import PostInstallationManager, PostInstallResult, PostInstallError
from .models import GUIConfig, UserConfig, DesktopConfig, HardwareInfo, NetworkConfig, PartitionConfig
from .models import StorageSpeed, GraphicsInfo, GraphicsType


class TestPostInstallationManager(unittest.TestCase):
    """Test cases for PostInstallationManager"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.target_root = Path(self.temp_dir) / "target"
        self.iso_root = Path(self.temp_dir) / "iso"
        
        # Create directory structure
        self.target_root.mkdir(parents=True)
        self.iso_root.mkdir(parents=True)
        
        # Create mock ISO structure
        iso_skel = self.iso_root / "etc" / "skel" / ".config"
        iso_skel.mkdir(parents=True)
        
        # Create mock Hyprland config
        hypr_config = iso_skel / "hypr"
        hypr_config.mkdir()
        (hypr_config / "hyprland.conf").write_text("# Mock Hyprland config")
        
        # Create mock end_4 dotfiles
        (iso_skel / "waybar").mkdir()
        (iso_skel / "waybar" / "config").write_text('{"mock": "waybar config"}')
        
        # Create mock wallpapers
        wallpapers = self.iso_root / "usr" / "share" / "backgrounds" / "end4"
        wallpapers.mkdir(parents=True)
        (wallpapers / "wallpaper.jpg").write_text("mock wallpaper")
        
        self.manager = PostInstallationManager(
            target_root=str(self.target_root),
            iso_root=str(self.iso_root)
        )
        
        # Create test configuration
        self.test_config = self._create_test_config()
    
    def tearDown(self):
        """Clean up test fixtures"""
        shutil.rmtree(self.temp_dir)
    
    def _create_test_config(self) -> GUIConfig:
        """Create test GUI configuration"""
        graphics = GraphicsInfo(
            type=GraphicsType.INTEL,
            driver="i915",
            vendor="Intel",
            model="UHD Graphics"
        )
        
        hardware = HardwareInfo(
            storage_speed=StorageSpeed.USB3,
            memory_gb=8,
            cpu_cores=4,
            graphics=graphics,
            boot_mode="uefi"
        )
        
        network = NetworkConfig(
            connection_type="wifi",
            ssid="TestNetwork",
            is_connected=True
        )
        
        partitions = PartitionConfig(
            selected_disk="sda",
            partition_scheme="auto",
            filesystem="ext4"
        )
        
        user = UserConfig(
            username="testuser",
            password_hash="$6$test$hash",
            is_admin=True
        )
        
        desktop = DesktopConfig(
            enable_end4_rice=True,
            display_manager="sddm"
        )
        
        return GUIConfig(
            hardware=hardware,
            network=network,
            partitions=partitions,
            user=user,
            desktop=desktop
        )
    
    @patch('subprocess.run')
    def test_prepare_chroot_environment_success(self, mock_run):
        """Test successful chroot environment preparation"""
        mock_run.return_value = Mock(returncode=0)
        
        result = self.manager._prepare_chroot_environment()
        
        self.assertTrue(result)
        # Verify mount commands were called
        self.assertTrue(mock_run.called)
        
        # Check that mount points were created
        expected_dirs = ["proc", "sys", "dev", "dev/pts", "run"]
        for dir_name in expected_dirs:
            self.assertTrue((self.target_root / dir_name).exists())
    
    @patch('subprocess.run')
    def test_prepare_chroot_environment_failure(self, mock_run):
        """Test chroot environment preparation failure"""
        mock_run.return_value = Mock(returncode=1, stderr="Mount failed")
        
        result = self.manager._prepare_chroot_environment()
        
        # Should still return True as mount failures are logged but not fatal
        self.assertTrue(result)
    
    def test_copy_hyprland_config_success(self):
        """Test successful Hyprland configuration copying"""
        # Create user home directory
        user_home = self.target_root / "home" / "testuser"
        user_home.mkdir(parents=True)
        
        result = self.manager._copy_hyprland_config(self.test_config.user)
        
        self.assertTrue(result)
        
        # Verify Hyprland config was copied
        target_hypr = user_home / ".config" / "hypr"
        self.assertTrue(target_hypr.exists())
        self.assertTrue((target_hypr / "hyprland.conf").exists())
    
    def test_copy_hyprland_config_missing_iso_config(self):
        """Test Hyprland config copying when ISO config is missing"""
        # Remove ISO Hyprland config
        shutil.rmtree(self.manager.iso_hyprland_config)
        
        # Create user home directory
        user_home = self.target_root / "home" / "testuser"
        user_home.mkdir(parents=True)
        
        result = self.manager._copy_hyprland_config(self.test_config.user)
        
        self.assertTrue(result)
        
        # Verify basic Hyprland config was created
        target_hypr = user_home / ".config" / "hypr"
        self.assertTrue(target_hypr.exists())
        self.assertTrue((target_hypr / "hyprland.conf").exists())
        
        # Verify it contains basic configuration
        config_content = (target_hypr / "hyprland.conf").read_text()
        self.assertIn("Basic Hyprland configuration", config_content)
    
    def test_copy_end4_dotfiles_success(self):
        """Test successful end_4 dotfiles copying"""
        # Create user home directory
        user_home = self.target_root / "home" / "testuser"
        user_home.mkdir(parents=True)
        
        result = self.manager._copy_end4_dotfiles(self.test_config.user)
        
        self.assertTrue(result)
        
        # Verify dotfiles were copied
        target_config = user_home / ".config"
        self.assertTrue(target_config.exists())
        self.assertTrue((target_config / "waybar").exists())
        self.assertTrue((target_config / "waybar" / "config").exists())
        
        # Verify wallpapers were copied
        target_wallpapers = user_home / "Pictures" / "Wallpapers"
        self.assertTrue(target_wallpapers.exists())
        self.assertTrue((target_wallpapers / "wallpaper.jpg").exists())
    
    def test_copy_end4_dotfiles_missing_iso_dotfiles(self):
        """Test end_4 dotfiles copying when ISO dotfiles are missing"""
        # Remove ISO dotfiles
        shutil.rmtree(self.manager.iso_end4_dotfiles)
        
        # Create user home directory
        user_home = self.target_root / "home" / "testuser"
        user_home.mkdir(parents=True)
        
        result = self.manager._copy_end4_dotfiles(self.test_config.user)
        
        self.assertTrue(result)
        
        # Verify minimal dotfiles were created
        target_config = user_home / ".config"
        self.assertTrue(target_config.exists())
        self.assertTrue((target_config / "waybar").exists())
        self.assertTrue((target_config / "kitty").exists())
    
    @patch('subprocess.run')
    def test_setup_grub_config_success(self, mock_run):
        """Test successful grub configuration setup"""
        mock_run.return_value = Mock(returncode=0)
        
        result = self.manager._setup_grub_config(self.test_config)
        
        self.assertTrue(result)
        
        # Verify grub commands were called
        expected_calls = [
            call(['arch-chroot', str(self.target_root), 'grub-install', 
                  '--target=x86_64-efi', '--efi-directory=/boot', '--bootloader-id=GRUB'],
                 capture_output=True, text=True),
            call(['arch-chroot', str(self.target_root), 'grub-mkconfig', 
                  '-o', '/boot/grub/grub.cfg'],
                 capture_output=True, text=True)
        ]
        mock_run.assert_has_calls(expected_calls)
    
    @patch('subprocess.run')
    def test_setup_grub_config_failure(self, mock_run):
        """Test grub configuration setup failure"""
        mock_run.return_value = Mock(returncode=1, stderr="Grub install failed")
        
        result = self.manager._setup_grub_config(self.test_config)
        
        self.assertFalse(result)
    
    @patch('subprocess.run')
    def test_setup_display_manager_success(self, mock_run):
        """Test successful display manager setup"""
        mock_run.return_value = Mock(returncode=0)
        
        result = self.manager._setup_display_manager(self.test_config)
        
        self.assertTrue(result)
        
        # Verify SDDM was enabled
        mock_run.assert_called_with([
            'arch-chroot', str(self.target_root),
            'systemctl', 'enable', 'sddm'
        ], capture_output=True, text=True)
        
        # Verify SDDM config was created
        sddm_config = self.target_root / "etc" / "sddm.conf.d" / "hyprland.conf"
        self.assertTrue(sddm_config.exists())
        
        # Verify Hyprland desktop entry was created
        hyprland_desktop = self.target_root / "usr" / "share" / "wayland-sessions" / "hyprland.desktop"
        self.assertTrue(hyprland_desktop.exists())
    
    @patch('subprocess.run')
    def test_install_end4_dependencies_success(self, mock_run):
        """Test successful end_4 dependencies installation"""
        mock_run.return_value = Mock(returncode=0)
        
        result = self.manager._install_end4_dependencies()
        
        self.assertTrue(result)
        
        # Verify pacman was called with expected packages
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], 'arch-chroot')
        self.assertEqual(args[1], str(self.target_root))
        self.assertEqual(args[2], 'pacman')
        self.assertEqual(args[3], '-S')
        self.assertEqual(args[4], '--noconfirm')
        
        # Check some expected packages are included
        expected_packages = ['waybar', 'wofi', 'kitty', 'hyprland']
        for package in expected_packages:
            if package in ['waybar', 'wofi', 'kitty']:  # These should definitely be in the list
                self.assertIn(package, args)
    
    @patch('subprocess.run')
    def test_set_proper_permissions_success(self, mock_run):
        """Test successful permissions setting"""
        # Mock id commands to return UID and GID
        mock_run.side_effect = [
            Mock(returncode=0, stdout="1000\n"),  # UID
            Mock(returncode=0, stdout="1000\n"),  # GID
            Mock(returncode=0),  # chown
            Mock(returncode=0)   # chmod
        ]
        
        result = self.manager._set_proper_permissions(self.test_config.user)
        
        self.assertTrue(result)
        
        # Verify all commands were called
        expected_calls = [
            call(['arch-chroot', str(self.target_root), 'id', '-u', 'testuser'],
                 capture_output=True, text=True),
            call(['arch-chroot', str(self.target_root), 'id', '-g', 'testuser'],
                 capture_output=True, text=True),
            call(['arch-chroot', str(self.target_root), 'chown', '-R', '1000:1000', '/home/testuser'],
                 capture_output=True, text=True),
            call(['arch-chroot', str(self.target_root), 'chmod', '-R', '755', '/home/testuser/.config'],
                 capture_output=True, text=True)
        ]
        mock_run.assert_has_calls(expected_calls)
    
    @patch('subprocess.run')
    def test_cleanup_chroot_environment(self, mock_run):
        """Test chroot environment cleanup"""
        mock_run.return_value = Mock(returncode=0)
        
        # Create mount point directories
        for mount_point in ["proc", "sys", "dev", "dev/pts", "run"]:
            (self.target_root / mount_point).mkdir(parents=True, exist_ok=True)
        
        self.manager._cleanup_chroot_environment()
        
        # Verify umount commands were called
        self.assertTrue(mock_run.called)
        
        # Check that umount was called for each mount point
        umount_calls = [call for call in mock_run.call_args_list if 'umount' in call[0][0]]
        self.assertEqual(len(umount_calls), 5)  # Should unmount 5 filesystems
    
    @patch.object(PostInstallationManager, '_prepare_chroot_environment')
    @patch.object(PostInstallationManager, '_copy_hyprland_config')
    @patch.object(PostInstallationManager, '_copy_end4_dotfiles')
    @patch.object(PostInstallationManager, '_setup_grub_config')
    @patch.object(PostInstallationManager, '_setup_display_manager')
    @patch.object(PostInstallationManager, '_install_end4_dependencies')
    @patch.object(PostInstallationManager, '_set_proper_permissions')
    @patch.object(PostInstallationManager, '_cleanup_chroot_environment')
    def test_run_post_installation_success(self, mock_cleanup, mock_permissions, 
                                         mock_deps, mock_display, mock_grub,
                                         mock_dotfiles, mock_hyprland, mock_chroot):
        """Test successful complete post-installation process"""
        # Mock all methods to return True
        mock_chroot.return_value = True
        mock_hyprland.return_value = True
        mock_dotfiles.return_value = True
        mock_grub.return_value = True
        mock_display.return_value = True
        mock_deps.return_value = True
        mock_permissions.return_value = True
        
        result = self.manager.run_post_installation(self.test_config)
        
        self.assertIsInstance(result, PostInstallResult)
        self.assertTrue(result.success)
        self.assertEqual(len(result.failed_tasks), 0)
        self.assertEqual(len(result.error_messages), 0)
        
        # Verify all methods were called
        mock_chroot.assert_called_once()
        mock_hyprland.assert_called_once_with(self.test_config.user)
        mock_dotfiles.assert_called_once_with(self.test_config.user)
        mock_grub.assert_called_once_with(self.test_config)
        mock_display.assert_called_once_with(self.test_config)
        mock_deps.assert_called_once()
        mock_permissions.assert_called_once_with(self.test_config.user)
        mock_cleanup.assert_called_once()
    
    @patch.object(PostInstallationManager, '_prepare_chroot_environment')
    @patch.object(PostInstallationManager, '_copy_hyprland_config')
    @patch.object(PostInstallationManager, '_copy_end4_dotfiles')
    @patch.object(PostInstallationManager, '_setup_grub_config')
    @patch.object(PostInstallationManager, '_setup_display_manager')
    @patch.object(PostInstallationManager, '_install_end4_dependencies')
    @patch.object(PostInstallationManager, '_set_proper_permissions')
    @patch.object(PostInstallationManager, '_cleanup_chroot_environment')
    def test_run_post_installation_partial_failure(self, mock_cleanup, mock_permissions, 
                                                  mock_deps, mock_display, mock_grub,
                                                  mock_dotfiles, mock_hyprland, mock_chroot):
        """Test post-installation process with some failures"""
        # Mock some methods to fail
        mock_chroot.return_value = True
        mock_hyprland.return_value = False  # Fail
        mock_dotfiles.return_value = True
        mock_grub.return_value = False  # Fail
        mock_display.return_value = True
        mock_deps.return_value = True
        mock_permissions.return_value = True
        
        result = self.manager.run_post_installation(self.test_config)
        
        self.assertIsInstance(result, PostInstallResult)
        self.assertFalse(result.success)
        self.assertEqual(len(result.failed_tasks), 2)
        self.assertIn("hyprland_config_copy", result.failed_tasks)
        self.assertIn("grub_setup", result.failed_tasks)
        self.assertEqual(len(result.error_messages), 2)
    
    @patch.object(PostInstallationManager, '_prepare_chroot_environment')
    def test_run_post_installation_exception(self, mock_chroot):
        """Test post-installation process with exception"""
        # Mock method to raise exception
        mock_chroot.side_effect = Exception("Test exception")
        
        result = self.manager.run_post_installation(self.test_config)
        
        self.assertIsInstance(result, PostInstallResult)
        self.assertFalse(result.success)
        self.assertIn("post_installation_exception", result.failed_tasks)
        self.assertIn("Test exception", result.error_messages)


if __name__ == '__main__':
    unittest.main()