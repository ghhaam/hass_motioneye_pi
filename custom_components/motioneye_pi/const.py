"""Konstanten der motionEye-Pi-Integration."""

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME, Platform

DOMAIN = "motioneye_pi"

# Zusatzangaben der Integration.
CONF_PRIVATE_KEY_PATH = "private_key_path"
CONF_SHUTDOWN_COMMAND = "shutdown_command"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_PORT = 22
DEFAULT_USERNAME = "pi"
DEFAULT_SHUTDOWN_COMMAND = "sudo shutdown now"
DEFAULT_SCAN_INTERVAL = 30
DEFAULT_CONNECT_TIMEOUT = 10.0

# Port der motionEye-Weboberfläche (für configuration_url des Geräts).
WEB_UI_PORT = 8765

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON]

MANUFACTURER = "Raspberry Pi"
