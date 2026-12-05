"""motionEye Pi — Integration für Home Assistant."""

import logging

from homeassistant.core import HomeAssistant

from .client import MotionEyePiClient
from .const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_PRIVATE_KEY_PATH,
    CONF_SHUTDOWN_COMMAND,
    CONF_USERNAME,
    PLATFORMS,
)
from .coordinator import MotionEyePiConfigEntry, MotionEyePiCoordinator, MotionEyePiRuntimeData

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: MotionEyePiConfigEntry) -> bool:
    """Client und Koordinator anlegen und die Plattformen laden."""
    client = MotionEyePiClient(
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
        entry.data[CONF_PRIVATE_KEY_PATH],
        entry.data[CONF_SHUTDOWN_COMMAND],
    )
    coordinator = MotionEyePiCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = MotionEyePiRuntimeData(client, coordinator)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    _LOGGER.debug(
        "motionEye-Pi %s eingerichtet (%s), Shutdown-Befehl: %s",
        entry.data[CONF_HOST],
        "online" if coordinator.data.online else "offline",
        entry.data[CONF_SHUTDOWN_COMMAND],
    )
    return True


async def _async_update_listener(hass: HomeAssistant, entry: MotionEyePiConfigEntry) -> None:
    """Mit geänderten Intervall- und Befehlsoptionen umgehen."""
    # Intervall und Befehl gehören zu Client und Koordinator; am einfachsten neu laden.
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MotionEyePiConfigEntry) -> bool:
    """Plattformen entfernen."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        entry.runtime_data.client.close()
    return unload_ok
