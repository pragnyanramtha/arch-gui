#!/usr/bin/env python3
"""
Automated ISO build and boot testing in virtual machines.
"""

import unittest
import subprocess
import os
import time
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Optional, List
import json


class ISOBuildTester:
    """Handles automated ISO building and testing"""
    
    def __init__(self, project_root: Optional[str] = None):
        if project_root is None:
            # Assume we're in src directory, go up to project root
            self.project_root = Path(__file__).parent.parent
        else:
            self.project_root = Path(project_root)
        
        self.build_dir = self.project_root / "build"
        self.iso_path = None
        self.test_results = {
            'build_success': False,
            'build_time': 0,
            'iso_size_mb': 0,
            'boot_test_success': False,
            'boot_time': 0,
            'errors': []
        }
    
    def check_build_dependencies(self) -> bool:
        """Check if all build dependencies are available"""
        required_commands = [
            'mkarchiso',
            'qemu-system-x86_64',
            'qemu-img'
        ]
        
        missing_deps = []
        for cmd in required_commands:
            if shutil.which(cmd) is None:
                missing_deps.append(cmd)
        
        if missing_deps:
            self.test_results['errors'].append(f"Missing dependencies: {', '.join(missing_deps)}")
            return False
        
        return True
    
    def build_iso(self) -> bool:
        """Build the custom Arch ISO"""
        print("Building custom Arch ISO...")
        
        if not self.check_build_dependencies():
            return False
        
        # Ensure build directory exists
        self.build_dir.mkdir(exist_ok=True)
        
        # Path to archiso profile
        archiso_profile = self.project_root / "archiso"
        
        if not archiso_profile.exists():
            self.test_results['errors'].append(f"Archiso profile not found at {archiso_profile}")
            return False
        
        # Build command
        build_script = self.project_root / "scripts" / "build-iso.sh"
        
        if build_script.exists():
            # Use existing build script
            cmd = [str(build_script)]
        else:
            # Use direct mkarchiso command
            cmd = [
                'mkarchiso',
                '-v',
                '-w', str(self.build_dir / 'work'),
                '-o', str(self.build_dir / 'out'),
                str(archiso_profile)
            ]
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                cmd,
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                timeout=1800  # 30 minutes timeout
            )
            
            build_time = time.time() - start_time
            self.test_results['build_time'] = build_time
            
            if result.returncode == 0:
                # Find the generated ISO
                out_dir = self.build_dir / 'out'
                iso_files = list(out_dir.glob('*.iso'))
                
                if iso_files:
                    self.iso_path = iso_files[0]
                    iso_size = self.iso_path.stat().st_size / (1024 * 1024)  # MB
                    self.test_results['iso_size_mb'] = iso_size
                    self.test_results['build_success'] = True
                    
                    print(f"ISO built successfully: {self.iso_path}")
                    print(f"Build time: {build_time:.1f}s")
                    print(f"ISO size: {iso_size:.1f}MB")
                    return True
                else:
                    self.test_results['errors'].append("ISO file not found after build")
                    return False
            else:
                self.test_results['errors'].append(f"Build failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.test_results['errors'].append("Build timed out after 30 minutes")
            return False
        except Exception as e:
            self.test_results['errors'].append(f"Build error: {str(e)}")
            return False
    
    def test_iso_boot(self, timeout: int = 120) -> bool:
        """Test ISO boot in QEMU virtual machine"""
        print("Testing ISO boot in virtual machine...")
        
        if not self.iso_path or not self.iso_path.exists():
            self.test_results['errors'].append("No ISO file available for boot test")
            return False
        
        # Create temporary directory for VM
        with tempfile.TemporaryDirectory() as temp_dir:
            # QEMU command for boot test
            cmd = [
                'qemu-system-x86_64',
                '-m', '2048',  # 2GB RAM
                '-smp', '2',   # 2 CPU cores
                '-cdrom', str(self.iso_path),
                '-boot', 'd',
                '-display', 'none',  # Headless
                '-serial', 'stdio',  # Serial output to stdout
                '-no-reboot',
                '-enable-kvm' if self._kvm_available() else '-accel', 'tcg'
            ]
            
            start_time = time.time()
            
            try:
                # Start QEMU process
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    cwd=temp_dir
                )
                
                # Monitor boot process
                boot_success = self._monitor_boot_process(process, timeout)
                boot_time = time.time() - start_time
                
                self.test_results['boot_time'] = boot_time
                self.test_results['boot_test_success'] = boot_success
                
                # Terminate QEMU
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                
                if boot_success:
                    print(f"Boot test successful in {boot_time:.1f}s")
                else:
                    print(f"Boot test failed after {boot_time:.1f}s")
                
                return boot_success
                
            except Exception as e:
                self.test_results['errors'].append(f"Boot test error: {str(e)}")
                return False
    
    def _kvm_available(self) -> bool:
        """Check if KVM acceleration is available"""
        return os.path.exists('/dev/kvm') and os.access('/dev/kvm', os.R_OK | os.W_OK)
    
    def _monitor_boot_process(self, process: subprocess.Popen, timeout: int) -> bool:
        """Monitor the boot process for success indicators"""
        start_time = time.time()
        boot_indicators = [
            "Welcome to Arch Linux",
            "archiso login:",
            "root@archiso",
            "GUI installer starting",
            "Display manager started"
        ]
        
        output_buffer = ""
        
        while time.time() - start_time < timeout:
            if process.poll() is not None:
                # Process has terminated
                break
            
            try:
                # Read output with timeout
                output = process.stdout.read(1024)
                if output:
                    output_buffer += output
                    
                    # Check for boot success indicators
                    for indicator in boot_indicators:
                        if indicator.lower() in output_buffer.lower():
                            return True
                    
                    # Keep buffer size manageable
                    if len(output_buffer) > 10000:
                        output_buffer = output_buffer[-5000:]
                
                time.sleep(0.5)
                
            except Exception:
                break
        
        return False
    
    def run_full_test(self) -> Dict[str, Any]:
        """Run complete ISO build and boot test"""
        print("Starting automated ISO build and boot test...")
        print("=" * 50)
        
        # Step 1: Build ISO
        build_success = self.build_iso()
        
        if build_success:
            # Step 2: Test boot
            boot_success = self.test_iso_boot()
        else:
            print("Skipping boot test due to build failure")
            boot_success = False
        
        # Generate report
        self._generate_test_report()
        
        return self.test_results
    
    def _generate_test_report(self):
        """Generate detailed test report"""
        print("\n" + "=" * 50)
        print("ISO BUILD AND BOOT TEST REPORT")
        print("=" * 50)
        
        print(f"Build Success: {'YES' if self.test_results['build_success'] else 'NO'}")
        if self.test_results['build_time'] > 0:
            print(f"Build Time: {self.test_results['build_time']:.1f} seconds")
        
        if self.test_results['iso_size_mb'] > 0:
            print(f"ISO Size: {self.test_results['iso_size_mb']:.1f} MB")
        
        print(f"Boot Test Success: {'YES' if self.test_results['boot_test_success'] else 'NO'}")
        if self.test_results['boot_time'] > 0:
            print(f"Boot Time: {self.test_results['boot_time']:.1f} seconds")
        
        if self.test_results['errors']:
            print("\nErrors:")
            for error in self.test_results['errors']:
                print(f"  - {error}")
        
        overall_success = (self.test_results['build_success'] and 
                          self.test_results['boot_test_success'])
        print(f"\nOverall Result: {'PASS' if overall_success else 'FAIL'}")


class TestISOAutomation(unittest.TestCase):
    """Unit tests for ISO automation"""
    
    def setUp(self):
        """Set up test environment"""
        self.tester = ISOBuildTester()
    
    def test_dependency_check(self):
        """Test dependency checking"""
        # This will pass or fail based on system setup
        has_deps = self.tester.check_build_dependencies()
        
        if not has_deps:
            self.skipTest("Required dependencies not available")
        
        self.assertTrue(has_deps)
    
    def test_project_structure(self):
        """Test that required project structure exists"""
        # Check for essential directories and files
        required_paths = [
            self.tester.project_root / "archiso",
            self.tester.project_root / "src",
        ]
        
        for path in required_paths:
            self.assertTrue(path.exists(), f"Required path not found: {path}")
    
    def test_archiso_profile_structure(self):
        """Test archiso profile has required structure"""
        archiso_dir = self.tester.project_root / "archiso"
        
        if not archiso_dir.exists():
            self.skipTest("Archiso directory not found")
        
        required_files = [
            "profiledef.sh",
            "packages.x86_64",
            "airootfs"
        ]
        
        for filename in required_files:
            file_path = archiso_dir / filename
            self.assertTrue(file_path.exists(), f"Required archiso file not found: {filename}")
    
    def test_archiso_packages_content(self):
        """Test archiso packages file contains required packages"""
        packages_file = self.tester.project_root / "archiso" / "packages.x86_64"
        
        if not packages_file.exists():
            self.skipTest("packages.x86_64 not found")
        
        content = packages_file.read_text()
        
        # Check for essential packages
        required_packages = [
            "hyprland",
            "sway", 
            "networkmanager",
            "python",
            "python-gobject",
            "gtk4"
        ]
        
        for package in required_packages:
            self.assertIn(package, content, f"Required package {package} not found in packages.x86_64")
    
    def test_archiso_profiledef_content(self):
        """Test archiso profiledef.sh has correct configuration"""
        profiledef_file = self.tester.project_root / "archiso" / "profiledef.sh"
        
        if not profiledef_file.exists():
            self.skipTest("profiledef.sh not found")
        
        content = profiledef_file.read_text()
        
        # Check for essential configuration
        required_configs = [
            "iso_name=",
            "iso_label=",
            "iso_version=",
            "install_dir="
        ]
        
        for config in required_configs:
            self.assertIn(config, content, f"Required config {config} not found in profiledef.sh")
    
    def test_airootfs_structure(self):
        """Test airootfs directory structure"""
        airootfs_dir = self.tester.project_root / "archiso" / "airootfs"
        
        if not airootfs_dir.exists():
            self.skipTest("airootfs directory not found")
        
        # Check for essential directories
        required_dirs = [
            "etc/skel/.config",
            "usr/local/bin",
            "usr/local/share/arch-gui-installer"
        ]
        
        for dir_path in required_dirs:
            full_path = airootfs_dir / dir_path
            self.assertTrue(full_path.exists(), f"Required directory {dir_path} not found in airootfs")
    
    def test_gui_installer_in_airootfs(self):
        """Test GUI installer is present in airootfs"""
        installer_path = (self.tester.project_root / "archiso" / "airootfs" / 
                         "usr/local/share/arch-gui-installer")
        
        if not installer_path.exists():
            self.skipTest("GUI installer directory not found in airootfs")
        
        # Check for essential installer files
        required_files = [
            "main.py",
            "gui/installer_app.py",
            "hardware/detector.py",
            "network/manager.py",
            "config/generator.py"
        ]
        
        for file_path in required_files:
            full_path = installer_path / file_path
            self.assertTrue(full_path.exists(), f"Required installer file {file_path} not found")
    
    def test_systemd_services_in_airootfs(self):
        """Test systemd services are configured in airootfs"""
        systemd_dir = (self.tester.project_root / "archiso" / "airootfs" / 
                      "etc/systemd/system")
        
        if not systemd_dir.exists():
            self.skipTest("systemd directory not found in airootfs")
        
        # Check for installer service
        installer_service = systemd_dir / "arch-gui-installer.service"
        if installer_service.exists():
            content = installer_service.read_text()
            self.assertIn("ExecStart=", content)
            self.assertIn("arch-gui-installer", content)
    
    @unittest.skipUnless(shutil.which('mkarchiso'), "mkarchiso not available")
    def test_build_iso_dry_run(self):
        """Test ISO build process (dry run)"""
        # This is a more comprehensive test that would actually build
        # Skip by default to avoid long build times in regular testing
        self.skipTest("ISO build test skipped (use --run-iso-tests to enable)")
    
    @unittest.skipUnless(shutil.which('qemu-system-x86_64'), "QEMU not available")
    def test_boot_test_setup(self):
        """Test boot test setup without actual ISO"""
        # Test that we can set up QEMU environment
        kvm_available = self.tester._kvm_available()
        
        # This is informational - KVM not required but improves performance
        print(f"KVM acceleration available: {kvm_available}")
        
        # Test QEMU version
        try:
            result = subprocess.run(['qemu-system-x86_64', '--version'], 
                                  capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            print(f"QEMU version: {result.stdout.strip()}")
        except Exception as e:
            self.fail(f"QEMU version check failed: {e}")


def run_iso_automation_tests():
    """Run ISO automation test suite"""
    print("Arch GUI Installer - ISO Automation Test Suite")
    print("=" * 60)
    
    # Check if full ISO testing is requested
    import sys
    run_full_tests = '--run-iso-tests' in sys.argv
    
    if run_full_tests:
        print("Running full ISO build and boot tests...")
        tester = ISOBuildTester()
        results = tester.run_full_test()
        
        success = (results['build_success'] and results['boot_test_success'])
        return success
    else:
        print("Running ISO automation unit tests...")
        print("(Use --run-iso-tests for full ISO build and boot testing)")
        
        # Run unit tests
        suite = unittest.TestLoader().loadTestsFromTestCase(TestISOAutomation)
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        success = len(result.failures) == 0 and len(result.errors) == 0
        
        print(f"\nUnit test result: {'PASS' if success else 'FAIL'}")
        return success


if __name__ == "__main__":
    success = run_iso_automation_tests()
    sys.exit(0 if success else 1)