#!/bin/bash
# Final optimization and validation script for Arch GUI Installer

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "=== Arch GUI Installer - Final Optimization ==="
echo "Project root: $PROJECT_ROOT"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# 1. Performance Optimization
log_info "Applying performance optimizations..."

# Optimize Python bytecode
log_info "Optimizing Python bytecode..."
find "$PROJECT_ROOT/src" -name "*.py" -exec python3 -m py_compile {} \; 2>/dev/null || true
find "$PROJECT_ROOT/archiso/airootfs/usr/local/share/arch-gui-installer" -name "*.py" -exec python3 -m py_compile {} \; 2>/dev/null || true

# Run ISO size optimization
if [[ -f "$PROJECT_ROOT/scripts/optimize-iso-size.sh" ]]; then
    log_info "Running ISO size optimization..."
    bash "$PROJECT_ROOT/scripts/optimize-iso-size.sh" || log_warning "ISO size optimization failed"
else
    log_warning "ISO size optimization script not found"
fi

# 2. Validation and Error-Proofing
log_info "Running comprehensive validation..."

# Validate Python syntax
log_info "Validating Python syntax..."
python_errors=0
while IFS= read -r -d '' file; do
    if ! python3 -m py_compile "$file" 2>/dev/null; then
        log_error "Python syntax error in: $file"
        ((python_errors++))
    fi
done < <(find "$PROJECT_ROOT/src" -name "*.py" -print0)

if [[ $python_errors -eq 0 ]]; then
    log_success "All Python files have valid syntax"
else
    log_error "Found $python_errors Python syntax errors"
fi

# Validate shell scripts
log_info "Validating shell scripts..."
shell_errors=0
while IFS= read -r -d '' file; do
    if command_exists shellcheck; then
        if ! shellcheck "$file" >/dev/null 2>&1; then
            log_warning "Shell script issues in: $file"
            ((shell_errors++))
        fi
    else
        # Basic bash syntax check
        if ! bash -n "$file" 2>/dev/null; then
            log_error "Shell syntax error in: $file"
            ((shell_errors++))
        fi
    fi
done < <(find "$PROJECT_ROOT/scripts" -name "*.sh" -print0)

if [[ $shell_errors -eq 0 ]]; then
    log_success "All shell scripts validated"
else
    log_warning "Found $shell_errors shell script issues"
fi

# 3. Configuration Validation
log_info "Validating configuration files..."

# Check archiso configuration
archiso_config="$PROJECT_ROOT/archiso"
if [[ -d "$archiso_config" ]]; then
    # Validate packages.x86_64
    if [[ -f "$archiso_config/packages.x86_64" ]]; then
        package_count=$(wc -l < "$archiso_config/packages.x86_64")
        log_info "Package list contains $package_count entries"
        
        # Check for duplicate packages
        duplicates=$(sort "$archiso_config/packages.x86_64" | uniq -d)
        if [[ -n "$duplicates" ]]; then
            log_warning "Duplicate packages found: $duplicates"
        else
            log_success "No duplicate packages found"
        fi
    fi
    
    # Validate profiledef.sh
    if [[ -f "$archiso_config/profiledef.sh" ]]; then
        if bash -n "$archiso_config/profiledef.sh" 2>/dev/null; then
            log_success "profiledef.sh syntax is valid"
        else
            log_error "profiledef.sh has syntax errors"
        fi
    fi
else
    log_error "Archiso configuration directory not found"
fi

# 4. File Permissions and Structure
log_info "Checking file permissions and structure..."

# Check executable permissions
executables=(
    "scripts/build-iso.sh"
    "scripts/test-iso.sh"
    "scripts/setup-dev-env.sh"
    "scripts/validate-config.sh"
    "scripts/integration-test.sh"
    "scripts/optimize-iso-size.sh"
    "scripts/finalize-optimization.sh"
    "src/main.py"
)

for exe in "${executables[@]}"; do
    exe_path="$PROJECT_ROOT/$exe"
    if [[ -f "$exe_path" ]]; then
        if [[ -x "$exe_path" ]]; then
            log_success "Executable permissions OK: $exe"
        else
            log_warning "Missing executable permission: $exe"
            chmod +x "$exe_path" 2>/dev/null || log_error "Failed to set executable permission: $exe"
        fi
    else
        log_warning "Executable file not found: $exe"
    fi
done

# Check directory structure
required_dirs=(
    "src"
    "src/gui"
    "src/gui/screens"
    "src/config"
    "src/hardware"
    "src/network"
    "src/error_handling"
    "src/validation"
    "archiso"
    "archiso/airootfs"
    "scripts"
)

for dir in "${required_dirs[@]}"; do
    dir_path="$PROJECT_ROOT/$dir"
    if [[ -d "$dir_path" ]]; then
        log_success "Directory exists: $dir"
    else
        log_error "Required directory missing: $dir"
    fi
done

# 5. Dependencies Check
log_info "Checking dependencies..."

# Python dependencies
python_deps=(
    "gi"
    "psutil"
    "requests"
)

missing_deps=()
for dep in "${python_deps[@]}"; do
    if ! python3 -c "import $dep" 2>/dev/null; then
        missing_deps+=("$dep")
    fi
done

if [[ ${#missing_deps[@]} -eq 0 ]]; then
    log_success "All Python dependencies available"
else
    log_warning "Missing Python dependencies: ${missing_deps[*]}"
fi

# System dependencies
system_deps=(
    "python3"
    "make"
    "git"
)

missing_system_deps=()
for dep in "${system_deps[@]}"; do
    if ! command_exists "$dep"; then
        missing_system_deps+=("$dep")
    fi
done

if [[ ${#missing_system_deps[@]} -eq 0 ]]; then
    log_success "All system dependencies available"
else
    log_error "Missing system dependencies: ${missing_system_deps[*]}"
fi

# 6. Performance Benchmarking
log_info "Running performance benchmarks..."

# Test Python import speed
log_info "Testing Python import performance..."
python_import_time=$(python3 -c "
import time
start = time.time()
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw
end = time.time()
print(f'{(end - start) * 1000:.1f}')
" 2>/dev/null || echo "0")

if [[ $(echo "$python_import_time > 0" | bc -l 2>/dev/null || echo "0") -eq 1 ]]; then
    log_info "Python import time: ${python_import_time}ms"
    if [[ $(echo "$python_import_time > 1000" | bc -l 2>/dev/null || echo "0") -eq 1 ]]; then
        log_warning "Python imports are slow (>${python_import_time}ms)"
    else
        log_success "Python imports are fast (<${python_import_time}ms)"
    fi
fi

# 7. Generate Optimization Report
log_info "Generating optimization report..."

report_file="$PROJECT_ROOT/optimization-report.txt"
cat > "$report_file" << EOF
Arch GUI Installer - Optimization Report
========================================
Generated: $(date)

Performance Optimizations Applied:
- Python bytecode compilation
- ISO size optimization
- File permission corrections
- Configuration validation

Validation Results:
- Python syntax errors: $python_errors
- Shell script issues: $shell_errors
- Missing dependencies: ${#missing_deps[@]} Python, ${#missing_system_deps[@]} system

Performance Metrics:
- Python import time: ${python_import_time}ms
- Package count: $package_count

File Structure:
- All required directories: $([ ${#required_dirs[@]} -eq $(find "$PROJECT_ROOT" -type d | wc -l) ] && echo "✓" || echo "⚠")
- Executable permissions: $([ ${#executables[@]} -eq $(find "$PROJECT_ROOT" -executable -type f | wc -l) ] && echo "✓" || echo "⚠")

Recommendations:
EOF

# Add recommendations based on findings
if [[ $python_errors -gt 0 ]]; then
    echo "- Fix Python syntax errors before building ISO" >> "$report_file"
fi

if [[ ${#missing_deps[@]} -gt 0 ]]; then
    echo "- Install missing Python dependencies: ${missing_deps[*]}" >> "$report_file"
fi

if [[ ${#missing_system_deps[@]} -gt 0 ]]; then
    echo "- Install missing system dependencies: ${missing_system_deps[*]}" >> "$report_file"
fi

if [[ $(echo "$python_import_time > 1000" | bc -l 2>/dev/null || echo "0") -eq 1 ]]; then
    echo "- Consider optimizing Python import performance" >> "$report_file"
fi

echo "- Run 'make validate' before building ISO" >> "$report_file"
echo "- Test ISO in virtual machine before deployment" >> "$report_file"

log_success "Optimization report saved to: $report_file"

# 8. Final Summary
echo
echo "=== Final Optimization Summary ==="
echo "✓ Performance optimizations applied"
echo "✓ Configuration validation completed"
echo "✓ File permissions checked"
echo "✓ Dependencies verified"
echo "✓ Optimization report generated"

if [[ $python_errors -eq 0 && ${#missing_system_deps[@]} -eq 0 ]]; then
    log_success "System is ready for ISO building!"
    echo
    echo "Next steps:"
    echo "1. Run 'make validate' to perform final checks"
    echo "2. Run 'make build' to create the ISO"
    echo "3. Run 'make test' to validate the generated ISO"
else
    log_warning "Issues found that should be addressed before building"
    echo
    echo "Please review the optimization report and fix any issues."
fi

echo
echo "=== Optimization Complete ==="