"""GTK4 Network Configuration GUI."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib, Gio
import threading
from typing import Optional, List, Callable
from .manager import NetworkManager, NetworkInfo, ConnectionResult, NetworkType


class NetworkListRow(Gtk.ListBoxRow):
    """Custom row for network list."""
    
    def __init__(self, network_info: NetworkInfo):
        super().__init__()
        self.network_info = network_info
        
        # Create main box
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        box.set_margin_top(8)
        box.set_margin_bottom(8)
        
        # Network icon
        if network_info.network_type == NetworkType.WIFI:
            icon_name = self._get_wifi_icon_name(network_info.signal_strength)
        else:
            icon_name = "network-wired-symbolic"
        
        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_pixel_size(24)
        box.append(icon)
        
        # Network info box
        info_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        
        # SSID/Name
        ssid_label = Gtk.Label(label=network_info.ssid)
        ssid_label.set_halign(Gtk.Align.START)
        ssid_label.add_css_class("heading")
        info_box.append(ssid_label)
        
        # Details
        details = []
        if network_info.network_type == NetworkType.WIFI:
            details.append(f"Signal: {network_info.signal_strength}%")
            if network_info.security:
                details.append(f"Security: {network_info.security}")
        details.append(f"Device: {network_info.device}")
        
        details_label = Gtk.Label(label=" • ".join(details))
        details_label.set_halign(Gtk.Align.START)
        details_label.add_css_class("dim-label")
        details_label.add_css_class("caption")
        info_box.append(details_label)
        
        box.append(info_box)
        
        # Security icon for WiFi
        if network_info.network_type == NetworkType.WIFI and network_info.security:
            security_icon = Gtk.Image.new_from_icon_name("security-high-symbolic")
            security_icon.set_pixel_size(16)
            security_icon.set_halign(Gtk.Align.END)
            security_icon.set_valign(Gtk.Align.CENTER)
            box.append(security_icon)
        
        self.set_child(box)
    
    def _get_wifi_icon_name(self, signal_strength: int) -> str:
        """Get appropriate WiFi icon based on signal strength."""
        if signal_strength >= 75:
            return "network-wireless-signal-excellent-symbolic"
        elif signal_strength >= 50:
            return "network-wireless-signal-good-symbolic"
        elif signal_strength >= 25:
            return "network-wireless-signal-ok-symbolic"
        else:
            return "network-wireless-signal-weak-symbolic"


class PasswordDialog(Adw.MessageDialog):
    """Dialog for entering WiFi password."""
    
    def __init__(self, parent: Gtk.Window, ssid: str):
        super().__init__(
            transient_for=parent,
            modal=True,
            heading=f"Connect to {ssid}",
            body="Enter the network password:"
        )
        
        self.add_response("cancel", "Cancel")
        self.add_response("connect", "Connect")
        self.set_response_appearance("connect", Adw.ResponseAppearance.SUGGESTED)
        self.set_default_response("connect")
        
        # Password entry
        self.password_entry = Gtk.PasswordEntry()
        self.password_entry.set_placeholder_text("Password")
        self.password_entry.set_show_peek_icon(True)
        
        # Connect enter key to default response
        self.password_entry.connect("activate", lambda _: self.response("connect"))
        
        self.set_extra_child(self.password_entry)
        
        # Focus password entry when shown
        self.connect("presented", lambda _: self.password_entry.grab_focus())
    
    def get_password(self) -> str:
        """Get the entered password."""
        return self.password_entry.get_text()


class NetworkConfigurationGUI(Adw.PreferencesPage):
    """GTK4 Network Configuration GUI component."""
    
    def __init__(self, on_connection_success: Optional[Callable] = None):
        super().__init__()
        self.set_title("Network Configuration")
        self.set_description("Configure your network connection")
        
        self.network_manager = NetworkManager()
        self.on_connection_success = on_connection_success
        self._current_networks: List[NetworkInfo] = []
        
        self._setup_ui()
        self._refresh_networks()
    
    def _setup_ui(self):
        """Set up the user interface."""
        # Connection status group
        self.status_group = Adw.PreferencesGroup()
        self.status_group.set_title("Connection Status")
        self.add(self.status_group)
        
        # Status row
        self.status_row = Adw.ActionRow()
        self.status_row.set_title("Network Status")
        self.status_row.set_subtitle("Checking connection...")
        
        self.status_icon = Gtk.Image.new_from_icon_name("network-offline-symbolic")
        self.status_row.add_suffix(self.status_icon)
        
        # Test connection button
        self.test_button = Gtk.Button(label="Test Connection")
        self.test_button.set_valign(Gtk.Align.CENTER)
        self.test_button.connect("clicked", self._on_test_connection)
        self.status_row.add_suffix(self.test_button)
        
        self.status_group.add(self.status_row)
        
        # WiFi networks group
        self.wifi_group = Adw.PreferencesGroup()
        self.wifi_group.set_title("WiFi Networks")
        self.add(self.wifi_group)
        
        # Refresh button row
        refresh_row = Adw.ActionRow()
        refresh_row.set_title("Available Networks")
        
        self.refresh_button = Gtk.Button(label="Refresh")
        self.refresh_button.set_valign(Gtk.Align.CENTER)
        self.refresh_button.connect("clicked", self._on_refresh_networks)
        refresh_row.add_suffix(self.refresh_button)
        
        self.wifi_group.add(refresh_row)
        
        # Networks list
        self.networks_listbox = Gtk.ListBox()
        self.networks_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.networks_listbox.add_css_class("boxed-list")
        self.networks_listbox.connect("row-activated", self._on_network_selected)
        
        # Wrap in a frame
        frame = Gtk.Frame()
        frame.set_child(self.networks_listbox)
        self.wifi_group.add(frame)
        
        # Ethernet group
        self.ethernet_group = Adw.PreferencesGroup()
        self.ethernet_group.set_title("Ethernet")
        self.add(self.ethernet_group)
        
        # Ethernet status and connect
        self.ethernet_row = Adw.ActionRow()
        self.ethernet_row.set_title("Ethernet Connection")
        self.ethernet_row.set_subtitle("Checking ethernet devices...")
        
        self.ethernet_button = Gtk.Button(label="Connect")
        self.ethernet_button.set_valign(Gtk.Align.CENTER)
        self.ethernet_button.connect("clicked", self._on_connect_ethernet)
        self.ethernet_row.add_suffix(self.ethernet_button)
        
        self.ethernet_group.add(self.ethernet_row)
        
        # Update connection status
        self._update_connection_status()
        self._update_ethernet_status()
    
    def _refresh_networks(self):
        """Refresh the list of available networks."""
        def scan_networks():
            networks = self.network_manager.scan_wifi_networks()
            GLib.idle_add(self._update_networks_list, networks)
        
        # Disable refresh button during scan
        self.refresh_button.set_sensitive(False)
        self.refresh_button.set_label("Scanning...")
        
        # Run scan in background thread
        thread = threading.Thread(target=scan_networks)
        thread.daemon = True
        thread.start()
    
    def _update_networks_list(self, networks: List[NetworkInfo]):
        """Update the networks list in the UI."""
        # Clear existing networks
        child = self.networks_listbox.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.networks_listbox.remove(child)
            child = next_child
        
        self._current_networks = networks
        
        if not networks:
            # Show "no networks found" message
            row = Adw.ActionRow()
            row.set_title("No networks found")
            row.set_subtitle("Make sure WiFi is enabled and try refreshing")
            self.networks_listbox.append(row)
        else:
            # Add network rows
            for network in networks:
                if network.network_type == NetworkType.WIFI:
                    row = NetworkListRow(network)
                    self.networks_listbox.append(row)
        
        # Re-enable refresh button
        self.refresh_button.set_sensitive(True)
        self.refresh_button.set_label("Refresh")
    
    def _on_refresh_networks(self, button):
        """Handle refresh networks button click."""
        self._refresh_networks()
    
    def _on_network_selected(self, listbox, row):
        """Handle network selection."""
        if isinstance(row, NetworkListRow):
            network = row.network_info
            self._connect_to_network(network)
    
    def _connect_to_network(self, network: NetworkInfo):
        """Connect to the selected network."""
        if network.network_type == NetworkType.WIFI:
            if network.security and network.security != "--":
                # Show password dialog
                dialog = PasswordDialog(self.get_root(), network.ssid)
                dialog.connect("response", lambda d, response: self._on_password_dialog_response(d, response, network))
                dialog.present()
            else:
                # Open network, connect directly
                self._perform_wifi_connection(network, None)
    
    def _on_password_dialog_response(self, dialog, response, network: NetworkInfo):
        """Handle password dialog response."""
        if response == "connect":
            password = dialog.get_password()
            if password:
                self._perform_wifi_connection(network, password)
        dialog.destroy()
    
    def _perform_wifi_connection(self, network: NetworkInfo, password: Optional[str]):
        """Perform WiFi connection in background thread."""
        def connect():
            result = self.network_manager.connect_to_wifi(network.ssid, password, network.device)
            GLib.idle_add(self._on_connection_result, result, network)
        
        # Show connecting status
        self.status_row.set_subtitle(f"Connecting to {network.ssid}...")
        self.status_icon.set_from_icon_name("network-wireless-acquiring-symbolic")
        
        thread = threading.Thread(target=connect)
        thread.daemon = True
        thread.start()
    
    def _on_connect_ethernet(self, button):
        """Handle ethernet connection button click."""
        ethernet_devices = self.network_manager.get_ethernet_devices()
        if ethernet_devices:
            device = ethernet_devices[0]  # Use first available ethernet device
            
            def connect():
                result = self.network_manager.connect_ethernet(device)
                GLib.idle_add(self._on_connection_result, result, None)
            
            # Show connecting status
            self.ethernet_row.set_subtitle(f"Connecting to {device}...")
            self.ethernet_button.set_sensitive(False)
            
            thread = threading.Thread(target=connect)
            thread.daemon = True
            thread.start()
    
    def _on_connection_result(self, result: ConnectionResult, network: Optional[NetworkInfo]):
        """Handle connection result."""
        if result.success:
            # Update status
            self._update_connection_status()
            self._update_ethernet_status()
            
            # Show success message
            if network and network.network_type == NetworkType.WIFI:
                self._show_toast(f"Connected to {network.ssid}")
            else:
                self._show_toast("Ethernet connected")
            
            # Call success callback if provided
            if self.on_connection_success:
                self.on_connection_success()
        else:
            # Show error message
            self._show_toast(f"Connection failed: {result.message}")
            self._update_connection_status()
            self._update_ethernet_status()
    
    def _on_test_connection(self, button):
        """Test internet connection."""
        def test():
            success, message = self.network_manager.validate_internet_connection()
            GLib.idle_add(self._on_test_result, success, message)
        
        self.test_button.set_sensitive(False)
        self.test_button.set_label("Testing...")
        
        thread = threading.Thread(target=test)
        thread.daemon = True
        thread.start()
    
    def _on_test_result(self, success: bool, message: str):
        """Handle connection test result."""
        self.test_button.set_sensitive(True)
        self.test_button.set_label("Test Connection")
        
        if success:
            self._show_toast("Internet connection verified")
            self.status_icon.set_from_icon_name("network-wireless-symbolic")
        else:
            self._show_toast(f"Connection test failed: {message}")
        
        self._update_connection_status()
    
    def _update_connection_status(self):
        """Update the connection status display."""
        def check_status():
            connections = self.network_manager.get_active_connections()
            status = self.network_manager.get_connection_status()
            GLib.idle_add(self._update_status_display, connections, status)
        
        thread = threading.Thread(target=check_status)
        thread.daemon = True
        thread.start()
    
    def _update_status_display(self, connections: List[dict], status: dict):
        """Update status display with connection information."""
        if connections:
            # Show active connections
            active_names = [conn['name'] for conn in connections]
            self.status_row.set_subtitle(f"Connected: {', '.join(active_names)}")
            self.status_icon.set_from_icon_name("network-wireless-symbolic")
        else:
            self.status_row.set_subtitle("Not connected")
            self.status_icon.set_from_icon_name("network-offline-symbolic")
    
    def _update_ethernet_status(self):
        """Update ethernet status display."""
        def check_ethernet():
            ethernet_status = self.network_manager.get_ethernet_status()
            ethernet_devices = self.network_manager.get_ethernet_devices()
            GLib.idle_add(self._update_ethernet_display, ethernet_status, ethernet_devices)
        
        thread = threading.Thread(target=check_ethernet)
        thread.daemon = True
        thread.start()
    
    def _update_ethernet_display(self, ethernet_status: dict, ethernet_devices: List[str]):
        """Update ethernet display with status information."""
        if not ethernet_devices:
            self.ethernet_row.set_subtitle("No ethernet devices found")
            self.ethernet_button.set_sensitive(False)
            return
        
        connected_devices = [dev for dev, state in ethernet_status.items() if state == "connected"]
        
        if connected_devices:
            self.ethernet_row.set_subtitle(f"Connected: {', '.join(connected_devices)}")
            self.ethernet_button.set_label("Disconnect")
            self.ethernet_button.set_sensitive(True)
        else:
            available_devices = [dev for dev in ethernet_devices if ethernet_status.get(dev, "disconnected") != "unavailable"]
            if available_devices:
                self.ethernet_row.set_subtitle(f"Available: {', '.join(available_devices)}")
                self.ethernet_button.set_label("Connect")
                self.ethernet_button.set_sensitive(True)
            else:
                self.ethernet_row.set_subtitle("No ethernet devices available")
                self.ethernet_button.set_sensitive(False)
    
    def _show_toast(self, message: str):
        """Show a toast notification."""
        # Try to find the parent window and show toast
        root = self.get_root()
        if isinstance(root, Adw.ApplicationWindow):
            toast = Adw.Toast.new(message)
            toast.set_timeout(3)
            # Note: This requires the parent window to have a toast overlay
            # The parent should handle this or we can emit a signal
            print(f"Toast: {message}")  # Fallback to console for now
    
    def has_internet_connection(self) -> bool:
        """Check if there's an active internet connection."""
        success, _ = self.network_manager.validate_internet_connection(timeout=5)
        return success
    
    def get_active_connections(self) -> List[dict]:
        """Get list of active network connections."""
        return self.network_manager.get_active_connections()


class NetworkConfigurationWindow(Adw.ApplicationWindow):
    """Standalone window for network configuration (for testing)."""
    
    def __init__(self, app):
        super().__init__(application=app)
        self.set_title("Network Configuration")
        self.set_default_size(600, 700)
        
        # Create header bar
        header_bar = Adw.HeaderBar()
        self.set_titlebar(header_bar)
        
        # Create toast overlay
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)
        
        # Create scrolled window
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.toast_overlay.set_child(scrolled)
        
        # Create network configuration GUI
        self.network_gui = NetworkConfigurationGUI(
            on_connection_success=self._on_connection_success
        )
        scrolled.set_child(self.network_gui)
    
    def _on_connection_success(self):
        """Handle successful network connection."""
        toast = Adw.Toast.new("Network connected successfully!")
        toast.set_timeout(3)
        self.toast_overlay.add_toast(toast)