"""
Network configuration screen for the Arch GUI Installer.

Provides WiFi and Ethernet configuration as the first step in the installation process.
"""

import gi
import logging
from typing import Dict, Any, Optional, List
import threading
import time

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, GLib, GObject

from .base_screen import BaseScreen
from ...network.manager import NetworkManager, NetworkInfo, ConnectionResult, NetworkType

logger = logging.getLogger(__name__)


class NetworkScreen(BaseScreen):
    """Network configuration screen - first screen in the installer workflow"""
    
    def __init__(self, screen_manager, config_data: Dict[str, Any]):
        super().__init__(screen_manager, config_data)
        self.network_manager = NetworkManager()
        self.wifi_networks: List[NetworkInfo] = []
        self.selected_network: Optional[NetworkInfo] = None
        self.connection_in_progress = False
        
        # UI components
        self.wifi_list = None
        self.ethernet_status_label = None
        self.connection_status_label = None
        self.password_entry = None
        self.connect_button = None
        self.skip_button = None
        self.refresh_button = None
        self.spinner = None
        
    def get_screen_id(self) -> str:
        return "network"
    
    def create_content(self) -> Gtk.Widget:
        """Create the network configuration interface"""
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main_box.set_spacing(20)
        main_box.set_margin_top(40)
        main_box.set_margin_bottom(40)
        main_box.set_margin_start(40)
        main_box.set_margin_end(40)
        
        # Title
        title = Gtk.Label(label="Network Configuration")
        title.add_css_class("installer-title")
        main_box.append(title)
        
        # Subtitle
        subtitle = Gtk.Label(label="Configure your network connection to continue with the installation")
        subtitle.add_css_class("installer-subtitle")
        subtitle.set_wrap(True)
        main_box.append(subtitle)
        
        # Create scrolled window for content
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        
        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content_box.set_spacing(20)
        scrolled.set_child(content_box)
        
        # Ethernet section
        ethernet_card = self.create_ethernet_section()
        content_box.append(ethernet_card)
        
        # WiFi section
        wifi_card = self.create_wifi_section()
        content_box.append(wifi_card)
        
        main_box.append(scrolled)
        
        # Navigation buttons
        nav_buttons = self.create_navigation_buttons(
            show_back=False,  # First screen, no back button
            next_label="Continue",
            next_callback=self.on_continue_clicked
        )
        
        # Add skip button
        skip_button = Gtk.Button(label="Skip Network Setup")
        skip_button.add_css_class("installer-button")
        skip_button.connect("clicked", self.on_skip_clicked)
        nav_buttons.prepend(skip_button)
        self.skip_button = skip_button
        
        main_box.append(nav_buttons)
        
        # Start initial network scan
        GLib.idle_add(self.refresh_network_info)
        
        return main_box
    
    def create_ethernet_section(self) -> Gtk.Widget:
        """Create ethernet configuration section"""
        card = Adw.PreferencesGroup()
        card.set_title("Ethernet Connection")
        card.set_description("Wired network connection")
        
        # Ethernet status row
        ethernet_row = Adw.ActionRow()
        ethernet_row.set_title("Ethernet Status")
        
        self.ethernet_status_label = Gtk.Label(label="Checking...")
        self.ethernet_status_label.add_css_class("dim-label")
        ethernet_row.add_suffix(self.ethernet_status_label)
        
        card.add(ethernet_row)
        
        return card
    
    def create_wifi_section(self) -> Gtk.Widget:
        """Create WiFi configuration section"""
        card = Adw.PreferencesGroup()
        card.set_title("WiFi Networks")
        card.set_description("Available wireless networks")
        
        # Refresh button row
        refresh_row = Adw.ActionRow()
        refresh_row.set_title("Scan for Networks")
        
        self.refresh_button = Gtk.Button(label="Refresh")
        self.refresh_button.add_css_class("installer-button")
        self.refresh_button.connect("clicked", self.on_refresh_clicked)
        refresh_row.add_suffix(self.refresh_button)
        
        self.spinner = Gtk.Spinner()
        refresh_row.add_suffix(self.spinner)
        
        card.add(refresh_row)
        
        # WiFi networks list
        self.wifi_list = Gtk.ListBox()
        self.wifi_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.wifi_list.connect("row-selected", self.on_wifi_selected)
        self.wifi_list.add_css_class("boxed-list")
        
        card.add(self.wifi_list)
        
        # Password entry (initially hidden)
        self.password_entry = Gtk.PasswordEntry()
        self.password_entry.set_placeholder_text("Enter WiFi password")
        self.password_entry.set_visible(False)
        self.password_entry.connect("activate", self.on_connect_clicked)
        
        password_row = Adw.ActionRow()
        password_row.set_title("WiFi Password")
        password_row.add_suffix(self.password_entry)
        password_row.set_visible(False)
        self.password_row = password_row
        
        card.add(password_row)
        
        # Connect button
        connect_row = Adw.ActionRow()
        connect_row.set_title("Connection")
        
        self.connect_button = Gtk.Button(label="Connect")
        self.connect_button.add_css_class("installer-button")
        self.connect_button.add_css_class("suggested-action")
        self.connect_button.connect("clicked", self.on_connect_clicked)
        self.connect_button.set_sensitive(False)
        connect_row.add_suffix(self.connect_button)
        
        self.connection_status_label = Gtk.Label(label="")
        self.connection_status_label.add_css_class("dim-label")
        connect_row.add_suffix(self.connection_status_label)
        
        card.add(connect_row)
        
        return card
    
    def refresh_network_info(self):
        """Refresh network information in a background thread"""
        if self.connection_in_progress:
            return
        
        self.spinner.start()
        self.refresh_button.set_sensitive(False)
        
        def scan_networks():
            try:
                # Check ethernet status
                ethernet_status = self.network_manager.get_ethernet_status()
                
                # Scan WiFi networks
                wifi_networks = self.network_manager.scan_wifi_networks()
                
                # Update UI on main thread
                GLib.idle_add(self.update_network_ui, ethernet_status, wifi_networks)
                
            except Exception as e:
                logger.error(f"Error scanning networks: {e}")
                GLib.idle_add(self.show_scan_error, str(e))
        
        thread = threading.Thread(target=scan_networks, daemon=True)
        thread.start()
    
    def update_network_ui(self, ethernet_status: Dict[str, str], wifi_networks: List[NetworkInfo]):
        """Update the network UI with scan results"""
        try:
            # Update ethernet status
            if ethernet_status:
                connected_ethernet = [dev for dev, state in ethernet_status.items() if state == "connected"]
                if connected_ethernet:
                    self.ethernet_status_label.set_text(f"Connected ({connected_ethernet[0]})")
                    self.ethernet_status_label.add_css_class("success")
                    self.config_data["network_connected"] = True
                    self.config_data["network_type"] = "ethernet"
                else:
                    available_ethernet = [dev for dev, state in ethernet_status.items() if state in ["disconnected", "unavailable"]]
                    if available_ethernet:
                        self.ethernet_status_label.set_text("Available but not connected")
                    else:
                        self.ethernet_status_label.set_text("No ethernet devices found")
            else:
                self.ethernet_status_label.set_text("No ethernet devices found")
            
            # Update WiFi networks list
            self.wifi_networks = wifi_networks
            
            # Clear existing WiFi list
            while True:
                row = self.wifi_list.get_first_child()
                if row is None:
                    break
                self.wifi_list.remove(row)
            
            # Add WiFi networks to list
            for network in wifi_networks:
                row = self.create_wifi_row(network)
                self.wifi_list.append(row)
            
            if not wifi_networks:
                no_networks_row = Gtk.ListBoxRow()
                no_networks_label = Gtk.Label(label="No WiFi networks found")
                no_networks_label.add_css_class("dim-label")
                no_networks_label.set_margin_top(10)
                no_networks_label.set_margin_bottom(10)
                no_networks_row.set_child(no_networks_label)
                self.wifi_list.append(no_networks_row)
            
        except Exception as e:
            logger.error(f"Error updating network UI: {e}")
            self.show_error_dialog(f"Error updating network information: {e}")
        finally:
            self.spinner.stop()
            self.refresh_button.set_sensitive(True)
    
    def create_wifi_row(self, network: NetworkInfo) -> Gtk.ListBoxRow:
        """Create a row for a WiFi network"""
        row = Gtk.ListBoxRow()
        row.network_info = network  # Store network info in row
        
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        box.set_spacing(12)
        box.set_margin_top(8)
        box.set_margin_bottom(8)
        box.set_margin_start(12)
        box.set_margin_end(12)
        
        # Network name
        name_label = Gtk.Label(label=network.ssid)
        name_label.set_halign(Gtk.Align.START)
        name_label.set_hexpand(True)
        box.append(name_label)
        
        # Security indicator
        if network.security and network.security != "--":
            security_icon = Gtk.Image.new_from_icon_name("network-wireless-encrypted-symbolic")
            box.append(security_icon)
        
        # Signal strength
        signal_label = Gtk.Label(label=f"{network.signal_strength}%")
        signal_label.add_css_class("dim-label")
        box.append(signal_label)
        
        row.set_child(box)
        return row
    
    def show_scan_error(self, error_message: str):
        """Show error when network scan fails"""
        self.spinner.stop()
        self.refresh_button.set_sensitive(True)
        self.show_error_dialog(f"Failed to scan networks: {error_message}")
    
    def on_refresh_clicked(self, button):
        """Handle refresh button click"""
        self.refresh_network_info()
    
    def on_wifi_selected(self, listbox, row):
        """Handle WiFi network selection"""
        if row and hasattr(row, 'network_info'):
            self.selected_network = row.network_info
            
            # Show password entry if network is secured
            needs_password = (self.selected_network.security and 
                            self.selected_network.security not in ["--", ""])
            
            self.password_row.set_visible(needs_password)
            self.password_entry.set_visible(needs_password)
            
            if needs_password:
                self.password_entry.grab_focus()
            
            self.connect_button.set_sensitive(True)
            self.connection_status_label.set_text("")
    
    def on_connect_clicked(self, button):
        """Handle connect button click"""
        if not self.selected_network or self.connection_in_progress:
            return
        
        self.connection_in_progress = True
        self.connect_button.set_sensitive(False)
        self.connection_status_label.set_text("Connecting...")
        
        password = self.password_entry.get_text() if self.password_entry.get_visible() else None
        
        def connect_to_network():
            try:
                result = self.network_manager.connect_to_wifi(
                    self.selected_network.ssid,
                    password,
                    self.selected_network.device
                )
                
                GLib.idle_add(self.handle_connection_result, result)
                
            except Exception as e:
                logger.error(f"Error connecting to network: {e}")
                GLib.idle_add(self.handle_connection_error, str(e))
        
        thread = threading.Thread(target=connect_to_network, daemon=True)
        thread.start()
    
    def handle_connection_result(self, result: ConnectionResult):
        """Handle connection attempt result"""
        self.connection_in_progress = False
        self.connect_button.set_sensitive(True)
        
        if result.success:
            self.connection_status_label.set_text("Connected!")
            self.connection_status_label.add_css_class("success")
            
            # Update config
            self.config_data["network_connected"] = True
            self.config_data["network_type"] = "wifi"
            self.config_data["network_ssid"] = self.selected_network.ssid
            
            # Test internet connectivity
            self.test_internet_connectivity()
            
        else:
            self.connection_status_label.set_text("Connection failed")
            self.connection_status_label.add_css_class("error")
            self.show_error_dialog(result.message)
    
    def handle_connection_error(self, error_message: str):
        """Handle connection error"""
        self.connection_in_progress = False
        self.connect_button.set_sensitive(True)
        self.connection_status_label.set_text("Connection error")
        self.connection_status_label.add_css_class("error")
        self.show_error_dialog(f"Connection error: {error_message}")
    
    def test_internet_connectivity(self):
        """Test internet connectivity after connection"""
        def test_connectivity():
            try:
                has_internet, message = self.network_manager.validate_internet_connection()
                GLib.idle_add(self.handle_connectivity_result, has_internet, message)
            except Exception as e:
                GLib.idle_add(self.handle_connectivity_result, False, str(e))
        
        thread = threading.Thread(target=test_connectivity, daemon=True)
        thread.start()
    
    def handle_connectivity_result(self, has_internet: bool, message: str):
        """Handle internet connectivity test result"""
        if has_internet:
            self.config_data["internet_connected"] = True
            self.connection_status_label.set_text("Connected with internet access")
        else:
            self.config_data["internet_connected"] = False
            self.connection_status_label.set_text("Connected but no internet")
            self.show_info_dialog("Limited Connectivity", 
                                "Network connected but internet access could not be verified. "
                                "You may continue with the installation.")
    
    def on_continue_clicked(self, button):
        """Handle continue button click"""
        # Check if we have any network connection
        network_connected = self.config_data.get("network_connected", False)
        
        if not network_connected:
            # Show confirmation dialog for continuing without network
            dialog = Adw.MessageDialog(
                transient_for=self.screen_manager.window,
                heading="No Network Connection",
                body="You haven't configured a network connection. Some installation features may not work properly. Do you want to continue anyway?"
            )
            dialog.add_response("cancel", "Go Back")
            dialog.add_response("continue", "Continue Without Network")
            dialog.set_response_appearance("continue", Adw.ResponseAppearance.DESTRUCTIVE)
            dialog.connect("response", self.on_no_network_response)
            dialog.present()
        else:
            # Proceed to next screen
            self.screen_manager.show_screen("welcome")
    
    def on_no_network_response(self, dialog, response):
        """Handle response to no network dialog"""
        if response == "continue":
            self.config_data["network_skipped"] = True
            self.screen_manager.show_screen("welcome")
        # If cancel, just close dialog and stay on network screen
    
    def on_skip_clicked(self, button):
        """Handle skip network setup button"""
        self.config_data["network_skipped"] = True
        self.config_data["network_connected"] = False
        self.screen_manager.show_screen("welcome")
    
    def validate_input(self) -> tuple[bool, str]:
        """Validate network configuration"""
        # Network configuration is optional, so always valid
        return True, ""
    
    def on_screen_shown(self):
        """Called when screen becomes visible"""
        super().on_screen_shown()
        # Refresh network info when screen is shown
        if not self.connection_in_progress:
            GLib.idle_add(self.refresh_network_info)