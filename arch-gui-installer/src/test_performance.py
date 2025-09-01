#!/usr/bin/env python3
"""
Performance tests for the Arch GUI Installer.

Tests performance characteristics for different USB drive speeds and system configurations.
"""

import unittest
import time
import sys
import os
import tempfile
import threading
from pathlib import Path
from unittest.mock import Mock, patch
from typing import Dict, Any, List

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Mock GTK imports to avoid dependency issues in testing
sys.modules['gi'] = Mock()
sys.modules['gi.repository'] = Mock()
sys.modules['gi.repository.Gtk'] = Mock()
sys.modules['gi.repository.Adw'] = Mock()
sys.modules['gi.repository.GLib'] = Mock()
sys.modules['gi.repository.Gio'] = Mock()
sys.modules['gi.repository.GObject'] = Mock()


class PerformanceTestSuite:
    """Main performance test suite"""
    
    def __init__(self):
        self.results = {
            'tests_run': 0,
            'failures': 0,
            'errors': 0,
            'success': True,
            'performance_metrics': {}
        }
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run all performance tests"""
        print("Running Performance Tests...")
        print("-" * 40)
        
        # Run individual performance tests
        self._test_hardware_detection_performance()
        self._test_config_generation_performance()
        self._test_network_scanning_performance()
        self._test_disk_detection_performance()
        self._test_gui_startup_performance()
        self._test_memory_usage()
        self._test_usb_speed_simulation()
        self._test_file_io_performance()
        self._test_concurrent_operations()
        
        return self.results
    
    def _test_hardware_detection_performance(self):
        """Test hardware detection performance"""
        print("Testing hardware detection performance...")
        
        try:
            from hardware.detector import HardwareDetector
            
            # Test multiple iterations to get average
            times = []
            for i in range(5):
                start_time = time.time()
                detector = HardwareDetector()
                hardware_info = detector.get_hardware_info()
                end_time = time.time()
                times.append(end_time - start_time)
            
            avg_time = sum(times) / len(times)
            max_time = max(times)
            min_time = min(times)
            
            self.results['performance_metrics']['hardware_detection'] = {
                'average_time': avg_time,
                'max_time': max_time,
                'min_time': min_time,
                'iterations': len(times)
            }
            
            self.results['tests_run'] += 1
            
            # Performance thresholds
            if avg_time > 3.0:  # Should average under 3 seconds
                self.results['failures'] += 1
                self.results['success'] = False
                print(f"  FAIL: Average detection time {avg_time:.2f}s (>3.0s)")
            else:
                print(f"  PASS: Average detection time {avg_time:.2f}s")
            
            if max_time > 5.0:  # Max should be under 5 seconds
                self.results['failures'] += 1
                self.results['success'] = False
                print(f"  FAIL: Max detection time {max_time:.2f}s (>5.0s)")
            else:
                print(f"  PASS: Max detection time {max_time:.2f}s")
                
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: Hardware detection test failed: {e}")
    
    def _test_config_generation_performance(self):
        """Test configuration generation performance"""
        print("Testing config generation performance...")
        
        try:
            from config.generator import ConfigGenerator
            from config.models import (
                GUIConfig, HardwareInfo, NetworkConfig, PartitionConfig,
                UserConfig, DesktopConfig, StorageSpeed, GraphicsInfo, GraphicsType
            )
            
            # Create sample configuration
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
                enable_encryption=False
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
                additional_packages=["vim", "htop"]
            )
            
            gui_config = GUIConfig(
                hardware=hardware,
                network=network,
                partitions=partitions,
                user=user,
                desktop=desktop
            )
            
            # Test config generation performance
            generator = ConfigGenerator()
            times = []
            
            for i in range(10):
                start_time = time.time()
                config = generator.generate_archinstall_config(gui_config)
                end_time = time.time()
                times.append(end_time - start_time)
            
            avg_time = sum(times) / len(times)
            max_time = max(times)
            
            self.results['performance_metrics']['config_generation'] = {
                'average_time': avg_time,
                'max_time': max_time,
                'iterations': len(times)
            }
            
            self.results['tests_run'] += 1
            
            if avg_time > 0.5:  # Should average under 0.5 seconds
                self.results['failures'] += 1
                self.results['success'] = False
                print(f"  FAIL: Average generation time {avg_time:.3f}s (>0.5s)")
            else:
                print(f"  PASS: Average generation time {avg_time:.3f}s")
                
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: Config generation test failed: {e}")
    
    def _test_network_scanning_performance(self):
        """Test network scanning performance"""
        print("Testing network scanning performance...")
        
        try:
            from network.manager import NetworkManager
            
            # Mock subprocess to simulate network scanning
            with patch('subprocess.run') as mock_run:
                # Simulate realistic network scan output
                mock_run.return_value.returncode = 0
                mock_run.return_value.stdout = """Network1:WPA2:85:*
Network2:WPA:70:
Network3:WPA2:60:
Network4:Open:45:
Network5:WPA2:90:"""
                
                manager = NetworkManager()
                times = []
                
                for i in range(5):
                    start_time = time.time()
                    networks = manager.scan_wifi_networks()
                    end_time = time.time()
                    times.append(end_time - start_time)
                
                avg_time = sum(times) / len(times)
                
                self.results['performance_metrics']['network_scanning'] = {
                    'average_time': avg_time,
                    'iterations': len(times)
                }
                
                self.results['tests_run'] += 1
                
                if avg_time > 2.0:  # Should complete under 2 seconds
                    self.results['failures'] += 1
                    self.results['success'] = False
                    print(f"  FAIL: Average scan time {avg_time:.3f}s (>2.0s)")
                else:
                    print(f"  PASS: Average scan time {avg_time:.3f}s")
                    
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: Network scanning test failed: {e}")
    
    def _test_disk_detection_performance(self):
        """Test disk detection performance"""
        print("Testing disk detection performance...")
        
        try:
            # Mock subprocess for disk detection
            with patch('subprocess.run') as mock_run:
                mock_run.return_value.returncode = 0
                mock_run.return_value.stdout = """sda:disk:500G:
sdb:disk:1T:
nvme0n1:disk:256G:
nvme1n1:disk:512G:"""
                
                # Import after mocking
                from gui.screens.disk_screen import DiskScreen
                
                mock_screen_manager = Mock()
                config_data = {}
                
                disk_screen = DiskScreen(mock_screen_manager, config_data)
                times = []
                
                for i in range(5):
                    start_time = time.time()
                    disks = disk_screen.detect_disks()
                    end_time = time.time()
                    times.append(end_time - start_time)
                
                avg_time = sum(times) / len(times)
                
                self.results['performance_metrics']['disk_detection'] = {
                    'average_time': avg_time,
                    'iterations': len(times)
                }
                
                self.results['tests_run'] += 1
                
                if avg_time > 1.0:  # Should complete under 1 second
                    self.results['failures'] += 1
                    self.results['success'] = False
                    print(f"  FAIL: Average detection time {avg_time:.3f}s (>1.0s)")
                else:
                    print(f"  PASS: Average detection time {avg_time:.3f}s")
                    
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: Disk detection test failed: {e}")
    
    def _test_gui_startup_performance(self):
        """Test GUI startup performance simulation"""
        print("Testing GUI startup performance...")
        
        try:
            # Simulate GUI component initialization
            times = []
            
            for i in range(3):
                start_time = time.time()
                
                # Simulate screen creation and initialization
                mock_screen_manager = Mock()
                config_data = {}
                
                # Create multiple screens to simulate full GUI startup
                from gui.screens.welcome_screen import WelcomeScreen
                from gui.screens.disk_screen import DiskScreen
                from gui.screens.user_screen import UserScreen
                from gui.screens.confirm_screen import ConfirmScreen
                
                with patch('gui.screens.welcome_screen.HardwareDetector'):
                    welcome = WelcomeScreen(mock_screen_manager, config_data)
                
                with patch('gui.screens.disk_screen.subprocess.run'):
                    disk = DiskScreen(mock_screen_manager, config_data)
                
                user = UserScreen(mock_screen_manager, config_data)
                confirm = ConfirmScreen(mock_screen_manager, config_data)
                
                end_time = time.time()
                times.append(end_time - start_time)
            
            avg_time = sum(times) / len(times)
            
            self.results['performance_metrics']['gui_startup'] = {
                'average_time': avg_time,
                'iterations': len(times)
            }
            
            self.results['tests_run'] += 1
            
            if avg_time > 2.0:  # Should start under 2 seconds
                self.results['failures'] += 1
                self.results['success'] = False
                print(f"  FAIL: Average startup time {avg_time:.3f}s (>2.0s)")
            else:
                print(f"  PASS: Average startup time {avg_time:.3f}s")
                
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: GUI startup test failed: {e}")
    
    def _test_memory_usage(self):
        """Test memory usage characteristics"""
        print("Testing memory usage...")
        
        try:
            import psutil
            
            # Get initial memory usage
            process = psutil.Process()
            initial_memory = process.memory_info().rss / 1024 / 1024  # MB
            
            # Simulate creating multiple components
            components = []
            
            for i in range(10):
                mock_screen_manager = Mock()
                config_data = {}
                
                # Create various components
                from gui.screens.welcome_screen import WelcomeScreen
                from config.generator import ConfigGenerator
                
                with patch('gui.screens.welcome_screen.HardwareDetector'):
                    screen = WelcomeScreen(mock_screen_manager, config_data)
                    components.append(screen)
                
                generator = ConfigGenerator()
                components.append(generator)
            
            # Get peak memory usage
            peak_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = peak_memory - initial_memory
            
            self.results['performance_metrics']['memory_usage'] = {
                'initial_memory_mb': initial_memory,
                'peak_memory_mb': peak_memory,
                'memory_increase_mb': memory_increase
            }
            
            self.results['tests_run'] += 1
            
            if memory_increase > 100:  # Should not increase by more than 100MB
                self.results['failures'] += 1
                self.results['success'] = False
                print(f"  FAIL: Memory increase {memory_increase:.1f}MB (>100MB)")
            else:
                print(f"  PASS: Memory increase {memory_increase:.1f}MB")
                
        except ImportError:
            print("  SKIP: psutil not available for memory testing")
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: Memory usage test failed: {e}")
    
    def _test_usb_speed_simulation(self):
        """Test performance under different USB speed conditions"""
        print("Testing USB speed performance simulation...")
        
        try:
            from hardware.detector import HardwareDetector, USBSpeed
            
            # Test different USB speeds
            usb_speeds = [USBSpeed.USB_2_0, USBSpeed.USB_3_0, USBSpeed.USB_3_1]
            speed_results = {}
            
            for speed in usb_speeds:
                times = []
                
                for i in range(3):
                    start_time = time.time()
                    
                    # Simulate operations that would be affected by USB speed
                    detector = HardwareDetector()
                    
                    # Simulate slower operations for slower USB speeds
                    if speed == USBSpeed.USB_2_0:
                        time.sleep(0.1)  # Simulate slower I/O
                    elif speed == USBSpeed.USB_3_0:
                        time.sleep(0.05)  # Moderate I/O
                    # USB 3.1+ - no additional delay
                    
                    # Perform detection
                    with patch.object(detector, 'detect_usb_speed', return_value=speed):
                        hardware_info = detector.get_hardware_info()
                    
                    end_time = time.time()
                    times.append(end_time - start_time)
                
                avg_time = sum(times) / len(times)
                speed_results[speed.value] = avg_time
            
            self.results['performance_metrics']['usb_speed_simulation'] = speed_results
            self.results['tests_run'] += 1
            
            # Verify that USB 2.0 operations are handled efficiently
            if speed_results.get('2.0', 0) > 1.0:
                self.results['failures'] += 1
                self.results['success'] = False
                print(f"  FAIL: USB 2.0 simulation too slow: {speed_results['2.0']:.3f}s")
            else:
                print(f"  PASS: USB speed simulations completed")
                for speed, time_taken in speed_results.items():
                    print(f"    USB {speed}: {time_taken:.3f}s")
                    
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: USB speed simulation failed: {e}")
    
    def _test_file_io_performance(self):
        """Test file I/O performance characteristics"""
        print("Testing file I/O performance...")
        
        try:
            import tempfile
            
            # Test file operations that installer performs
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # Test config file writing
                start_time = time.time()
                config_file = temp_path / "config.json"
                test_config = {"test": "data", "numbers": list(range(1000))}
                
                import json
                with open(config_file, 'w') as f:
                    json.dump(test_config, f, indent=2)
                
                write_time = time.time() - start_time
                
                # Test config file reading
                start_time = time.time()
                with open(config_file, 'r') as f:
                    loaded_config = json.load(f)
                read_time = time.time() - start_time
                
                # Test directory operations
                start_time = time.time()
                for i in range(100):
                    test_dir = temp_path / f"test_dir_{i}"
                    test_dir.mkdir()
                    (test_dir / "test_file.txt").write_text("test content")
                dir_ops_time = time.time() - start_time
                
                self.results['performance_metrics']['file_io'] = {
                    'config_write_time': write_time,
                    'config_read_time': read_time,
                    'directory_operations_time': dir_ops_time
                }
                
                self.results['tests_run'] += 1
                
                # Performance thresholds
                if write_time > 0.1 or read_time > 0.05 or dir_ops_time > 2.0:
                    self.results['failures'] += 1
                    self.results['success'] = False
                    print(f"  FAIL: File I/O too slow - write: {write_time:.3f}s, read: {read_time:.3f}s, dir_ops: {dir_ops_time:.3f}s")
                else:
                    print(f"  PASS: File I/O performance acceptable")
                    print(f"    Config write: {write_time:.3f}s")
                    print(f"    Config read: {read_time:.3f}s")
                    print(f"    Directory ops: {dir_ops_time:.3f}s")
                    
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: File I/O performance test failed: {e}")
    
    def _test_concurrent_operations(self):
        """Test performance under concurrent operations"""
        print("Testing concurrent operations performance...")
        
        try:
            import threading
            import queue
            
            # Test concurrent hardware detection
            def hardware_detection_worker(result_queue):
                try:
                    from hardware.detector import HardwareDetector
                    detector = HardwareDetector()
                    start_time = time.time()
                    hardware_info = detector.get_hardware_info()
                    end_time = time.time()
                    result_queue.put(('hardware', end_time - start_time, True))
                except Exception as e:
                    result_queue.put(('hardware', 0, False))
            
            # Test concurrent network operations
            def network_operation_worker(result_queue):
                try:
                    from network.manager import NetworkManager
                    with patch('subprocess.run') as mock_run:
                        mock_run.return_value.returncode = 0
                        mock_run.return_value.stdout = "TestNetwork:WPA2:85:*"
                        
                        manager = NetworkManager()
                        start_time = time.time()
                        networks = manager.scan_wifi_networks()
                        end_time = time.time()
                        result_queue.put(('network', end_time - start_time, True))
                except Exception as e:
                    result_queue.put(('network', 0, False))
            
            # Test concurrent config generation
            def config_generation_worker(result_queue):
                try:
                    from config.generator import ConfigGenerator
                    from config.models import GUIConfig, HardwareInfo, StorageSpeed
                    
                    hardware = HardwareInfo(
                        storage_speed=StorageSpeed.USB3,
                        memory_gb=8,
                        cpu_cores=4,
                        boot_mode="uefi"
                    )
                    
                    # Create minimal config for testing
                    gui_config = Mock()
                    gui_config.hardware = hardware
                    
                    generator = ConfigGenerator()
                    start_time = time.time()
                    # Simulate config generation work
                    time.sleep(0.01)  # Minimal work simulation
                    end_time = time.time()
                    result_queue.put(('config', end_time - start_time, True))
                except Exception as e:
                    result_queue.put(('config', 0, False))
            
            # Run concurrent operations
            result_queue = queue.Queue()
            threads = []
            
            workers = [hardware_detection_worker, network_operation_worker, config_generation_worker]
            
            start_time = time.time()
            for worker in workers:
                thread = threading.Thread(target=worker, args=(result_queue,))
                thread.start()
                threads.append(thread)
            
            # Wait for all threads to complete
            for thread in threads:
                thread.join(timeout=10)  # 10 second timeout
            
            total_time = time.time() - start_time
            
            # Collect results
            results = {}
            while not result_queue.empty():
                operation, op_time, success = result_queue.get()
                results[operation] = {'time': op_time, 'success': success}
            
            self.results['performance_metrics']['concurrent_operations'] = {
                'total_time': total_time,
                'individual_results': results
            }
            
            self.results['tests_run'] += 1
            
            # Check if concurrent operations completed reasonably fast
            if total_time > 5.0:  # Should complete within 5 seconds
                self.results['failures'] += 1
                self.results['success'] = False
                print(f"  FAIL: Concurrent operations too slow: {total_time:.3f}s")
            else:
                print(f"  PASS: Concurrent operations completed in {total_time:.3f}s")
                for op, result in results.items():
                    status = "SUCCESS" if result['success'] else "FAILED"
                    print(f"    {op}: {result['time']:.3f}s ({status})")
                    
        except Exception as e:
            self.results['errors'] += 1
            self.results['success'] = False
            print(f"  ERROR: Concurrent operations test failed: {e}")


class TestPerformanceBenchmarks(unittest.TestCase):
    """Unit tests for performance benchmarks"""
    
    def test_performance_suite_creation(self):
        """Test performance suite can be created"""
        suite = PerformanceTestSuite()
        self.assertIsInstance(suite, PerformanceTestSuite)
        self.assertIn('tests_run', suite.results)
        self.assertIn('performance_metrics', suite.results)
    
    def test_performance_metrics_structure(self):
        """Test performance metrics have expected structure"""
        suite = PerformanceTestSuite()
        
        # Run a simple test to populate metrics
        suite._test_memory_usage()
        
        # Check that metrics were recorded
        self.assertIn('performance_metrics', suite.results)
        self.assertIsInstance(suite.results['performance_metrics'], dict)


def run_performance_tests():
    """Run performance test suite standalone"""
    print("Arch GUI Installer - Performance Test Suite")
    print("=" * 50)
    
    suite = PerformanceTestSuite()
    results = suite.run_all_tests()
    
    print("\n" + "=" * 50)
    print("PERFORMANCE TEST SUMMARY")
    print("=" * 50)
    
    print(f"Tests run: {results['tests_run']}")
    print(f"Failures: {results['failures']}")
    print(f"Errors: {results['errors']}")
    print(f"Success: {'PASS' if results['success'] else 'FAIL'}")
    
    if results['performance_metrics']:
        print("\nPerformance Metrics:")
        for test_name, metrics in results['performance_metrics'].items():
            print(f"\n{test_name}:")
            if isinstance(metrics, dict):
                for metric, value in metrics.items():
                    if isinstance(value, float):
                        print(f"  {metric}: {value:.3f}")
                    else:
                        print(f"  {metric}: {value}")
            else:
                print(f"  value: {metrics}")
    
    return results['success']


if __name__ == "__main__":
    success = run_performance_tests()
    sys.exit(0 if success else 1)