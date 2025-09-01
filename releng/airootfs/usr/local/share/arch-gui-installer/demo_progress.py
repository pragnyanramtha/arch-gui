#!/usr/bin/env python3
"""
Demo script showing progress screen functionality
"""

import sys
import time
import threading
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

from gui.screens.progress_screen import InstallationStatus

def simulate_installation_progress():
    """Simulate installation progress for demonstration"""
    
    print("=== Arch GUI Installer Progress Demo ===\n")
    
    # Simulate installation stages
    stages = [
        (InstallationStatus.PREPARING, "Preparing installation environment..."),
        (InstallationStatus.PARTITIONING, "Creating partitions on /dev/sda..."),
        (InstallationStatus.INSTALLING_BASE, "Installing base system packages..."),
        (InstallationStatus.INSTALLING_PACKAGES, "Installing desktop environment..."),
        (InstallationStatus.CONFIGURING_SYSTEM, "Configuring system settings..."),
        (InstallationStatus.INSTALLING_BOOTLOADER, "Installing GRUB bootloader..."),
        (InstallationStatus.POST_INSTALL, "Running post-installation tasks..."),
        (InstallationStatus.COMPLETED, "Installation completed successfully!")
    ]
    
    # Mock progress screen for demonstration
    class MockProgressScreen:
        def __init__(self):
            self.current_progress = 0
            self.error_messages = []
            self.progress_stages = {
                InstallationStatus.PREPARING: 5,
                InstallationStatus.PARTITIONING: 15,
                InstallationStatus.INSTALLING_BASE: 40,
                InstallationStatus.INSTALLING_PACKAGES: 70,
                InstallationStatus.CONFIGURING_SYSTEM: 85,
                InstallationStatus.INSTALLING_BOOTLOADER: 95,
                InstallationStatus.POST_INSTALL: 98,
                InstallationStatus.COMPLETED: 100
            }
        
        def update_progress(self, status, message):
            self.current_progress = self.progress_stages.get(status, 0)
            print(f"[{self.current_progress:3d}%] {status.value.upper()}: {message}")
        
        def process_output_line(self, line):
            """Demonstrate output processing"""
            line_lower = line.lower()
            
            if "error" in line_lower or "failed" in line_lower:
                self.error_messages.append(line)
                print(f"ERROR: {line}")
            elif "warning" in line_lower:
                print(f"WARNING: {line}")
            elif "success" in line_lower:
                print(f"SUCCESS: {line}")
            else:
                print(f"INFO: {line}")
    
    # Create mock progress screen
    progress_screen = MockProgressScreen()
    
    # Simulate installation process
    for status, message in stages:
        progress_screen.update_progress(status, message)
        
        # Simulate some output for each stage
        if status == InstallationStatus.PARTITIONING:
            progress_screen.process_output_line("Creating GPT partition table")
            progress_screen.process_output_line("Creating EFI boot partition")
            progress_screen.process_output_line("Creating root partition")
        elif status == InstallationStatus.INSTALLING_BASE:
            progress_screen.process_output_line("Downloading base packages...")
            progress_screen.process_output_line("Installing linux kernel")
            progress_screen.process_output_line("Installing base system")
        elif status == InstallationStatus.INSTALLING_PACKAGES:
            progress_screen.process_output_line("Installing Hyprland desktop environment")
            progress_screen.process_output_line("Installing audio packages")
            progress_screen.process_output_line("Installing graphics drivers")
        elif status == InstallationStatus.CONFIGURING_SYSTEM:
            progress_screen.process_output_line("Configuring locale settings")
            progress_screen.process_output_line("Setting up user account")
            progress_screen.process_output_line("Configuring network settings")
        elif status == InstallationStatus.INSTALLING_BOOTLOADER:
            progress_screen.process_output_line("Installing GRUB to /dev/sda")
            progress_screen.process_output_line("Generating GRUB configuration")
        elif status == InstallationStatus.POST_INSTALL:
            progress_screen.process_output_line("Installing end_4 dotfiles")
            progress_screen.process_output_line("Configuring Hyprland")
            progress_screen.process_output_line("Setting up display manager")
        
        # Simulate processing time
        time.sleep(1)
        print()
    
    print("=== Demo completed ===")
    print(f"Final progress: {progress_screen.current_progress}%")
    print(f"Errors encountered: {len(progress_screen.error_messages)}")

def demonstrate_error_handling():
    """Demonstrate error handling capabilities"""
    
    print("\n=== Error Handling Demo ===\n")
    
    from gui.screens.progress_screen import ProgressScreen
    from unittest.mock import Mock
    
    # Create mock screen manager and config
    mock_screen_manager = Mock()
    mock_screen_manager.window = Mock()
    
    config_data = {
        'disk_config': {'selected_disk': 'sda'},
        'user_config': {'username': 'testuser'},
        'network_config': {'is_connected': True}
    }
    
    # Create progress screen
    progress_screen = ProgressScreen(mock_screen_manager, config_data)
    progress_screen.append_output = lambda text, tag: print(f"[{tag.upper()}] {text.strip()}")
    
    # Test error detection
    error_lines = [
        "Error: Failed to partition disk /dev/sda",
        "FAILED: Package installation failed",
        "error: could not resolve dependencies",
        "Warning: Deprecated package detected",
        "Success: Base system installed",
        "Installing packages...",
        "Configuring system settings..."
    ]
    
    print("Processing various output lines:")
    for line in error_lines:
        progress_screen.process_output_line(line)
    
    print(f"\nErrors detected: {len(progress_screen.error_messages)}")
    for error in progress_screen.error_messages:
        print(f"  - {error}")

if __name__ == "__main__":
    simulate_installation_progress()
    demonstrate_error_handling()