#!/bin/bash
# Integration test script for Arch GUI Installer build system
# Tests the complete build and validation workflow

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
TEST_LOG="$PROJECT_DIR/integration-test-$(date +%Y%m%d-%H%M%S).log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test results
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1" | tee -a "$TEST_LOG"
}

log_success() {
    echo -e "${GREEN}[PASS]${NC} $1" | tee -a "$TEST_LOG"
    ((TESTS_PASSED++))
}

log_error() {
    echo -e "${RED}[FAIL]${NC} $1" | tee -a "$TEST_LOG"
    ((TESTS_FAILED++))
}

log_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1" | tee -a "$TEST_LOG"
}

run_test() {
    local test_name="$1"
    local test_command="$2"
    
    ((TESTS_RUN++))
    log_info "Running test: $test_name"
    
    if eval "$test_command" >> "$TEST_LOG" 2>&1; then
        log_success "$test_name"
        return 0
    else
        log_error "$test_name"
        return 1
    fi
}

# Change to project directory
cd "$PROJECT_DIR"

log_info "Starting integration test for Arch GUI Installer build system"
log_info "Test log: $TEST_LOG"

# Test 1: Script permissions
run_test "Script permissions" "test -x scripts/build-iso.sh && test -x scripts/validate-config.sh && test -x scripts/test-iso.sh"

# Test 2: Configuration validation (quick)
run_test "Configuration validation" "./scripts/validate-config.sh --quick"

# Test 3: Project structure
run_test "Project structure" "test -d archiso && test -f archiso/profiledef.sh && test -f archiso/packages.x86_64"

# Test 4: Required files exist
run_test "Required files exist" "test -f archiso/pacman.conf && test -d archiso/airootfs"

# Test 5: Python syntax validation
if command -v python3 &> /dev/null; then
    run_test "Python syntax validation" "find src -name '*.py' -exec python3 -m py_compile {} \;"
else
    log_warning "Python3 not available, skipping syntax validation"
fi

# Test 6: Makefile targets
run_test "Makefile validation" "make help > /dev/null"

# Test 7: Build dependencies (if on Arch Linux)
if command -v pacman &> /dev/null; then
    run_test "Build dependencies check" "pacman -Qi archiso > /dev/null"
else
    log_warning "Not on Arch Linux, skipping dependency check"
fi

# Test 8: Disk space check
available_space=$(df "$PROJECT_DIR" | awk 'NR==2 {print $4}')
required_space=4194304  # 4GB in KB
if [[ $available_space -gt $required_space ]]; then
    run_test "Disk space check" "true"
else
    run_test "Disk space check" "false"
fi

# Test 9: Network connectivity (optional)
if ping -c 1 archlinux.org &> /dev/null; then
    run_test "Network connectivity" "true"
else
    log_warning "No network connectivity (may affect builds)"
fi

# Test 10: ISO structure validation (if ISO exists)
if ls out/*.iso &> /dev/null; then
    run_test "ISO structure validation" "./scripts/test-iso.sh --structure"
else
    log_info "No ISO found, skipping structure validation"
fi

# Generate test report
{
    echo "Arch GUI Installer Integration Test Report"
    echo "=========================================="
    echo "Test Date: $(date)"
    echo "Test Host: $(hostname)"
    echo ""
    echo "Test Summary:"
    echo "  Tests Run: $TESTS_RUN"
    echo "  Tests Passed: $TESTS_PASSED"
    echo "  Tests Failed: $TESTS_FAILED"
    echo "  Success Rate: $(( TESTS_PASSED * 100 / TESTS_RUN ))%"
    echo ""
    if [[ $TESTS_FAILED -eq 0 ]]; then
        echo "Status: ALL TESTS PASSED"
        echo "The build system is ready for use."
    else
        echo "Status: SOME TESTS FAILED"
        echo "Review the test log for details: $TEST_LOG"
    fi
    echo ""
    echo "System Information:"
    echo "  OS: $(cat /etc/os-release 2>/dev/null | grep PRETTY_NAME | cut -d'"' -f2 || echo "Unknown")"
    echo "  Kernel: $(uname -r)"
    echo "  Architecture: $(uname -m)"
    echo "  Available Memory: $(free -h 2>/dev/null | grep '^Mem:' | awk '{print $2}' || echo "Unknown")"
    echo "  Available Disk: $(df -h "$PROJECT_DIR" | awk 'NR==2 {print $4}')"
} > "$PROJECT_DIR/integration-test-report-$(date +%Y%m%d-%H%M%S).txt"

# Final summary
echo ""
log_info "Integration Test Summary:"
echo "  Tests Run: $TESTS_RUN"
echo "  Tests Passed: $TESTS_PASSED"
echo "  Tests Failed: $TESTS_FAILED"

if [[ $TESTS_FAILED -eq 0 ]]; then
    log_success "All integration tests passed!"
    log_info "Build system is ready for use"
    exit 0
else
    log_error "$TESTS_FAILED tests failed"
    log_info "Check test log: $TEST_LOG"
    exit 1
fi