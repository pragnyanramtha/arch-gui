#!/usr/bin/env python3
"""
Test coverage analysis for the Arch GUI Installer project.

This module analyzes test coverage across all Python modules and provides
detailed reports on which components have tests and which are missing.
"""

import unittest
import sys
import os
import importlib
from pathlib import Path
from typing import Dict, List, Set, Tuple, Any
import ast
import inspect


class TestCoverageAnalyzer:
    """Analyzes test coverage across the project"""
    
    def __init__(self, src_dir: str = None):
        """Initialize the coverage analyzer"""
        if src_dir is None:
            self.src_dir = Path(__file__).parent
        else:
            self.src_dir = Path(src_dir)
        
        self.modules = {}
        self.test_modules = {}
        self.coverage_report = {}
    
    def discover_modules(self) -> Dict[str, Path]:
        """Discover all Python modules in the project"""
        modules = {}
        
        for py_file in self.src_dir.rglob("*.py"):
            if (py_file.name.startswith("test_") or 
                py_file.name == "__init__.py" or
                py_file.name == "test_coverage_analysis.py"):
                continue
            
            # Convert path to module name
            relative_path = py_file.relative_to(self.src_dir)
            module_name = str(relative_path.with_suffix("")).replace(os.sep, ".")
            modules[module_name] = py_file
        
        return modules
    
    def discover_test_modules(self) -> Dict[str, Path]:
        """Discover all test modules in the project"""
        test_modules = {}
        
        for py_file in self.src_dir.rglob("test_*.py"):
            if py_file.name == "test_coverage_analysis.py":
                continue
            
            # Convert path to module name
            relative_path = py_file.relative_to(self.src_dir)
            module_name = str(relative_path.with_suffix("")).replace(os.sep, ".")
            test_modules[module_name] = py_file
        
        return test_modules
    
    def analyze_module_functions(self, module_path: Path) -> List[str]:
        """Analyze functions and classes in a module"""
        try:
            with open(module_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            functions = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    if not node.name.startswith('_'):  # Skip private functions
                        functions.append(f"function:{node.name}")
                elif isinstance(node, ast.ClassDef):
                    functions.append(f"class:{node.name}")
                    # Add public methods
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef) and not item.name.startswith('_'):
                            functions.append(f"method:{node.name}.{item.name}")
            
            return functions
            
        except Exception as e:
            print(f"Error analyzing {module_path}: {e}")
            return []
    
    def analyze_test_coverage(self, test_module_path: Path) -> List[str]:
        """Analyze what functions/classes are tested in a test module"""
        try:
            with open(test_module_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            tested_items = []
            
            # Look for test methods and their content
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
                    # Analyze test function content for clues about what's being tested
                    for child in ast.walk(node):
                        if isinstance(child, ast.Call):
                            if hasattr(child.func, 'attr'):
                                tested_items.append(f"method:{child.func.attr}")
                            elif hasattr(child.func, 'id'):
                                tested_items.append(f"function:{child.func.id}")
                        elif isinstance(child, ast.Name):
                            if not child.id.startswith('_') and child.id not in ['self', 'cls']:
                                tested_items.append(f"reference:{child.id}")
            
            return list(set(tested_items))  # Remove duplicates
            
        except Exception as e:
            print(f"Error analyzing test {test_module_path}: {e}")
            return []
    
    def generate_coverage_report(self) -> Dict[str, Any]:
        """Generate comprehensive coverage report"""
        self.modules = self.discover_modules()
        self.test_modules = self.discover_test_modules()
        
        report = {
            'total_modules': len(self.modules),
            'total_test_modules': len(self.test_modules),
            'modules_with_tests': 0,
            'modules_without_tests': 0,
            'detailed_coverage': {},
            'missing_tests': [],
            'test_quality': {}
        }
        
        # Analyze each module
        for module_name, module_path in self.modules.items():
            module_functions = self.analyze_module_functions(module_path)
            
            # Look for corresponding test module
            test_module_name = f"test_{module_name.split('.')[-1]}"
            test_module_path = None
            
            # Find test module (could be in same directory or parent)
            for test_name, test_path in self.test_modules.items():
                if test_module_name in test_name:
                    test_module_path = test_path
                    break
            
            if test_module_path:
                report['modules_with_tests'] += 1
                tested_items = self.analyze_test_coverage(test_module_path)
                
                coverage_info = {
                    'module_path': str(module_path),
                    'test_path': str(test_module_path),
                    'total_functions': len(module_functions),
                    'functions': module_functions,
                    'tested_items': tested_items,
                    'has_tests': True,
                    'coverage_percentage': self._calculate_coverage_percentage(module_functions, tested_items)
                }
            else:
                report['modules_without_tests'] += 1
                report['missing_tests'].append(module_name)
                
                coverage_info = {
                    'module_path': str(module_path),
                    'test_path': None,
                    'total_functions': len(module_functions),
                    'functions': module_functions,
                    'tested_items': [],
                    'has_tests': False,
                    'coverage_percentage': 0
                }
            
            report['detailed_coverage'][module_name] = coverage_info
        
        # Analyze test quality
        report['test_quality'] = self._analyze_test_quality()
        
        return report
    
    def _calculate_coverage_percentage(self, module_functions: List[str], tested_items: List[str]) -> float:
        """Calculate rough coverage percentage"""
        if not module_functions:
            return 100.0
        
        # Simple heuristic: count how many module functions have some reference in tests
        covered_count = 0
        for func in module_functions:
            func_name = func.split(':')[-1].split('.')[-1]
            for tested in tested_items:
                if func_name in tested:
                    covered_count += 1
                    break
        
        return (covered_count / len(module_functions)) * 100
    
    def _analyze_test_quality(self) -> Dict[str, Any]:
        """Analyze quality of existing tests"""
        quality_report = {
            'total_test_files': len(self.test_modules),
            'test_methods_count': 0,
            'test_files_with_setup': 0,
            'test_files_with_teardown': 0,
            'test_files_with_mocking': 0,
            'average_tests_per_file': 0
        }
        
        total_test_methods = 0
        
        for test_name, test_path in self.test_modules.items():
            try:
                with open(test_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                tree = ast.parse(content)
                
                file_test_count = 0
                has_setup = False
                has_teardown = False
                has_mocking = False
                
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        if node.name.startswith('test_'):
                            file_test_count += 1
                        elif node.name in ['setUp', 'setUpClass']:
                            has_setup = True
                        elif node.name in ['tearDown', 'tearDownClass']:
                            has_teardown = True
                    elif isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                        if 'mock' in ast.dump(node) or 'Mock' in ast.dump(node):
                            has_mocking = True
                
                total_test_methods += file_test_count
                
                if has_setup:
                    quality_report['test_files_with_setup'] += 1
                if has_teardown:
                    quality_report['test_files_with_teardown'] += 1
                if has_mocking:
                    quality_report['test_files_with_mocking'] += 1
                    
            except Exception as e:
                print(f"Error analyzing test quality for {test_path}: {e}")
        
        quality_report['test_methods_count'] = total_test_methods
        if len(self.test_modules) > 0:
            quality_report['average_tests_per_file'] = total_test_methods / len(self.test_modules)
        
        return quality_report
    
    def print_coverage_report(self, report: Dict[str, Any]):
        """Print formatted coverage report"""
        print("=" * 80)
        print("ARCH GUI INSTALLER - TEST COVERAGE ANALYSIS")
        print("=" * 80)
        
        # Summary
        print(f"\nSUMMARY:")
        print(f"Total modules: {report['total_modules']}")
        print(f"Total test modules: {report['total_test_modules']}")
        print(f"Modules with tests: {report['modules_with_tests']}")
        print(f"Modules without tests: {report['modules_without_tests']}")
        
        if report['total_modules'] > 0:
            coverage_percentage = (report['modules_with_tests'] / report['total_modules']) * 100
            print(f"Overall test coverage: {coverage_percentage:.1f}%")
        
        # Detailed coverage
        print(f"\nDETAILED COVERAGE:")
        print("-" * 80)
        
        for module_name, coverage_info in report['detailed_coverage'].items():
            status = "✓" if coverage_info['has_tests'] else "✗"
            coverage_pct = coverage_info['coverage_percentage']
            
            print(f"{status} {module_name:<40} {coverage_pct:>6.1f}% ({coverage_info['total_functions']} functions)")
            
            if coverage_info['has_tests'] and coverage_pct < 50:
                print(f"    ⚠ Low coverage - consider adding more tests")
        
        # Missing tests
        if report['missing_tests']:
            print(f"\nMODULES WITHOUT TESTS:")
            print("-" * 80)
            for module in report['missing_tests']:
                print(f"  - {module}")
        
        # Test quality
        quality = report['test_quality']
        print(f"\nTEST QUALITY ANALYSIS:")
        print("-" * 80)
        print(f"Total test files: {quality['total_test_files']}")
        print(f"Total test methods: {quality['test_methods_count']}")
        print(f"Average tests per file: {quality['average_tests_per_file']:.1f}")
        print(f"Files with setUp: {quality['test_files_with_setup']}")
        print(f"Files with tearDown: {quality['test_files_with_teardown']}")
        print(f"Files with mocking: {quality['test_files_with_mocking']}")
        
        # Recommendations
        print(f"\nRECOMMENDATIONS:")
        print("-" * 80)
        
        if report['modules_without_tests']:
            print("• Create test files for modules without tests")
        
        if quality['test_files_with_setup'] < quality['total_test_files'] * 0.5:
            print("• Consider adding setUp methods to more test files for better test isolation")
        
        if quality['test_files_with_mocking'] < quality['total_test_files'] * 0.3:
            print("• Consider using more mocking in tests to isolate units under test")
        
        if quality['average_tests_per_file'] < 5:
            print("• Consider adding more test methods to improve coverage")
        
        low_coverage_modules = [
            name for name, info in report['detailed_coverage'].items()
            if info['has_tests'] and info['coverage_percentage'] < 50
        ]
        
        if low_coverage_modules:
            print("• Improve test coverage for modules with low coverage percentages")
    
    def generate_test_template(self, module_name: str) -> str:
        """Generate a test template for a module without tests"""
        module_info = self.coverage_report.get(module_name)
        if not module_info:
            return ""
        
        template = f'''#!/usr/bin/env python3
"""
Unit tests for {module_name} module.
"""

import unittest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from {module_name} import *


class Test{module_name.split('.')[-1].title()}(unittest.TestCase):
    """Test cases for {module_name} module"""
    
    def setUp(self):
        """Set up test fixtures"""
        pass
    
    def tearDown(self):
        """Clean up test fixtures"""
        pass
'''
        
        # Add test method stubs for each function
        for func in module_info['functions']:
            if func.startswith('function:'):
                func_name = func.split(':')[1]
                template += f'''
    def test_{func_name}(self):
        """Test {func_name} function"""
        # TODO: Implement test
        self.fail("Test not implemented")
'''
            elif func.startswith('class:'):
                class_name = func.split(':')[1]
                template += f'''
    def test_{class_name.lower()}_creation(self):
        """Test {class_name} class creation"""
        # TODO: Implement test
        self.fail("Test not implemented")
'''
        
        template += '''

if __name__ == '__main__':
    unittest.main()
'''
        
        return template
    
    def run_analysis(self) -> Dict[str, Any]:
        """Run complete coverage analysis"""
        print("Running test coverage analysis...")
        
        self.coverage_report = self.generate_coverage_report()
        self.print_coverage_report(self.coverage_report)
        
        return self.coverage_report


def main():
    """Main entry point for coverage analysis"""
    analyzer = TestCoverageAnalyzer()
    report = analyzer.run_analysis()
    
    # Optionally generate test templates for missing tests
    if report['missing_tests']:
        print(f"\nGenerate test templates for missing tests? (y/n): ", end="")
        try:
            response = input().lower().strip()
            if response == 'y':
                for module_name in report['missing_tests']:
                    template = analyzer.generate_test_template(module_name)
                    if template:
                        test_filename = f"test_{module_name.split('.')[-1]}.py"
                        print(f"Generated template for {test_filename}")
                        # Optionally write to file
                        # with open(test_filename, 'w') as f:
                        #     f.write(template)
        except (EOFError, KeyboardInterrupt):
            print("\nSkipping template generation.")
    
    return 0 if report['modules_without_tests'] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())