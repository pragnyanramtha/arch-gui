#!/usr/bin/env python3
"""Example usage of the hardware detection module."""

import logging
from detector import HardwareDetector

def main():
    """Demonstrate hardware detection functionality."""
    # Set up logging
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    
    # Create hardware detector
    detector = HardwareDetector()
    
    print("=== Arch GUI Installer Hardware Detection ===\n")
    
    # Get comprehensive hardware info
    hardware_info = detector.get_hardware_info()
    
    print(f"Boot Device: {hardware_info.boot_device}")
    print(f"Boot Device Path: {hardware_info.boot_device_path}")
    print(f"USB Speed: {hardware_info.storage_speed.value}")
    print(f"Memory: {hardware_info.memory_gb} GB")
    print(f"CPU Cores: {hardware_info.cpu_cores}")
    print(f"Recommended Display Manager: {hardware_info.recommended_display_manager.value}")
    print(f"Error-Proof Mode: {detector.is_error_proof_mode()}")
    
    print("\n=== Individual Detection Methods ===\n")
    
    # Test individual methods
    usb_speed = detector.detect_usb_speed()
    print(f"USB Speed Detection: {usb_speed.value}")
    
    display_manager = detector.auto_select_display_manager(usb_speed)
    print(f"Auto-Selected Display Manager: {display_manager.value}")
    
    print("\n=== Display Manager Selection Logic ===")
    print("According to design: sway is selected for consistent experience")
    print("regardless of USB speed (simplified approach)")


if __name__ == "__main__":
    main()