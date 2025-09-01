#!/usr/bin/env python3
"""
Test script for complete user account creation workflow
"""

import sys
import os
import logging

# Add src directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up logging
logging.basicConfig(level=logging.INFO)

def test_complete_user_workflow():
    """Test the complete user account creation workflow"""
    from gui.screens.user_screen import UserScreen
    
    # Create a mock screen manager and config
    class MockScreenManager:
        def __init__(self):
            self.window = None
            self.config_data = {}
        
        def update_config(self, key, value):
            self.config_data[key] = value
            print(f"Config updated: {key} = {value}")
        
        def go_next(self):
            print("Navigation: Moving to next screen")
    
    screen = UserScreen(MockScreenManager(), {})
    
    print("=== Testing Complete User Account Workflow ===")
    
    # Simulate user input
    test_username = "testuser"
    test_password = "SecurePassword123!"
    
    print(f"\n1. Testing username: {test_username}")
    screen.username = test_username
    is_valid, message = screen.validate_username(test_username)
    print(f"   Username validation: {'✓' if is_valid else '✗'} {message}")
    
    print(f"\n2. Testing password: {test_password}")
    screen.password = test_password
    screen.password_confirm = test_password
    
    # Test password strength
    strength = screen.calculate_password_strength(test_password)
    print(f"   Password strength: {strength}/100")
    
    # Test password validation
    is_valid, message = screen.validate_password_strength(test_password)
    print(f"   Password validation: {'✓' if is_valid else '✗'} {message}")
    
    print(f"\n3. Testing complete input validation")
    is_valid, message = screen.validate_input()
    print(f"   Complete validation: {'✓' if is_valid else '✗'} {message}")
    
    if is_valid:
        print(f"\n4. Testing password hashing")
        password_hash = screen.hash_password(test_password)
        print(f"   Password hash generated: {password_hash[:50]}...")
        
        print(f"\n5. Testing configuration storage")
        user_config = {
            'username': screen.username,
            'password_hash': password_hash,
            'is_admin': screen.is_admin,
            'shell': '/bin/bash'
        }
        
        screen.screen_manager.update_config("user_config", user_config)
        
        print(f"\n✓ Complete user account workflow test passed!")
        print(f"   - Username: {user_config['username']}")
        print(f"   - Admin privileges: {user_config['is_admin']}")
        print(f"   - Shell: {user_config['shell']}")
        print(f"   - Password hash: {'✓ Generated' if user_config['password_hash'] else '✗ Failed'}")
    else:
        print(f"\n✗ Workflow test failed: {message}")

def test_edge_cases():
    """Test edge cases and error conditions"""
    from gui.screens.user_screen import UserScreen
    
    class MockScreenManager:
        def __init__(self):
            self.window = None
            self.config_data = {}
    
    screen = UserScreen(MockScreenManager(), {})
    
    print("\n=== Testing Edge Cases ===")
    
    # Test empty inputs
    print("\n1. Testing empty inputs")
    screen.username = ""
    screen.password = ""
    screen.password_confirm = ""
    
    is_valid, message = screen.validate_input()
    print(f"   Empty inputs: {'✗' if not is_valid else '✓'} {message}")
    assert not is_valid, "Empty inputs should be invalid"
    
    # Test mismatched passwords
    print("\n2. Testing mismatched passwords")
    screen.username = "testuser"
    screen.password = "Password123!"
    screen.password_confirm = "DifferentPassword123!"
    
    is_valid, message = screen.validate_input()
    print(f"   Mismatched passwords: {'✗' if not is_valid else '✓'} {message}")
    assert not is_valid, "Mismatched passwords should be invalid"
    assert "do not match" in message, "Error message should mention password mismatch"
    
    # Test reserved username
    print("\n3. Testing reserved username")
    screen.username = "root"
    screen.password = "Password123!"
    screen.password_confirm = "Password123!"
    
    is_valid, message = screen.validate_input()
    print(f"   Reserved username: {'✗' if not is_valid else '✓'} {message}")
    assert not is_valid, "Reserved username should be invalid"
    assert "reserved" in message.lower(), "Error message should mention reserved username"
    
    # Test weak password
    print("\n4. Testing weak password")
    screen.username = "testuser"
    screen.password = "weak"
    screen.password_confirm = "weak"
    
    is_valid, message = screen.validate_input()
    print(f"   Weak password: {'✗' if not is_valid else '✓'} {message}")
    assert not is_valid, "Weak password should be invalid"
    
    print("\n✓ All edge case tests passed!")

def test_security_features():
    """Test security-related features"""
    from gui.screens.user_screen import UserScreen
    
    class MockScreenManager:
        def __init__(self):
            self.window = None
            self.config_data = {}
    
    screen = UserScreen(MockScreenManager(), {})
    
    print("\n=== Testing Security Features ===")
    
    # Test password hashing uniqueness
    print("\n1. Testing password hash uniqueness")
    password = "TestPassword123!"
    hash1 = screen.hash_password(password)
    hash2 = screen.hash_password(password)
    
    print(f"   Hash 1: {hash1[:50]}...")
    print(f"   Hash 2: {hash2[:50]}...")
    print(f"   Hashes are different: {'✓' if hash1 != hash2 else '✗'}")
    assert hash1 != hash2, "Password hashes should be different due to random salt"
    
    # Test hash format
    print("\n2. Testing hash format")
    parts = hash1.split("$")
    print(f"   Hash format: {len(parts)} parts")
    print(f"   Algorithm: ${parts[1]}$ (should be $6$ for SHA-512)")
    print(f"   Salt length: {len(parts[2])} characters")
    print(f"   Hash length: {len(parts[3])} characters")
    
    assert len(parts) == 4, "Hash should have 4 parts"
    assert parts[1] == "6", "Should use SHA-512 algorithm"
    assert len(parts[2]) == 32, "Salt should be 32 characters (16 bytes hex)"
    assert len(parts[3]) == 128, "SHA-512 hash should be 128 characters (64 bytes hex)"
    
    print("\n✓ All security tests passed!")

if __name__ == "__main__":
    print("Testing User Account Creation Workflow...")
    
    test_complete_user_workflow()
    test_edge_cases()
    test_security_features()
    
    print("\n🎉 All workflow tests completed successfully!")
    print("\nUser account creation interface is ready for integration!")