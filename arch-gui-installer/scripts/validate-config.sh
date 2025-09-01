#!/bin/bash
# Comprehensive configuration validation script for Arch GUI Installer
# Validates build requirements, dependencies, and configuration integrity

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
ARCHISO_DIR="$PROJECT_DIR/archiso"
SRC_DIR="$PROJECT_DIR/src"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
ERRORS=0
WARNINGS=0
CHECKS=0

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[PASS]${NC} $1"
    ((CHECKS++))
}

log_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
    ((WARNINGS++))
    ((CHECKS++))
}

log_error() {
    echo -e "${RED}[FAIL]${NC} $1"
    ((ERRORS++))
    ((CHECKS++))
}

log_info "Starting comprehensive configuration validation..."

# System requirements validation
validate_system_requirements() {
    log_info "Validating system requirements..."
    
    # Check if running on Arch Linux
    if command -v pacman &> /dev/null; then
        log_success "Running on Arch Linux"
    else
        log_error "Must be run on Arch Linux (pacman not found)"
    fi
    
    # Check available disk space
    available_space=$(df "$PROJECT_DIR" | awk 'NR==2 {print $4}')
    required_space=4194304  # 4GB in KB
    
    if [[ $available_space -gt $required_space ]]; then
        log_success "Sufficient disk space available ($(($available_space / 1024 / 1024))GB)"
    else
        log_error "Insufficient disk space. Need 4GB, have $(($available_space / 1024 / 1024))GB"
    fi
    
    # Check memory
    total_memory=$(free -m | awk 'NR==2{print $2}')
    if [[ $total_memory -gt 2048 ]]; then
        log_success "Sufficient memory available (${total_memory}MB)"
    else
        log_warning "Low memory (${total_memory}MB). Build may be slow or fail"
    fi
}

# Build dependencies validation
validate_build_dependencies() {
    log_info "Validating build dependencies..."
    
    # Required packages for building
    local required_packages=(
        "archiso"
        "arch-install-scripts"
        "squashfs-tools"
        "libisoburn"
        "dosfstools"
        "lynx"
        "git"
        "make"
    )
    
    for package in "${required_packages[@]}"; do
        if pacman -Qi "$package" &> /dev/null; then
            log_success "Package installed: $package"
        else
            log_error "Missing required package: $package"
        fi
    done
    
    # Check for optional but recommended packages
    local optional_packages=(
        "qemu-desktop"
        "expect"
        "cdrtools"
    )
    
    for package in "${optional_packages[@]}"; do
        if pacman -Qi "$package" &> /dev/null; then
            log_success "Optional package installed: $package"
        else
            log_warning "Optional package missing: $package (needed for testing)"
        fi
    done
    
    # Check for mkarchiso command
    if command -v mkarchiso &> /dev/null; then
        log_success "mkarchiso command available"
    else
        log_error "mkarchiso command not found"
    fi
}

# Project structure validation
validate_project_structure() {
    log_info "Validating project structure..."
    
    # Check main directories
    local required_dirs=(
        "$ARCHISO_DIR"
        "$SRC_DIR"
        "$PROJECT_DIR/scripts"
    )
    
    for dir in "${required_dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            log_success "Directory exists: $(basename "$dir")"
        else
            log_error "Missing directory: $dir"
        fi
    done
    
    # Check archiso files
    local archiso_files=(
        "$ARCHISO_DIR/profiledef.sh"
        "$ARCHISO_DIR/packages.x86_64"
        "$ARCHISO_DIR/pacman.conf"
    )
    
    for file in "${archiso_files[@]}"; do
        if [[ -f "$file" ]]; then
            log_success "File exists: $(basename "$file")"
        else
            log_error "Missing file: $file"
        fi
    done
    
    # Check airootfs structure
    if [[ -d "$ARCHISO_DIR/airootfs" ]]; then
        log_success "airootfs directory exists"
        
        # Check critical airootfs components
        local airootfs_components=(
            "$ARCHISO_DIR/airootfs/usr/local/bin/arch-gui-installer"
            "$ARCHISO_DIR/airootfs/usr/local/share/arch-gui-installer"
            "$ARCHISO_DIR/airootfs/etc/systemd/system/arch-gui-installer.service"
        )
        
        for component in "${airootfs_components[@]}"; do
            if [[ -e "$component" ]]; then
                log_success "Component exists: $(basename "$component")"
            else
                log_error "Missing component: $component"
            fi
        done
    else
        log_error "airootfs directory missing"
    fi
}

# Configuration file validation
validate_configuration_files() {
    log_info "Validating configuration files..."
    
    # Validate profiledef.sh
    if [[ -f "$ARCHISO_DIR/profiledef.sh" ]]; then
        if bash -n "$ARCHISO_DIR/profiledef.sh"; then
            log_success "profiledef.sh syntax is valid"
        else
            log_error "profiledef.sh has syntax errors"
        fi
        
        # Check for required variables
        local required_vars=("iso_name" "iso_label" "arch" "pacman_conf")
        for var in "${required_vars[@]}"; do
            if grep -q "^$var=" "$ARCHISO_DIR/profiledef.sh"; then
                log_success "profiledef.sh contains: $var"
            else
                log_error "profiledef.sh missing variable: $var"
            fi
        done
    fi
    
    # Validate packages.x86_64
    if [[ -f "$ARCHISO_DIR/packages.x86_64" ]]; then
        local critical_packages=(
            "base"
            "linux"
            "archinstall"
            "hyprland"
            "sway"
            "gtk4"
            "python"
            "networkmanager"
        )
        
        for package in "${critical_packages[@]}"; do
            if grep -q "^$package$" "$ARCHISO_DIR/packages.x86_64"; then
                log_success "Package list includes: $package"
            else
                log_error "Package list missing critical package: $package"
            fi
        done
        
        # Check for duplicate packages
        local duplicates
        duplicates=$(sort "$ARCHISO_DIR/packages.x86_64" | uniq -d)
        if [[ -n "$duplicates" ]]; then
            log_warning "Duplicate packages found: $duplicates"
        else
            log_success "No duplicate packages found"
        fi
    fi
    
    # Validate pacman.conf
    if [[ -f "$ARCHISO_DIR/pacman.conf" ]]; then
        if grep -q "^\[core\]" "$ARCHISO_DIR/pacman.conf"; then
            log_success "pacman.conf contains core repository"
        else
            log_error "pacman.conf missing core repository"
        fi
        
        if grep -q "^\[extra\]" "$ARCHISO_DIR/pacman.conf"; then
            log_success "pacman.conf contains extra repository"
        else
            log_error "pacman.conf missing extra repository"
        fi
    fi
}

# Source code validation
validate_source_code() {
    log_info "Validating source code..."
    
    # Check Python syntax in source files
    if [[ -d "$SRC_DIR" ]]; then
        local python_files
        python_files=$(find "$SRC_DIR" -name "*.py" -type f)
        
        if [[ -n "$python_files" ]]; then
            local syntax_errors=0
            while IFS= read -r py_file; do
                if python3 -m py_compile "$py_file" 2>/dev/null; then
                    log_success "Python syntax valid: $(basename "$py_file")"
                else
                    log_error "Python syntax error: $py_file"
                    ((syntax_errors++))
                fi
            done <<< "$python_files"
            
            if [[ $syntax_errors -eq 0 ]]; then
                log_success "All Python files have valid syntax"
            fi
        else
            log_warning "No Python files found in source directory"
        fi
    fi
    
    # Check for required Python modules
    local required_modules=(
        "gi"
        "json"
        "subprocess"
        "pathlib"
        "logging"
    )
    
    for module in "${required_modules[@]}"; do
        if python3 -c "import $module" 2>/dev/null; then
            log_success "Python module available: $module"
        else
            log_error "Python module missing: $module"
        fi
    done
}

# File permissions validation
validate_file_permissions() {
    log_info "Validating file permissions..."
    
    # Check executable files
    local executable_files=(
        "$PROJECT_DIR/scripts/build-iso.sh"
        "$PROJECT_DIR/scripts/test-iso.sh"
        "$PROJECT_DIR/scripts/validate-config.sh"
    )
    
    for file in "${executable_files[@]}"; do
        if [[ -f "$file" ]]; then
            if [[ -x "$file" ]]; then
                log_success "File is executable: $(basename "$file")"
            else
                log_warning "File not executable: $file"
                chmod +x "$file" 2>/dev/null && log_info "Fixed permissions for $file"
            fi
        fi
    done
    
    # Check airootfs permissions
    if [[ -f "$ARCHISO_DIR/airootfs/usr/local/bin/arch-gui-installer" ]]; then
        if [[ -x "$ARCHISO_DIR/airootfs/usr/local/bin/arch-gui-installer" ]]; then
            log_success "GUI installer is executable"
        else
            log_error "GUI installer is not executable"
        fi
    fi
}

# Network connectivity validation
validate_network() {
    log_info "Validating network connectivity..."
    
    # Check internet connectivity
    if ping -c 1 archlinux.org &>/dev/null; then
        log_success "Internet connectivity available"
    else
        log_warning "No internet connectivity (may affect package downloads)"
    fi
    
    # Check Arch Linux mirrors
    if curl -s --connect-timeout 5 "https://archlinux.org/mirrorlist/" &>/dev/null; then
        log_success "Arch Linux mirrors accessible"
    else
        log_warning "Cannot access Arch Linux mirrors"
    fi
}

# Generate validation report
generate_validation_report() {
    local report_file="$PROJECT_DIR/validation-report-$(date +%Y%m%d-%H%M%S).txt"
    
    {
        echo "Arch GUI Installer Configuration Validation Report"
        echo "================================================="
        echo "Validation Date: $(date)"
        echo "Validation Host: $(hostname)"
        echo ""
        echo "Summary:"
        echo "  Total Checks: $CHECKS"
        echo "  Passed: $((CHECKS - ERRORS - WARNINGS))"
        echo "  Warnings: $WARNINGS"
        echo "  Errors: $ERRORS"
        echo ""
        if [[ $ERRORS -eq 0 ]]; then
            echo "Status: READY FOR BUILD"
        else
            echo "Status: ISSUES FOUND - FIX BEFORE BUILDING"
        fi
        echo ""
        echo "System Information:"
        echo "  OS: $(cat /etc/os-release | grep PRETTY_NAME | cut -d'"' -f2)"
        echo "  Kernel: $(uname -r)"
        echo "  Architecture: $(uname -m)"
        echo "  Available Memory: $(free -h | grep '^Mem:' | awk '{print $2}')"
        echo "  Available Disk: $(df -h "$PROJECT_DIR" | awk 'NR==2 {print $4}')"
    } > "$report_file"
    
    log_info "Validation report generated: $report_file"
}

# Main validation function
main() {
    validate_system_requirements
    validate_build_dependencies
    validate_project_structure
    validate_configuration_files
    validate_source_code
    validate_file_permissions
    validate_network
    
    echo ""
    log_info "Validation Summary:"
    echo "  Total Checks: $CHECKS"
    echo "  Passed: $((CHECKS - ERRORS - WARNINGS))"
    echo "  Warnings: $WARNINGS"
    echo "  Errors: $ERRORS"
    
    generate_validation_report
    
    if [[ $ERRORS -eq 0 ]]; then
        log_success "Configuration validation completed successfully!"
        log_info "System is ready for ISO build"
        exit 0
    else
        log_error "Configuration validation failed with $ERRORS errors"
        log_info "Fix the errors above before building the ISO"
        exit 1
    fi
}

# Handle command line arguments
case "${1:-}" in
    --help|-h)
        echo "Usage: $0 [options]"
        echo ""
        echo "Options:"
        echo "  --help, -h     Show this help message"
        echo "  --quick        Run only essential checks"
        echo "  --report       Generate detailed report only"
        echo ""
        echo "This script validates the build environment and configuration"
        echo "for the Arch GUI Installer project."
        exit 0
        ;;
    --quick)
        log_info "Running quick validation..."
        validate_system_requirements
        validate_build_dependencies
        validate_project_structure
        
        if [[ $ERRORS -eq 0 ]]; then
            log_success "Quick validation passed"
        else
            log_error "Quick validation failed"
            exit 1
        fi
        exit 0
        ;;
    --report)
        main > /dev/null 2>&1
        generate_validation_report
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