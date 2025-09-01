#!/bin/bash
# Enhanced build script for Arch GUI Installer ISO
# Includes validation, dependency checks, and automated testing

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
ARCHISO_DIR="$PROJECT_DIR/archiso"
OUTPUT_DIR="$PROJECT_DIR/out"
LOG_DIR="$OUTPUT_DIR/logs"
BUILD_LOG="$LOG_DIR/build-$(date +%Y%m%d-%H%M%S).log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1" | tee -a "$BUILD_LOG"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1" | tee -a "$BUILD_LOG"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1" | tee -a "$BUILD_LOG"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$BUILD_LOG"
}

# Error handling
cleanup_on_error() {
    log_error "Build failed. Check log at: $BUILD_LOG"
    exit 1
}

trap cleanup_on_error ERR

# Create directories
mkdir -p "$OUTPUT_DIR" "$LOG_DIR"

log_info "Starting Arch GUI Installer ISO build process..."
log_info "Build log: $BUILD_LOG"

# System validation
validate_system() {
    log_info "Validating build system..."
    
    # Check if running on Arch Linux
    if ! command -v pacman &> /dev/null; then
        log_error "This script must be run on Arch Linux"
        exit 1
    fi
    
    # Check if running as root
    if [[ $EUID -ne 0 ]]; then
        log_error "This script must be run as root (use sudo)"
        exit 1
    fi
    
    # Check available disk space (need at least 4GB)
    available_space=$(df "$OUTPUT_DIR" | awk 'NR==2 {print $4}')
    required_space=4194304  # 4GB in KB
    
    if [[ $available_space -lt $required_space ]]; then
        log_error "Insufficient disk space. Need at least 4GB, have $(($available_space / 1024 / 1024))GB"
        exit 1
    fi
    
    log_success "System validation passed"
}

# Dependency validation
validate_dependencies() {
    log_info "Validating build dependencies..."
    
    local missing_deps=()
    
    # Required packages
    local required_packages=(
        "archiso"
        "arch-install-scripts"
        "squashfs-tools"
        "libisoburn"
        "dosfstools"
        "lynx"
    )
    
    for package in "${required_packages[@]}"; do
        if ! pacman -Qi "$package" &> /dev/null; then
            missing_deps+=("$package")
        fi
    done
    
    if [[ ${#missing_deps[@]} -gt 0 ]]; then
        log_error "Missing required packages: ${missing_deps[*]}"
        log_info "Install with: pacman -S ${missing_deps[*]}"
        exit 1
    fi
    
    # Check for mkarchiso command
    if ! command -v mkarchiso &> /dev/null; then
        log_error "mkarchiso command not found"
        exit 1
    fi
    
    log_success "All dependencies are installed"
}

# Configuration validation
validate_configuration() {
    log_info "Validating archiso configuration..."
    
    # Check required files
    local required_files=(
        "$ARCHISO_DIR/profiledef.sh"
        "$ARCHISO_DIR/packages.x86_64"
        "$ARCHISO_DIR/pacman.conf"
    )
    
    for file in "${required_files[@]}"; do
        if [[ ! -f "$file" ]]; then
            log_error "Required file missing: $file"
            exit 1
        fi
    done
    
    # Validate profiledef.sh syntax
    if ! bash -n "$ARCHISO_DIR/profiledef.sh"; then
        log_error "Syntax error in profiledef.sh"
        exit 1
    fi
    
    # Check if airootfs directory exists and has content
    if [[ ! -d "$ARCHISO_DIR/airootfs" ]]; then
        log_error "airootfs directory missing"
        exit 1
    fi
    
    # Validate GUI installer is present
    if [[ ! -f "$ARCHISO_DIR/airootfs/usr/local/bin/arch-gui-installer" ]]; then
        log_error "GUI installer binary missing from airootfs"
        exit 1
    fi
    
    # Check package list for critical packages
    local critical_packages=("hyprland" "sway" "gtk4" "python" "networkmanager")
    for package in "${critical_packages[@]}"; do
        if ! grep -q "^$package$" "$ARCHISO_DIR/packages.x86_64"; then
            log_warning "Critical package '$package' not found in packages.x86_64"
        fi
    done
    
    log_success "Configuration validation passed"
}

# Build process
build_iso() {
    log_info "Starting ISO build process..."
    
    # Clean previous builds
    if [[ -d "$OUTPUT_DIR/work" ]]; then
        log_info "Cleaning previous build artifacts..."
        rm -rf "$OUTPUT_DIR/work"
    fi
    
    # Remove old ISOs
    rm -f "$OUTPUT_DIR"/*.iso
    
    # Change to archiso directory
    cd "$ARCHISO_DIR"
    
    # Build the ISO with verbose output
    log_info "Running mkarchiso..."
    if mkarchiso -v -w "$OUTPUT_DIR/work" -o "$OUTPUT_DIR" . 2>&1 | tee -a "$BUILD_LOG"; then
        log_success "ISO build completed successfully!"
    else
        log_error "ISO build failed"
        exit 1
    fi
    
    # Find the generated ISO
    local iso_file
    iso_file=$(find "$OUTPUT_DIR" -name "*.iso" -type f | head -1)
    
    if [[ -n "$iso_file" ]]; then
        local iso_size
        iso_size=$(du -h "$iso_file" | cut -f1)
        log_success "Generated ISO: $(basename "$iso_file") (${iso_size})"
        
        # Calculate checksums
        log_info "Calculating checksums..."
        cd "$OUTPUT_DIR"
        sha256sum "$(basename "$iso_file")" > "$(basename "$iso_file").sha256"
        md5sum "$(basename "$iso_file")" > "$(basename "$iso_file").md5"
        
        log_success "Checksums generated"
    else
        log_error "No ISO file found after build"
        exit 1
    fi
}

# Basic ISO validation
validate_iso() {
    log_info "Validating generated ISO..."
    
    local iso_file
    iso_file=$(find "$OUTPUT_DIR" -name "*.iso" -type f | head -1)
    
    if [[ -z "$iso_file" ]]; then
        log_error "No ISO file found for validation"
        exit 1
    fi
    
    # Check if ISO is readable
    if ! file "$iso_file" | grep -q "ISO 9660"; then
        log_error "Generated file is not a valid ISO"
        exit 1
    fi
    
    # Check ISO size (should be reasonable, not too small or too large)
    local iso_size_bytes
    iso_size_bytes=$(stat -c%s "$iso_file")
    local min_size=$((500 * 1024 * 1024))  # 500MB minimum
    local max_size=$((4 * 1024 * 1024 * 1024))  # 4GB maximum
    
    if [[ $iso_size_bytes -lt $min_size ]]; then
        log_error "ISO file too small ($(($iso_size_bytes / 1024 / 1024))MB), likely incomplete"
        exit 1
    fi
    
    if [[ $iso_size_bytes -gt $max_size ]]; then
        log_warning "ISO file very large ($(($iso_size_bytes / 1024 / 1024))MB)"
    fi
    
    # Verify checksums
    cd "$OUTPUT_DIR"
    if sha256sum -c "$(basename "$iso_file").sha256" &> /dev/null; then
        log_success "SHA256 checksum verified"
    else
        log_error "SHA256 checksum verification failed"
        exit 1
    fi
    
    log_success "ISO validation passed"
}

# Generate build report
generate_report() {
    local iso_file
    iso_file=$(find "$OUTPUT_DIR" -name "*.iso" -type f | head -1)
    
    local report_file="$OUTPUT_DIR/build-report-$(date +%Y%m%d-%H%M%S).txt"
    
    {
        echo "Arch GUI Installer ISO Build Report"
        echo "=================================="
        echo "Build Date: $(date)"
        echo "Build Host: $(hostname)"
        echo "Build User: $(whoami)"
        echo ""
        echo "Generated Files:"
        ls -la "$OUTPUT_DIR"/*.iso "$OUTPUT_DIR"/*.sha256 "$OUTPUT_DIR"/*.md5 2>/dev/null || true
        echo ""
        echo "ISO Details:"
        if [[ -n "$iso_file" ]]; then
            echo "  File: $(basename "$iso_file")"
            echo "  Size: $(du -h "$iso_file" | cut -f1)"
            echo "  Type: $(file "$iso_file")"
        fi
        echo ""
        echo "System Information:"
        echo "  Kernel: $(uname -r)"
        echo "  Architecture: $(uname -m)"
        echo "  Available Memory: $(free -h | grep '^Mem:' | awk '{print $2}')"
        echo "  Available Disk: $(df -h "$OUTPUT_DIR" | awk 'NR==2 {print $4}')"
        echo ""
        echo "Build Log: $BUILD_LOG"
    } > "$report_file"
    
    log_success "Build report generated: $report_file"
}

# Main execution
main() {
    validate_system
    validate_dependencies
    validate_configuration
    build_iso
    validate_iso
    generate_report
    
    log_success "Build process completed successfully!"
    log_info "Output directory: $OUTPUT_DIR"
    log_info "Build log: $BUILD_LOG"
    
    # Display final results
    echo ""
    echo "Generated files:"
    ls -la "$OUTPUT_DIR"/*.iso "$OUTPUT_DIR"/*.sha256 "$OUTPUT_DIR"/*.md5 2>/dev/null || true
}

# Run main function
main "$@"