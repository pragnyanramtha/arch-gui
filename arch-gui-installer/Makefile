# Makefile for Arch GUI Installer

.PHONY: help setup build clean test validate test-structure test-boot integration-test all test-unit test-integration test-performance test-comprehensive test-iso-automation optimize finalize

help:
	@echo "Arch GUI Installer Development"
	@echo ""
	@echo "Available targets:"
	@echo "  setup         - Set up development environment"
	@echo "  validate      - Validate build configuration and dependencies"
	@echo "  build         - Build the custom ISO (requires sudo)"
	@echo "  test          - Run comprehensive ISO tests"
	@echo "  test-structure- Test only ISO structure"
	@echo "  test-boot     - Test only ISO boot process"
	@echo "  integration-test - Run integration tests for build system"
	@echo "  test-unit     - Run unit tests for all Python modules"
	@echo "  test-integration - Run integration tests for GUI workflow"
	@echo "  test-performance - Run performance tests for USB speeds"
	@echo "  test-comprehensive - Run all test categories"
	@echo "  test-iso-automation - Run automated ISO build and boot tests"
	@echo "  optimize      - Optimize ISO size and performance"
	@echo "  finalize      - Run final optimization and validation"
	@echo "  clean         - Clean build artifacts"
	@echo "  all           - Validate, build, and test"
	@echo "  help          - Show this help message"
	@echo ""
	@echo "Build process:"
	@echo "  1. make validate  # Check system and configuration"
	@echo "  2. make build     # Build the ISO"
	@echo "  3. make test      # Test the generated ISO"

setup:
	@echo "Setting up development environment..."
	./scripts/setup-dev-env.sh

validate:
	@echo "Validating build configuration..."
	./scripts/validate-config.sh

build: validate
	@echo "Building ISO (requires sudo)..."
	sudo ./scripts/build-iso.sh

test:
	@echo "Running comprehensive ISO tests..."
	./scripts/test-iso.sh

test-structure:
	@echo "Testing ISO structure only..."
	./scripts/test-iso.sh --structure

test-boot:
	@echo "Testing ISO boot process only..."
	./scripts/test-iso.sh --boot

integration-test:
	@echo "Running integration tests for build system..."
	./scripts/integration-test.sh

clean:
	@echo "Cleaning build artifacts..."
	sudo rm -rf out/work
	rm -f out/*.iso out/*.sha256 out/*.md5
	rm -f out/build-report-*.txt out/test-report-*.txt out/validation-report-*.txt
	@echo "Build artifacts cleaned"

all: validate build test
	@echo "Complete build and test cycle finished!"

# Performance and optimization targets
optimize:
	@echo "Optimizing ISO size and performance..."
	./scripts/optimize-iso-size.sh

finalize: optimize
	@echo "Running final optimization and validation..."
	./scripts/finalize-optimization.sh

# Development helpers
check-archiso:
	@which mkarchiso > /dev/null || (echo "archiso not found. Run 'make setup' first." && exit 1)

validate-quick:
	@echo "Running quick validation..."
	./scripts/validate-config.sh --quick

# Utility targets
show-iso:
	@echo "Generated ISO files:"
	@ls -la out/*.iso 2>/dev/null || echo "No ISO files found. Run 'make build' first."

show-logs:
	@echo "Available log files:"
	@ls -la out/logs/ 2>/dev/null || echo "No log files found."

show-reports:
	@echo "Available reports:"
	@ls -la out/*-report-*.txt 2>/dev/null || echo "No report files found."

# Help for specific targets
help-build:
	@echo "Build target help:"
	@echo "  Builds the Arch GUI Installer ISO using archiso"
	@echo "  Requires sudo privileges"
	@echo "  Output: out/arch-gui-installer-*.iso"
	@echo ""
	@echo "Prerequisites:"
	@echo "  - Run 'make validate' first"
	@echo "  - Ensure all dependencies are installed"

# Test targets for comprehensive test suite
test-unit:
	@echo "Running unit tests..."
	python3 test_runner.py --unit

test-integration:
	@echo "Running integration tests..."
	python3 test_runner.py --integration

test-performance:
	@echo "Running performance tests..."
	python3 test_runner.py --performance

test-comprehensive:
	@echo "Running comprehensive test suite..."
	python3 test_runner.py

test-iso-automation:
	@echo "Running automated ISO build and boot tests..."
	python3 test_runner.py --iso

help-test:
	@echo "Test target help:"
	@echo "  Tests the generated ISO file"
	@echo "  Includes structure validation and boot testing"
	@echo "  Requires QEMU for boot tests"
	@echo ""
	@echo "Test types:"
	@echo "  make test-structure      # Quick structure validation"
	@echo "  make test-boot           # Boot process testing (requires KVM)"
	@echo "  make test                # Full test suite"
	@echo "  make test-unit           # Unit tests for Python modules"
	@echo "  make test-integration    # Integration tests for GUI workflow"
	@echo "  make test-performance    # Performance tests for USB speeds"
	@echo "  make test-comprehensive  # All test categories"
	@echo "  make test-iso-automation # Automated ISO build and boot tests"