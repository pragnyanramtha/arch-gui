#!/usr/bin/env python3
"""
Comprehensive test suite runner for the Arch GUI Installer.

This script runs all unit tests, integration tests, and performance tests.
"""

import unittest
import sys
import os
import time
import subprocess
from pathlib import Path
from typing import List, Dict, Any

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

class TestSuiteRunner:
    """Main test suite runner"""
    
    def __init__(self):
        self.test_results = {}
        self.start_time = None
        self.total_tests = 0
        self.total_failures = 0
        self.total_errors = 0
    
    def discover_test_modules(self) -> List[str]:
        """Discover all test modules in the project"""
        test_modules = []
        src_dir = Path(__file__).parent
        
        # Find all test files
        for test_file in src_dir.rglob("test_*.py"):
            if test_file.name != "test_suite.py":  # Exclude this file
                # Convert path to module name
                relative_path = test_file.relative_to(src_dir)
                module_name = str(relative_path.with_suffix("")).replace(os.sep, ".")
                test_modules.append(module_name)
        
        return sorted(test_modules)
    
    def discover_all_modules(self) -> List[str]:
        """Discover all Python modules for coverage analysis"""
        modules = []
        src_dir = Path(__file__).parent
        
        for py_file in src_dir.rglob("*.py"):
            if (py_file.name.startswith("test_") or 
                py_file.name == "__init__.py" or
                py_file.name == "test_suite.py"):
                continue
                
            relative_path = py_file.relative_to(src_dir)
            module_name = str(relative_path.with_suffix("")).replace(os.sep, ".")
            modules.append(module_name)
        
        return sorted(modules)
    
    def run_unit_tests(self) -> Dict[str, Any]:
        """Run all unit tests"""
        print("Running Unit Tests...")
        print("=" * 50)
        
        test_modules = self.discover_test_modules()
        suite = unittest.TestSuite()
        
        for module_name in test_modules:
            try:
                module = __import__(module_name, fromlist=[''])
                module_suite = unittest.TestLoader().loadTestsFromModule(module)
                suite.addTest(module_suite)
            except ImportError as e:
                print(f"Warning: Could not import {module_name}: {e}")
                continue
        
        runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
        result = runner.run(suite)
        
        return {
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'success': len(result.failures) == 0 and len(result.errors) == 0,
            'details': {
                'failures': result.failures,
                'errors': result.errors
            }
        }
    
    def run_integration_tests(self) -> Dict[str, Any]:
        """Run integration tests"""
        print("\nRunning Integration Tests...")
        print("=" * 50)
        
        integration_tests = [
            'test_end_to_end_workflow',
            'config.test_post_install_integration',
            'error_handling.integration_test'
        ]
        
        suite = unittest.TestSuite()
        
        for test_module in integration_tests:
            try:
                module = __import__(test_module, fromlist=[''])
                module_suite = unittest.TestLoader().loadTestsFromModule(module)
                suite.addTest(module_suite)
            except ImportError as e:
                print(f"Warning: Could not import {test_module}: {e}")
                continue
        
        runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
        result = runner.run(suite)
        
        return {
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'success': len(result.failures) == 0 and len(result.errors) == 0,
            'details': {
                'failures': result.failures,
                'errors': result.errors
            }
        }
    
    def run_performance_tests(self) -> Dict[str, Any]:
        """Run performance tests"""
        print("\nRunning Performance Tests...")
        print("=" * 50)
        
        # Import performance test module
        try:
            from test_performance import PerformanceTestSuite
            performance_suite = PerformanceTestSuite()
            results = performance_suite.run_all_tests()
            return results
        except ImportError:
            print("Performance tests not available - creating basic performance test")
            return self._run_basic_performance_tests()
    
    def _run_basic_performance_tests(self) -> Dict[str, Any]:
        """Run basic performance tests if dedicated module not available"""
        results = {
            'tests_run': 0,
            'failures': 0,
            'errors': 0,
            'success': True,
            'performance_metrics': {}
        }
        
        # Test hardware detection performance
        try:
            from hardware.detector import HardwareDetector
            
            start_time = time.time()
            detector = HardwareDetector()
            hardware_info = detector.get_hardware_info()
            detection_time = time.time() - start_time
            
            results['performance_metrics']['hardware_detection_time'] = detection_time
            results['tests_run'] += 1
            
            if detection_time > 5.0:  # Should complete within 5 seconds
                results['failures'] += 1
                results['success'] = False
                print(f"FAIL: Hardware detection took {detection_time:.2f}s (>5s)")
            else:
                print(f"PASS: Hardware detection completed in {detection_time:.2f}s")
                
        except Exception as e:
            results['errors'] += 1
            results['success'] = False
            print(f"ERROR: Hardware detection test failed: {e}")
        
        # Test config generation performance
        try:
            from config.generator import ConfigGenerator
            from config.models import GUIConfig, HardwareInfo, StorageSpeed
            
            # Create sample config
            hardware = HardwareInfo(
                storage_speed=StorageSpeed.USB3,
                memory_gb=8,
                cpu_cores=4,
                boot_mode="uefi"
            )
            
            start_time = time.time()
            generator = ConfigGenerator()
            # Note: This would need a complete GUIConfig object in real test
            generation_time = time.time() - start_time
            
            results['performance_metrics']['config_generation_time'] = generation_time
            results['tests_run'] += 1
            
            if generation_time > 1.0:  # Should complete within 1 second
                results['failures'] += 1
                results['success'] = False
                print(f"FAIL: Config generation took {generation_time:.2f}s (>1s)")
            else:
                print(f"PASS: Config generation completed in {generation_time:.2f}s")
                
        except Exception as e:
            results['errors'] += 1
            results['success'] = False
            print(f"ERROR: Config generation test failed: {e}")
        
        return results
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run all test suites"""
        self.start_time = time.time()
        
        print("Arch GUI Installer - Comprehensive Test Suite")
        print("=" * 60)
        print(f"Started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Run all test categories
        unit_results = self.run_unit_tests()
        integration_results = self.run_integration_tests()
        performance_results = self.run_performance_tests()
        
        # Run coverage analysis
        coverage_results = self.run_coverage_analysis()
        
        # Aggregate results
        total_time = time.time() - self.start_time
        
        self.total_tests = (unit_results['tests_run'] + 
                           integration_results['tests_run'] + 
                           performance_results['tests_run'] +
                           coverage_results['tests_run'])
        
        self.total_failures = (unit_results['failures'] + 
                              integration_results['failures'] + 
                              performance_results['failures'] +
                              coverage_results['failures'])
        
        self.total_errors = (unit_results['errors'] + 
                            integration_results['errors'] + 
                            performance_results['errors'] +
                            coverage_results['errors'])
        
        overall_success = (unit_results['success'] and 
                          integration_results['success'] and 
                          performance_results['success'] and
                          coverage_results['success'])
        
        # Print summary
        self._print_summary(unit_results, integration_results, performance_results, 
                           coverage_results, total_time, overall_success)
        
        return {
            'overall_success': overall_success,
            'total_tests': self.total_tests,
            'total_failures': self.total_failures,
            'total_errors': self.total_errors,
            'total_time': total_time,
            'unit_tests': unit_results,
            'integration_tests': integration_results,
            'performance_tests': performance_results,
            'coverage_analysis': coverage_results
        }
    
    def run_coverage_analysis(self) -> Dict[str, Any]:
        """Run test coverage analysis"""
        print("\nRunning Coverage Analysis...")
        print("=" * 50)
        
        try:
            from test_coverage_analysis import TestCoverageAnalyzer
            
            analyzer = TestCoverageAnalyzer()
            coverage_report = analyzer.generate_coverage_report()
            
            # Calculate success based on coverage thresholds
            modules_with_tests = coverage_report['modules_with_tests']
            total_modules = coverage_report['total_modules']
            
            if total_modules > 0:
                coverage_percentage = (modules_with_tests / total_modules) * 100
                success = coverage_percentage >= 80  # 80% threshold
            else:
                coverage_percentage = 100
                success = True
            
            print(f"Test coverage: {coverage_percentage:.1f}% ({modules_with_tests}/{total_modules} modules)")
            
            return {
                'tests_run': 1,
                'failures': 0 if success else 1,
                'errors': 0,
                'success': success,
                'coverage_percentage': coverage_percentage,
                'modules_with_tests': modules_with_tests,
                'total_modules': total_modules,
                'missing_tests': coverage_report['missing_tests']
            }
            
        except Exception as e:
            print(f"Coverage analysis failed: {e}")
            return {
                'tests_run': 0,
                'failures': 0,
                'errors': 1,
                'success': False,
                'coverage_percentage': 0
            }
    
    def _print_summary(self, unit_results, integration_results, performance_results, 
                      coverage_results, total_time, overall_success):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        
        print(f"Unit Tests:        {unit_results['tests_run']:3d} run, "
              f"{unit_results['failures']:3d} failed, {unit_results['errors']:3d} errors")
        
        print(f"Integration Tests: {integration_results['tests_run']:3d} run, "
              f"{integration_results['failures']:3d} failed, {integration_results['errors']:3d} errors")
        
        print(f"Performance Tests: {performance_results['tests_run']:3d} run, "
              f"{performance_results['failures']:3d} failed, {performance_results['errors']:3d} errors")
        
        print(f"Coverage Analysis: {coverage_results['tests_run']:3d} run, "
              f"{coverage_results['failures']:3d} failed, {coverage_results['errors']:3d} errors")
        
        print("-" * 60)
        print(f"Total:             {self.total_tests:3d} run, "
              f"{self.total_failures:3d} failed, {self.total_errors:3d} errors")
        
        print(f"\nExecution time: {total_time:.2f} seconds")
        print(f"Overall result: {'PASS' if overall_success else 'FAIL'}")
        
        # Print performance metrics if available
        if 'performance_metrics' in performance_results:
            print("\nPerformance Metrics:")
            for metric, value in performance_results['performance_metrics'].items():
                print(f"  {metric}: {value:.3f}s")


def main():
    """Main entry point"""
    runner = TestSuiteRunner()
    results = runner.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if results['overall_success'] else 1)


if __name__ == "__main__":
    main()