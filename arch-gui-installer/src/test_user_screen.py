#!/usr/bin/env python3
"""
Test script for user account creation screen
"""

import sys
import os
import logging

# Add src directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up logging
logging.basicConfig(level=logging.INFO)

def test_username_validation():
    """Test username validation logic"""
    from gui.screens.user_screen import UserScreen
    
    # Create a mock screen manager and config
    class MockScreenManager:
        def __init__(self):
            self.window = None
            self.config_data = {}
    
    screen = UserScreen(MockScreenManager(), {})
    
    # Test valid usernames
    valid_usernames = ["user", "john", "alice123", "test_user", "a1b2c3"]
    for username in valid_usernames:
        is_valid, message = screen.validate_username(username)
        print(f"Username '{username}': {'✓' if is_valid else '✗'} {message}")
        assert is_valid, f"Expected '{username}' to be valid"
    
    # Test invalid usernames
    invalid_usernames = [
        ("", "Username cannot be empty"),
        ("ab", "Username must be at least 3 characters long"),
        ("1user", "Username must start with a letter"),
        ("user-name", "Username can only contain letters, numbers, and underscores"),
        ("user name", "Username can only contain letters, numbers, and underscores"),
        ("root", "This username is reserved by the system"),
    ]
    
    for username, expected_error in invalid_usernames:
        is_valid, message = screen.validate_username(username)
        print(f"Username '{username}': {'✓' if is_valid else '✗'} {message}")
        assert not is_valid, f"Expected '{username}' to be invalid"
        assert expected_error in message, f"Expected error message to contain '{expected_error}'"

def test_password_validation():
    """Test password validation logic"""
    from gui.screens.user_screen import UserScreen
    
    # Create a mock screen manager and config
    class MockScreenManager:
        def __init__(self):
            self.window = None
            self.config_data = {}
    
    screen = UserScreen(MockScreenManager(), {})
    
    # Test valid passwords
    valid_passwords = [
        "Password123!",
        "MySecure@Pass1",
        "Complex#Password2024",
        "Str0ng!P@ssw0rd"
    ]
    
    for password in valid_passwords:
        is_valid, message = screen.validate_password_strength(password)
        print(f"Password '{password}': {'✓' if is_valid else '✗'} {message}")
        assert is_valid, f"Expected password to be valid"
    
    # Test invalid passwords
    invalid_passwords = [
        ("", "Password cannot be empty"),
        ("short", "Password must be at least 8 characters long"),
        ("nouppercase123!", "Password needs: uppercase letter"),
        ("NOLOWERCASE123!", "Password needs: lowercase letter"),
        ("NoNumbers!", "Password needs: number"),
        ("NoSpecialChars123", "Password needs: special character"),
    ]
    
    for password, expected_error in invalid_passwords:
        is_valid, message = screen.validate_password_strength(password)
        print(f"Password '{password}': {'✓' if is_valid else '✗'} {message}")
        assert not is_valid, f"Expected password to be invalid"

def test_password_strength_calculation():
    """Test password strength calculation"""
    from gui.screens.user_screen import UserScreen
    
    # Create a mock screen manager and config
    class MockScreenManager:
        def __init__(self):
            self.window = None
            self.config_data = {}
    
    screen = UserScreen(MockScreenManager(), {})
    
    # Test password strength scores
    test_cases = [
        ("", 0),  # Empty password
        ("weak", 10),  # Too short, only lowercase
        ("Password1", 70),  # Good password
        ("VeryStrong@Password123!", 100),  # Very strong password
    ]
    
    for password, expected_min_score in test_cases:
        score = screen.calculate_password_strength(password)
        print(f"Password '{password}': strength score {score}")
        if expected_min_score > 0:
            assert score >= expected_min_score, f"Expected score >= {expected_min_score}, got {score}"
        else:
            assert score == expected_min_score, f"Expected score {expected_min_score}, got {score}"

def test_password_hashing():
    """Test password hashing functionality"""
    from gui.screens.user_screen import UserScreen
    
    # Create a mock screen manager and config
    class MockScreenManager:
        def __init__(self):
            self.window = None
            self.config_data = {}
    
    screen = UserScreen(MockScreenManager(), {})
    
    password = "TestPassword123!"
    hash1 = screen.hash_password(password)
    hash2 = screen.hash_password(password)
    
    print(f"Password hash 1: {hash1}")
    print(f"Password hash 2: {hash2}")
    
    # Hashes should be different due to random salt
    assert hash1 != hash2, "Password hashes should be different due to random salt"
    
    # Both should start with $6$ (SHA-512 format)
    assert hash1.startswith("$6$"), "Hash should use SHA-512 format"
    assert hash2.startswith("$6$"), "Hash should use SHA-512 format"
    
    # Both should have the correct structure
    parts1 = hash1.split("$")
    parts2 = hash2.split("$")
    
    assert len(parts1) == 4, "Hash should have 4 parts separated by $"
    assert len(parts2) == 4, "Hash should have 4 parts separated by $"
    assert parts1[1] == "6", "Hash should use algorithm 6 (SHA-512)"
    assert parts2[1] == "6", "Hash should use algorithm 6 (SHA-512)"

if __name__ == "__main__":
    print("Testing User Screen functionality...")
    print("\n=== Testing Username Validation ===")
    test_username_validation()
    
    print("\n=== Testing Password Validation ===")
    test_password_validation()
    
    print("\n=== Testing Password Strength Calculation ===")
    test_password_strength_calculation()
    
    print("\n=== Testing Password Hashing ===")
    test_password_hashing()
    
    print("\n✓ All tests passed!")