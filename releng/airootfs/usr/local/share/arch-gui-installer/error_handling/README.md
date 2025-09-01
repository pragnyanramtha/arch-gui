# Error Handling and Recovery System

This directory contains a comprehensive error handling and recovery system for the Arch GUI Installer. The system provides structured error handling, detailed logging, automatic recovery mechanisms, and user-friendly error dialogs.

## Components

### 1. Exception Classes (`exceptions.py`)

Custom exception hierarchy for different error categories:

- **`InstallerError`**: Base exception class with severity, category, and recovery information
- **`NetworkError`**: Network connection and connectivity errors
- **`HardwareError`**: Hardware detection and compatibility errors  
- **`ConfigurationError`**: Configuration validation and generation errors
- **`InstallationError`**: Installation process errors
- **`ValidationError`**: Input validation errors
- **`FilesystemError`**: Filesystem and disk operation errors

Each exception includes:
- User-friendly error messages
- Error severity levels (LOW, MEDIUM, HIGH, CRITICAL)
- Error categories for classification
- Recovery information
- Additional context details

### 2. Logging System (`logger.py`)

Comprehensive logging with multiple output formats:

- **Console logging** with colored output
- **File logging** with rotation (installer.log)
- **Error-only logging** (errors.log) 
- **JSON structured logging** (installer.json)

Features:
- Session tracking
- Error context preservation
- Recovery attempt logging
- User action audit trail
- System state snapshots

### 3. Recovery Manager (`recovery.py`)

Automated error recovery with predefined strategies:

- **Network recovery**: Retry connections, restart services, switch mirrors
- **Hardware recovery**: Fallback to conservative settings, retry detection
- **Installation recovery**: Retry with different configurations, use minimal setups
- **Configuration recovery**: Reset invalid sections, use defaults

Recovery actions include:
- Automatic retry with backoff
- Service restarts
- Fallback configurations
- User intervention guidance

### 4. Error Handler (`error_handler.py`)

Central error handling system that coordinates:

- Error logging and classification
- Recovery attempt execution
- User-friendly error dialogs
- Manual intervention guidance
- Log viewing and error details

## Usage

### Basic Error Handling

```python
from error_handling import NetworkError, get_error_handler

# Create and handle an error
error = NetworkError(
    message="WiFi connection failed",
    network_type="wifi",
    device="wlan0"
)

error_handler = get_error_handler()
recovery_success = error_handler.handle_error(error)
```

### Logging

```python
from error_handling import get_logger

logger = get_logger()
logger.info("Operation started", {'user_id': 'test'})
logger.error("Operation failed", {'error_code': 500})
```

### Recovery Management

```python
from error_handling import RecoveryManager

recovery_manager = RecoveryManager()
recovery_attempted, strategy = recovery_manager.handle_error(error)
```

## Error Categories and Recovery Strategies

### Network Errors
- **WiFi Connection Failed**: Retry → Restart NetworkManager → Try Ethernet → Manual Config
- **Ethernet Failed**: Retry → Restart NetworkManager → Manual Config  
- **Internet Connectivity**: Retry → Switch Mirrors → Check Firewall

### Hardware Errors
- **Detection Failed**: Retry → Use Conservative Defaults → Manual Config
- **USB Speed Detection**: Fallback to USB 2.0 (conservative)

### Installation Errors
- **Archinstall Failed**: Retry → Reset Config → Use Minimal Config → Manual Install
- **Partitioning Failed**: Retry → Simple Partitioning → Manual Partitioning
- **Package Download**: Switch Mirrors → Retry → Use Minimal Packages

### Configuration Errors
- **Validation Failed**: Reset Invalid Sections → Use Defaults → Manual Correction

## Integration with GUI Components

### Screen Integration

Screens inherit error handling capabilities:

```python
class MyScreen(BaseScreen):
    def handle_operation(self):
        try:
            # Perform operation
            pass
        except Exception as e:
            # Error handler automatically integrated
            self.handle_error(e, {'screen': 'my_screen'})
```

### Application Integration

The main application sets up global error handling:

```python
class InstallerApplication(Adw.Application):
    def __init__(self):
        # Set up logging and error handling
        self.installer_logger = setup_logging()
        self.error_handler = setup_error_handling(self.window)
```

## Configuration

### Log Directory
Default: `/tmp/arch-gui-installer/logs/`

### Log Levels
- Console: INFO
- File: DEBUG
- Error file: ERROR

### Recovery Limits
- Maximum retry attempts: 3 per error type
- Recovery timeout: 30 seconds for service operations

## Files Generated

### Log Files
- `installer.log`: General application log
- `errors.log`: Error-only log with stack traces
- `installer.json`: Structured JSON log for analysis

### Recovery State
- Recovery attempt counters
- Error statistics
- User intervention history

## Error Dialog Features

### User-Friendly Messages
- Clear error descriptions
- Suggested solutions
- Recovery options

### Technical Details
- Full error information
- System context
- Log access

### Recovery Options
- Automatic retry
- Manual intervention guidance
- Log viewing
- Error reporting

## Testing

Run the test suite:

```bash
python src/error_handling/test_error_handling.py
```

Tests cover:
- Exception creation and handling
- Logging system functionality
- Recovery mechanism execution
- Error handler integration
- Component interaction

## Best Practices

### Error Creation
- Use specific exception types
- Include relevant context
- Set appropriate severity
- Mark recoverability correctly

### Error Handling
- Log errors with context
- Attempt automatic recovery
- Provide user guidance
- Preserve error details

### Recovery Implementation
- Start with least disruptive options
- Provide clear user feedback
- Track recovery attempts
- Fail gracefully when needed

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure error_handling module is in Python path
2. **Permission Errors**: Check log directory write permissions
3. **Recovery Failures**: Review recovery strategy configuration
4. **Dialog Issues**: Verify GTK4/Adwaita availability

### Debug Mode

Enable debug logging:

```python
from error_handling import setup_logging, LogLevel

logger = setup_logging(console_level=LogLevel.DEBUG)
```

### Log Analysis

View recent errors:

```python
logger = get_logger()
recent_errors = logger.get_recent_errors(10)
```

## Future Enhancements

- Remote error reporting
- Machine learning for error prediction
- Advanced recovery strategies
- Performance impact monitoring
- Error trend analysis