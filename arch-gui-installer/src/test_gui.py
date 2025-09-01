#!/usr/bin/env python3
"""
Test script for the GUI installer application structure
"""

import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all GUI components can be imported"""
    try:
        print("Testing imports...")
        
        # Test main application
        from main import main
        print("✓ Main application import successful")
        
        # Test GUI components
        from gui.installer_app import InstallerApplication
        print("✓ InstallerApplication import successful")
        
        from gui.screens.base_screen import BaseScreen, ScreenManager
        print("✓ BaseScreen and ScreenManager import successful")
        
        from gui.screens.welcome_screen import WelcomeScreen
        print("✓ WelcomeScreen import successful")
        
        from gui.screens.disk_screen import DiskScreen
        print("✓ DiskScreen import successful")
        
        # Test hardware detector
        from hardware.detector import HardwareDetector
        print("✓ HardwareDetector import successful")
        
        print("\n✅ All imports successful!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_class_instantiation():
    """Test that classes can be instantiated"""
    try:
        print("\nTesting class instantiation...")
        
        # Test hardware detector
        from hardware.detector import HardwareDetector
        detector = HardwareDetector()
        print("✓ HardwareDetector instantiation successful")
        
        # Test basic functionality (without GTK)
        usb_speed = detector.detect_usb_speed()
        print(f"✓ USB speed detection: {usb_speed}")
        
        display_manager = detector.auto_select_display_manager()
        print(f"✓ Display manager selection: {display_manager}")
        
        print("\n✅ Class instantiation tests successful!")
        return True
        
    except Exception as e:
        print(f"❌ Class instantiation error: {e}")
        return False

def main_test():
    """Run all tests"""
    print("=== GUI Installer Structure Test ===\n")
    
    success = True
    success &= test_imports()
    success &= test_class_instantiation()
    
    if success:
        print("\n🎉 All tests passed! GUI installer structure is ready.")
        print("\nTo run the GUI installer:")
        print("  python3 src/main.py")
        print("\nNote: GTK4 and Adwaita must be installed for the GUI to work.")
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main_test())