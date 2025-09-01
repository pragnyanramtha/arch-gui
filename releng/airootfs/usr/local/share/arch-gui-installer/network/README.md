# Network Configuration Module

This module provides network configuration functionality for the Arch GUI Installer, including WiFi scanning, connection management, and ethernet setup using NetworkManager as the backend.

## Components

### NetworkManager Backend (`manager.py`)

The `NetworkManager` class provides a Python interface to NetworkManager via `nmcli` commands:

**Key Features:**
- WiFi device detection and scanning
- Ethernet device detection and connection
- Network connection management
- Internet connectivity validation
- Connection status monitoring

**Main Methods:**
- `scan_wifi_networks()` - Scan for available WiFi networks
- `connect_to_wifi(ssid, password)` - Connect to a WiFi network
- `connect_ethernet(device)` - Connect to ethernet
- `validate_internet_connection()` - Test internet connectivity
- `get_connection_status()` - Get current connection status

### GTK4 GUI (`gui.py`)

The `NetworkConfigurationGUI` class provides a modern GTK4/Adwaita interface:

**Key Features:**
- WiFi network list with signal strength indicators
- Password dialog for secured networks
- Ethernet connection management
- Real-time connection status updates
- Internet connectivity testing
- Responsive design with proper error handling

**Components:**
- `NetworkListRow` - Custom list row for network display
- `PasswordDialog` - Modal dialog for WiFi password entry
- `NetworkConfigurationGUI` - Main configuration interface
- `NetworkConfigurationWindow` - Standalone window for testing

## Usage

### Basic NetworkManager Usage

```python
from network.manager import NetworkManager

# Create network manager
nm = NetworkManager()

# Scan for WiFi networks
networks = nm.scan_wifi_networks()
for network in networks:
    print(f"{network.ssid}: {network.signal_strength}% ({network.security})")

# Connect to WiFi
result = nm.connect_to_wifi("MyNetwork", "password123")
if result.success:
    print("Connected successfully!")
else:
    print(f"Connection failed: {result.message}")

# Test internet connection
success, message = nm.validate_internet_connection()
print(f"Internet: {message}")
```

### GUI Integration

```python
from network.gui import NetworkConfigurationGUI

def on_connection_success():
    print("Network connected!")

# Create GUI component
network_gui = NetworkConfigurationGUI(on_connection_success=on_connection_success)

# Add to your application window
window.set_child(network_gui)
```

### Standalone Demo

Run the demo application to test the GUI:

```bash
cd src/network
python demo.py
```

## Requirements

### System Requirements
- NetworkManager service running
- `nmcli` command available
- Python 3.8+

### Python Dependencies
- `gi` (PyGObject) for GTK4 bindings
- Standard library modules: `subprocess`, `json`, `time`, `threading`

### GTK Dependencies
- GTK4
- libadwaita

## Testing

### Unit Tests
```bash
cd src
python -m unittest network.test_manager -v
```

### Integration Tests
```bash
cd src
python network/test_integration.py
```

### Validation
```bash
cd src
python network/validate.py
```

## Architecture

The module follows a clean separation of concerns:

1. **Backend Layer** (`manager.py`): Handles all NetworkManager interactions
2. **GUI Layer** (`gui.py`): Provides GTK4 user interface
3. **Data Layer**: Uses dataclasses for type-safe data structures

### Data Structures

```python
@dataclass
class NetworkInfo:
    ssid: str
    signal_strength: int
    security: str
    network_type: NetworkType
    device: str

@dataclass
class ConnectionResult:
    success: bool
    message: str
    connection_name: Optional[str] = None
```

## Error Handling

The module implements comprehensive error handling:

- **Network Errors**: Graceful handling of NetworkManager failures
- **GUI Errors**: User-friendly error messages and recovery options
- **Connection Errors**: Retry mechanisms and fallback options
- **Validation Errors**: Input validation and sanitization

## Integration with Arch GUI Installer

This module integrates with the main installer as the first screen in the installation workflow:

1. **Network First**: Network configuration is prioritized as the first step
2. **Validation**: Internet connectivity is verified before proceeding
3. **Status Tracking**: Connection status is monitored throughout installation
4. **Error Recovery**: Provides fallback options if network setup fails

## Performance Considerations

- **Background Operations**: Network scanning and connections run in background threads
- **Caching**: Network scan results are cached to avoid repeated scans
- **Timeouts**: Appropriate timeouts prevent hanging operations
- **Resource Management**: Proper cleanup of network resources

## Security Considerations

- **Password Handling**: WiFi passwords are handled securely and not logged
- **Input Validation**: All user inputs are validated and sanitized
- **Network Security**: Supports WPA/WPA2 and other security protocols
- **Error Messages**: Error messages don't expose sensitive information