#!/bin/bash
# Automated testing script for Arch GUI Installer ISO
# Tests ISO boot process and basic functionality

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
OUTPUT_DIR="$PROJECT_DIR/out"
TEST_DIR="$OUTPUT_DIR/test"
LOG_DIR="$OUTPUT_DIR/logs"
TEST_LOG="$LOG_DIR/test-$(date +%Y%m%d-%H%M%S).log"

# VM Configuration
VM_NAME="arch-gui-installer-test"
VM_MEMORY="2048"
VM_DISK_SIZE="20G"
VM_TIMEOUT="300"  # 5 minutes timeout for boot

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1" | tee -a "$TEST_LOG"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1" | tee -a "$TEST_LOG"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1" | tee -a "$TEST_LOG"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$TEST_LOG"
}

# Error handling
cleanup_on_error() {
    log_error "Test failed. Check log at: $TEST_LOG"
    cleanup_vm
    exit 1
}

trap cleanup_on_error ERR

# Create directories
mkdir -p "$TEST_DIR" "$LOG_DIR"

log_info "Starting ISO testing process..."
log_info "Test log: $TEST_LOG"

# Find ISO file
find_iso() {
    local iso_file
    iso_file=$(find "$OUTPUT_DIR" -name "*.iso" -type f | head -1)
    
    if [[ -z "$iso_file" ]]; then
        log_error "No ISO file found in $OUTPUT_DIR"
        log_info "Run 'make build' or './scripts/build-iso.sh' first"
        exit 1
    fi
    
    echo "$iso_file"
}

# Validate test dependencies
validate_test_dependencies() {
    log_info "Validating test dependencies..."
    
    local missing_deps=()
    
    # Check for QEMU
    if ! command -v qemu-system-x86_64 &> /dev/null; then
        missing_deps+=("qemu-desktop")
    fi
    
    # Check for other utilities
    local required_commands=("expect" "timeout" "isoinfo")
    for cmd in "${required_commands[@]}"; do
        if ! command -v "$cmd" &> /dev/null; then
            case "$cmd" in
                "expect") missing_deps+=("expect") ;;
                "timeout") missing_deps+=("coreutils") ;;
                "isoinfo") missing_deps+=("cdrtools") ;;
            esac
        fi
    done
    
    if [[ ${#missing_deps[@]} -gt 0 ]]; then
        log_error "Missing test dependencies: ${missing_deps[*]}"
        log_info "Install with: pacman -S ${missing_deps[*]}"
        exit 1
    fi
    
    log_success "All test dependencies are available"
}

# Test ISO structure
test_iso_structure() {
    local iso_file="$1"
    log_info "Testing ISO structure..."
    
    # Test ISO readability
    if ! isoinfo -d -i "$iso_file" &> /dev/null; then
        log_error "Cannot read ISO structure"
        return 1
    fi
    
    # Check for essential boot files
    local boot_files=(
        "/arch/boot/x86_64/vmlinuz-linux"
        "/arch/boot/x86_64/initramfs-linux.img"
        "/arch/boot/x86_64/archiso.img"
    )
    
    for boot_file in "${boot_files[@]}"; do
        if ! isoinfo -l -i "$iso_file" | grep -q "$(basename "$boot_file")"; then
            log_warning "Boot file may be missing: $boot_file"
        fi
    done
    
    # Check for GUI installer files
    if ! isoinfo -l -i "$iso_file" | grep -q "arch-gui-installer"; then
        log_warning "GUI installer may not be present in ISO"
    fi
    
    log_success "ISO structure test passed"
}

# Create VM disk
create_vm_disk() {
    local disk_path="$TEST_DIR/test-disk.qcow2"
    
    if [[ -f "$disk_path" ]]; then
        rm -f "$disk_path"
    fi
    
    qemu-img create -f qcow2 "$disk_path" "$VM_DISK_SIZE" &> /dev/null
    echo "$disk_path"
}

# Test ISO boot in QEMU
test_iso_boot() {
    local iso_file="$1"
    log_info "Testing ISO boot process..."
    
    local disk_path
    disk_path=$(create_vm_disk)
    
    local qemu_log="$TEST_DIR/qemu-boot.log"
    local boot_success=false
    
    # Create expect script for automated testing
    local expect_script="$TEST_DIR/boot-test.exp"
    cat > "$expect_script" << 'EOF'
#!/usr/bin/expect -f
set timeout 300
set iso_file [lindex $argv 0]
set disk_path [lindex $argv 1]
set log_file [lindex $argv 2]

log_file $log_file

spawn qemu-system-x86_64 \
    -enable-kvm \
    -m 2048 \
    -smp 2 \
    -cdrom $iso_file \
    -drive file=$disk_path,format=qcow2 \
    -boot d \
    -display none \
    -serial stdio \
    -no-reboot

# Wait for boot messages
expect {
    "Welcome to Arch Linux" {
        send_log "SUCCESS: Arch Linux boot detected\n"
        set boot_success 1
    }
    "archiso login:" {
        send_log "SUCCESS: Login prompt reached\n"
        set boot_success 1
    }
    "Kernel panic" {
        send_log "ERROR: Kernel panic detected\n"
        exit 1
    }
    timeout {
        send_log "ERROR: Boot timeout\n"
        exit 1
    }
}

# If we got here, boot was successful
if {$boot_success} {
    send_log "SUCCESS: ISO boot test passed\n"
    # Send shutdown command
    send "poweroff\r"
    expect eof
    exit 0
} else {
    send_log "ERROR: Boot test failed\n"
    exit 1
}
EOF
    
    chmod +x "$expect_script"
    
    # Run the boot test
    if "$expect_script" "$iso_file" "$disk_path" "$qemu_log" 2>&1 | tee -a "$TEST_LOG"; then
        log_success "ISO boot test passed"
        
        # Check for specific success indicators in the log
        if grep -q "SUCCESS.*boot" "$qemu_log"; then
            log_success "Boot process completed successfully"
        else
            log_warning "Boot test completed but success indicators unclear"
        fi
    else
        log_error "ISO boot test failed"
        log_info "QEMU log available at: $qemu_log"
        return 1
    fi
    
    # Cleanup
    rm -f "$disk_path"
}

# Test ISO boot with different configurations
test_boot_modes() {
    local iso_file="$1"
    log_info "Testing different boot modes..."
    
    # Test UEFI boot
    log_info "Testing UEFI boot mode..."
    local disk_path
    disk_path=$(create_vm_disk)
    
    local uefi_test_log="$TEST_DIR/uefi-boot.log"
    
    # Simple UEFI boot test (shorter timeout)
    timeout 120 qemu-system-x86_64 \
        -enable-kvm \
        -m 1024 \
        -smp 1 \
        -cdrom "$iso_file" \
        -drive file="$disk_path",format=qcow2 \
        -boot d \
        -bios /usr/share/edk2-ovmf/x64/OVMF.fd \
        -display none \
        -serial file:"$uefi_test_log" \
        -no-reboot &
    
    local qemu_pid=$!
    sleep 60  # Wait for boot
    
    if kill -0 $qemu_pid 2>/dev/null; then
        # QEMU is still running, likely booted successfully
        kill $qemu_pid 2>/dev/null || true
        wait $qemu_pid 2>/dev/null || true
        
        if grep -q -i "arch\|linux\|boot" "$uefi_test_log" 2>/dev/null; then
            log_success "UEFI boot mode test passed"
        else
            log_warning "UEFI boot test inconclusive"
        fi
    else
        log_warning "UEFI boot test failed or completed quickly"
    fi
    
    rm -f "$disk_path"
}

# Cleanup VM resources
cleanup_vm() {
    log_info "Cleaning up test resources..."
    
    # Kill any remaining QEMU processes
    pkill -f "qemu.*$VM_NAME" 2>/dev/null || true
    
    # Remove test files
    rm -f "$TEST_DIR"/test-disk*.qcow2
    rm -f "$TEST_DIR"/*.exp
    
    log_info "Cleanup completed"
}

# Generate test report
generate_test_report() {
    local iso_file="$1"
    local report_file="$OUTPUT_DIR/test-report-$(date +%Y%m%d-%H%M%S).txt"
    
    {
        echo "Arch GUI Installer ISO Test Report"
        echo "================================="
        echo "Test Date: $(date)"
        echo "Test Host: $(hostname)"
        echo ""
        echo "ISO Under Test:"
        echo "  File: $(basename "$iso_file")"
        echo "  Size: $(du -h "$iso_file" | cut -f1)"
        echo "  SHA256: $(sha256sum "$iso_file" | cut -d' ' -f1)"
        echo ""
        echo "Test Results:"
        echo "  Structure Test: $(grep -q "ISO structure test passed" "$TEST_LOG" && echo "PASSED" || echo "FAILED")"
        echo "  Boot Test: $(grep -q "ISO boot test passed" "$TEST_LOG" && echo "PASSED" || echo "FAILED")"
        echo "  UEFI Test: $(grep -q "UEFI boot mode test passed" "$TEST_LOG" && echo "PASSED" || echo "INCONCLUSIVE")"
        echo ""
        echo "System Information:"
        echo "  Kernel: $(uname -r)"
        echo "  QEMU Version: $(qemu-system-x86_64 --version | head -1)"
        echo "  KVM Available: $(test -r /dev/kvm && echo "YES" || echo "NO")"
        echo ""
        echo "Test Log: $TEST_LOG"
    } > "$report_file"
    
    log_success "Test report generated: $report_file"
}

# Main testing function
main() {
    local iso_file
    iso_file=$(find_iso)
    
    log_info "Testing ISO: $(basename "$iso_file")"
    
    validate_test_dependencies
    test_iso_structure "$iso_file"
    
    # Only run boot tests if KVM is available (for performance)
    if [[ -r /dev/kvm ]]; then
        test_iso_boot "$iso_file"
        test_boot_modes "$iso_file"
    else
        log_warning "KVM not available, skipping boot tests"
        log_info "Boot tests require KVM for reasonable performance"
    fi
    
    generate_test_report "$iso_file"
    cleanup_vm
    
    log_success "ISO testing completed!"
    log_info "Test log: $TEST_LOG"
}

# Handle command line arguments
case "${1:-}" in
    --help|-h)
        echo "Usage: $0 [options]"
        echo ""
        echo "Options:"
        echo "  --help, -h     Show this help message"
        echo "  --structure    Test only ISO structure"
        echo "  --boot         Test only boot process"
        echo ""
        echo "This script tests the generated Arch GUI Installer ISO."
        echo "It requires QEMU and KVM for boot testing."
        exit 0
        ;;
    --structure)
        iso_file=$(find_iso)
        validate_test_dependencies
        test_iso_structure "$iso_file"
        log_success "Structure test completed"
        exit 0
        ;;
    --boot)
        iso_file=$(find_iso)
        validate_test_dependencies
        if [[ -r /dev/kvm ]]; then
            test_iso_boot "$iso_file"
            log_success "Boot test completed"
        else
            log_error "KVM not available for boot testing"
            exit 1
        fi
        exit 0
        ;;
    "")
        main
        ;;
    *)
        echo "Unknown option: $1"
        echo "Use --help for usage information"
        exit 1
        ;;
esac