# Arch GUI Installer - Testing Guide

This document describes the comprehensive test suite for the Arch GUI Installer project.

## Test Categories

### 1. Unit Tests
Tests individual Python modules and functions in isolation.

**Coverage:**
- Hardware detection module (`hardware/detector.py`)
- Network management module (`network/manager.py`)
- Configuration generation (`config/generator.py`)
- GUI screen components (`gui/screens/*.py`)
- Error handling system (`error_handling/*.py`)
- Data models and validation

**Run unit tests:**
```bash
make test-unit
# or
python3 test_runner.py --unit
```

### 2. Integration Tests
Tests complete workflows and component interactions.

**Coverage:**
- End-to-end GUI workflow simulation
- Archinstall configuration integration
- Network → Hardware → Disk → User → Confirm → Install flow
- Error handling across components
- Configuration persistence between screens

**Run integration tests:**
```bash
make test-integration
# or
python3 test_runner.py --integration
```

### 3. Performance Tests
Tests performance characteristics for different system configurations.

**Coverage:**
- Hardware detection performance
- Configuration generation speed
- Network scanning performance
- GUI startup time simulation
- Memory usage characteristics
- USB speed performance simulation (USB 2.0, 3.0, 3.1+)

**Run performance tests:**
```bash
make test-performance
# or
python3 test_runner.py --performance
```

### 4. ISO Build and Boot Tests
Automated testing of ISO building and virtual machine boot testing.

**Coverage:**
- Automated ISO building with mkarchiso
- Boot testing in QEMU virtual machines
- Boot time measurement
- ISO size validation
- Dependency checking

**Run ISO automation tests:**
```bash
make test-iso-automation
# or
python3 test_runner.py --iso
```

**Requirements:**
- `mkarchiso` (archiso package)
- `qemu-system-x86_64` (qemu package)
- KVM support (optional, improves performance)

## Running Tests

### Quick Start
```bash
# Run all tests except ISO automation
make test-comprehensive

# Run specific test category
make test-unit
make test-integration
make test-performance

# Run with ISO build and boot testing (requires archiso and qemu)
make test-iso-automation
```

### Comprehensive Test Suite
```bash
# Run everything including ISO tests
python3 test_runner.py

# Run everything except ISO tests (default)
python3 test_runner.py --skip-iso

# Verbose output
python3 test_runner.py --verbose
```

### Individual Test Files
```bash
# Run specific test modules
cd src
python3 -m unittest hardware.test_detector
python3 -m unittest network.test_manager
python3 -m unittest config.test_generator
python3 -m unittest gui.test_screens

# Run with verbose output
python3 -m unittest -v test_end_to_end_workflow
```

## Test Structure

```
arch-gui-installer/
├── test_runner.py              # Main test runner
├── TESTING.md                  # This file
└── src/
    ├── test_suite.py           # Test suite coordinator
    ├── test_end_to_end_workflow.py    # E2E integration tests
    ├── test_gui_integration.py        # GUI workflow integration
    ├── test_performance.py            # Performance benchmarks
    ├── test_iso_automation.py         # ISO build/boot automation
    ├── hardware/
    │   └── test_detector.py           # Hardware detection tests
    ├── network/
    │   └── test_manager.py            # Network management tests
    ├── config/
    │   ├── test_generator.py          # Config generation tests
    │   ├── test_post_install.py       # Post-install tests
    │   └── test_post_install_integration.py
    ├── gui/
    │   └── test_screens.py            # GUI screen tests
    └── error_handling/
        ├── test_error_handling.py     # Error handling tests
        └── integration_test.py        # Error handling integration
```

## Performance Benchmarks

The performance tests establish benchmarks for different system configurations:

### Hardware Detection
- **Target:** < 3 seconds average, < 5 seconds maximum
- **USB 2.0 systems:** Should complete efficiently despite slower I/O
- **USB 3.0+ systems:** Should leverage faster speeds

### Configuration Generation
- **Target:** < 0.5 seconds average
- **Validates:** archinstall config.json generation speed
- **Tests:** Various configuration combinations

### Network Operations
- **WiFi scanning:** < 2 seconds
- **Connection establishment:** < 30 seconds
- **Internet validation:** < 15 seconds

### GUI Performance
- **Startup time:** < 2 seconds for all screens
- **Memory usage:** < 100MB increase during operation
- **Screen transitions:** < 2 seconds on USB 2.0 drives

## USB Speed Testing

The test suite simulates different USB drive speeds to ensure optimal performance:

### USB 2.0 (480 Mbps)
- Uses lightweight sway compositor
- Optimized for minimal I/O operations
- Cached operations where possible

### USB 3.0+ (5+ Gbps)
- Can use full Hyprland if desired
- Faster file operations
- Enhanced visual experience

## Continuous Integration

### Pre-commit Testing
```bash
# Quick validation before commits
make test-unit
make validate-quick
```

### Full Testing Pipeline
```bash
# Complete test cycle
make test-comprehensive
make validate
make build  # If ISO tests pass
```

## Test Dependencies

### Required for Basic Tests
- Python 3.8+
- unittest (built-in)
- pathlib (built-in)
- subprocess (built-in)

### Required for Full Testing
- `archiso` package (for ISO building)
- `qemu-system-x86_64` (for boot testing)
- `psutil` (for memory testing, optional)

### Installation
```bash
# Arch Linux
sudo pacman -S archiso qemu-system-x86_64 python-psutil

# Development setup
make setup
```

## Troubleshooting

### Common Issues

**Import Errors:**
```bash
# Ensure src directory is in Python path
export PYTHONPATH="$PWD/src:$PYTHONPATH"
cd src && python3 -m unittest discover
```

**GTK Import Errors:**
- Tests mock GTK dependencies automatically
- No need to install GTK for testing

**Permission Errors (ISO tests):**
- ISO building requires sudo privileges
- Boot testing requires access to `/dev/kvm` (optional)

**QEMU Not Found:**
```bash
# Install QEMU
sudo pacman -S qemu-system-x86_64

# Check installation
qemu-system-x86_64 --version
```

### Performance Issues

**Slow Tests:**
- Use `--skip-iso` to skip time-consuming ISO tests
- Run unit tests only for quick feedback
- Use KVM acceleration if available

**Memory Issues:**
- Performance tests monitor memory usage
- Large test suites may require 4GB+ RAM

## Test Reports

Test runs generate comprehensive reports including:

- Test execution summary
- Performance metrics
- Error details and stack traces
- Build and boot timing
- ISO size and validation results

Example output:
```
COMPREHENSIVE TEST REPORT
================================================================================
Test Category        Tests    Failures   Errors   Status  
--------------------------------------------------------------------------------
Unit Tests           45       0          0        PASS    
Integration Tests    12       0          0        PASS    
Performance Tests    8        0          0        PASS    
ISO Tests           2        0          0        PASS    
--------------------------------------------------------------------------------
TOTAL               67       0          0        PASS    

Execution time: 125.34 seconds

PERFORMANCE METRICS:
  hardware_detection:
    average_time: 1.234s
    max_time: 2.100s
  config_generation:
    average_time: 0.156s
  gui_startup:
    average_time: 0.890s
```

## Contributing

When adding new features:

1. **Write unit tests** for new modules/functions
2. **Add integration tests** for workflow changes
3. **Update performance tests** if adding resource-intensive operations
4. **Run full test suite** before submitting PRs

### Test Guidelines

- Use descriptive test names
- Test both success and failure cases
- Mock external dependencies (subprocess, file I/O)
- Include performance considerations
- Document test requirements and setup