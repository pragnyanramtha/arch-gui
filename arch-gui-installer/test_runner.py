#!/usr/bin/env python3
"""
Comprehensive test runner for the Arch GUI Installer project.

This script runs all test categories:
- Unit tests for all Python modules
- Integration tests for GUI workflow and archinstall integration  
- Performance tests for different USB drive speeds
- Automated ISO build and boot testing (optional)
"""

import sys
import os
import argparse
import time
from pathlib import Path
from typing import Dict, Any, List

# Add src directory to path
project_root = Path(__file__).parent
src_dir = project_root / "src"
sys.path.insert(0, str(src_dir))


def run_unit_tests(verbose: bool = False) -> Dict[str, Any]:
    """Run all unit tests"""
    print("=" * 60)
    print("RUNNING UNIT TESTS")
    print("=" * 60)
    
    try:
        from test_suite import TestSuiteRunner
        runner = TestSuiteRunner()
        return runner.run_unit_tests()
    except ImportError as e:
        print(f"Error importing test suite: {e}")
        return {'success': False, 'tests_run': 0, 'failures': 1, 'errors': 0}


def run_integration_tests(verbose: bool = False) -> Dict[str, Any]:
    """Run integration tests"""
    print("\n" + "=" * 60)
    print("RUNNING INTEGRATION TESTS")
    print("=" * 60)
    
    results = {'tests_run': 0, 'failures': 0, 'errors': 0, 'success': True}
    
    # GUI workflow integration tests
    try:
        from test_gui_integration import run_gui_integration_tests
        gui_success = run_gui_integration_tests()
        results['tests_run'] += 1
        if not gui_success:
            results['failures'] += 1
            results['success'] = False
    except Exception as e:
        print(f"GUI integration test error: {e}")
        results['errors'] += 1
        results['success'] = False
    
    # End-to-end workflow tests
    try:
        from test_end_to_end_workflow import run_integration_test
        e2e_success = run_integration_test()
        results['tests_run'] += 1
        if not e2e_success:
            results['failures'] += 1
            results['success'] = False
    except Exception as e:
        print(f"End-to-end test error: {e}")
        results['errors'] += 1
        results['success'] = False
    
    # Error handling integration tests
    try:
        from error_handling.integration_test import run_integration_tests as run_error_tests
        error_success = run_error_tests()
        results['tests_run'] += 1
        if not error_success:
            results['failures'] += 1
            results['success'] = False
    except Exception as e:
        print(f"Error handling integration test error: {e}")
        results['errors'] += 1
        results['success'] = False
    
    return results


def run_performance_tests(verbose: bool = False) -> Dict[str, Any]:
    """Run performance tests"""
    print("\n" + "=" * 60)
    print("RUNNING PERFORMANCE TESTS")
    print("=" * 60)
    
    try:
        from test_performance import run_performance_tests
        success = run_performance_tests()
        return {
            'tests_run': 1,
            'failures': 0 if success else 1,
            'errors': 0,
            'success': success
        }
    except Exception as e:
        print(f"Performance test error: {e}")
        return {'tests_run': 0, 'failures': 0, 'errors': 1, 'success': False}


def run_iso_tests(verbose: bool = False) -> Dict[str, Any]:
    """Run ISO build and boot tests"""
    print("\n" + "=" * 60)
    print("RUNNING ISO BUILD AND BOOT TESTS")
    print("=" * 60)
    
    try:
        from test_iso_automation import run_iso_automation_tests
        # Add flag to enable full ISO testing
        sys.argv.append('--run-iso-tests')
        success = run_iso_automation_tests()
        return {
            'tests_run': 1,
            'failures': 0 if success else 1,
            'errors': 0,
            'success': success
        }
    except Exception as e:
        print(f"ISO test error: {e}")
        return {'tests_run': 0, 'failures': 0, 'errors': 1, 'success': False}


def generate_test_report(results: Dict[str, Dict[str, Any]], total_time: float):
    """Generate comprehensive test report"""
    print("\n" + "=" * 80)
    print("COMPREHENSIVE TEST REPORT")
    print("=" * 80)
    
    # Summary table
    print(f"{'Test Category':<20} {'Tests':<8} {'Failures':<10} {'Errors':<8} {'Status':<8}")
    print("-" * 80)
    
    total_tests = 0
    total_failures = 0
    total_errors = 0
    overall_success = True
    
    for category, result in results.items():
        tests = result.get('tests_run', 0)
        failures = result.get('failures', 0)
        errors = result.get('errors', 0)
        success = result.get('success', False)
        
        total_tests += tests
        total_failures += failures
        total_errors += errors
        
        if not success:
            overall_success = False
        
        status = "PASS" if success else "FAIL"
        print(f"{category:<20} {tests:<8} {failures:<10} {errors:<8} {status:<8}")
    
    print("-" * 80)
    print(f"{'TOTAL':<20} {total_tests:<8} {total_failures:<10} {total_errors:<8} "
          f"{'PASS' if overall_success else 'FAIL':<8}")
    
    print(f"\nExecution time: {total_time:.2f} seconds")
    
    # Detailed results
    if total_failures > 0 or total_errors > 0:
        print("\nDETAILED RESULTS:")
        for category, result in results.items():
            if not result.get('success', True):
                print(f"\n{category.upper()} ISSUES:")
                
                if 'details' in result:
                    details = result['details']
                    
                    if 'failures' in details and details['failures']:
                        print("  Failures:")
                        for test, traceback in details['failures']:
                            print(f"    - {test}")
                    
                    if 'errors' in details and details['errors']:
                        print("  Errors:")
                        for test, traceback in details['errors']:
                            print(f"    - {test}")
    
    # Performance metrics
    perf_results = results.get('Performance Tests', {})
    if 'performance_metrics' in perf_results:
        print("\nPERFORMANCE METRICS:")
        metrics = perf_results['performance_metrics']
        for test_name, values in metrics.items():
            print(f"  {test_name}:")
            if isinstance(values, dict):
                for metric, value in values.items():
                    if isinstance(value, float):
                        print(f"    {metric}: {value:.3f}s")
                    else:
                        print(f"    {metric}: {value}")
            else:
                print(f"    value: {values}")
    
    return overall_success


def main():
    """Main test runner"""
    parser = argparse.ArgumentParser(description="Arch GUI Installer Test Suite")
    parser.add_argument('--unit', action='store_true', help='Run only unit tests')
    parser.add_argument('--integration', action='store_true', help='Run only integration tests')
    parser.add_argument('--performance', action='store_true', help='Run only performance tests')
    parser.add_argument('--iso', action='store_true', help='Run only ISO build/boot tests')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--skip-iso', action='store_true', help='Skip ISO tests (default)')
    
    args = parser.parse_args()
    
    # Determine which tests to run
    run_all = not any([args.unit, args.integration, args.performance, args.iso])
    
    print("Arch GUI Installer - Comprehensive Test Suite")
    print("=" * 80)
    print(f"Started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    start_time = time.time()
    results = {}
    
    # Run selected test categories
    if run_all or args.unit:
        results['Unit Tests'] = run_unit_tests(args.verbose)
    
    if run_all or args.integration:
        results['Integration Tests'] = run_integration_tests(args.verbose)
    
    if run_all or args.performance:
        results['Performance Tests'] = run_performance_tests(args.verbose)
    
    if args.iso or (run_all and not args.skip_iso):
        results['ISO Tests'] = run_iso_tests(args.verbose)
    elif run_all:
        print("\n" + "=" * 60)
        print("SKIPPING ISO TESTS (use --iso to enable)")
        print("=" * 60)
    
    total_time = time.time() - start_time
    
    # Generate comprehensive report
    overall_success = generate_test_report(results, total_time)
    
    # Exit with appropriate code
    sys.exit(0 if overall_success else 1)


if __name__ == "__main__":
    main()