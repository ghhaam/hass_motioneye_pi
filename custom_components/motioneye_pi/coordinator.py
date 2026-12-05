"""Aktualisierungskoordinator der Integration."""

import asyncio
from dataclasses import dataclass, replace
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import MotionEyePiClient, MotionEyePiAuthError, MotionEyePiError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


@dataclass
class MotionEyePiRuntimeData:
    """Client und Koordinator der Integration."""

    client: MotionEyePiClient
    coordinator: "MotionEyePiCoordinator"


type MotionEyePiConfigEntry = ConfigEntry[MotionEyePiRuntimeData]


@dataclass
class PiState:
    """Zustand des Pi: erreichbar und die zuletzt gelesenen Geräteangaben."""

    online: bool
    hostname: str | None
    model: str | None
    kernel: str | None
    mac: str


class MotionEyePiCoordinator(DataUpdateCoordinator[PiState]):
    """Prüft in festen Abständen, ob der Pi erreichbar ist, und liest seine Angaben."""

    def __init__(self, hass: HomeAssistant, config_entry: MotionEyePiConfigEntry, client: MotionEyePiClient) -> None:
        """Koordinator für einen Pi anlegen."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name="motionEye Pi",
            update_interval=timedelta(
                seconds=config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.client = client

    async def _async_update_data(self) -> PiState:
        """Eine Runde prüfen; Fehler als UpdateFailed bzw. ConfigEntryAuthFailed."""
        try:
            online = await asyncio.to_thread(self.client.is_online)
            info = await asyncio.to_thread(self.client.get_info) if online else None
        except MotionEyePiAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except MotionEyePiError as err:
            raise UpdateFailed(str(err)) from err

        previous = self.data
        if info is None:
            if previous is None:
                raise UpdateFailed("The Pi is offline.")
            return replace(previous, online=False)
        return PiState(
            online=True,
            hostname=info["hostname"],
            model=info["model"],
            kernel=info["kernel"],
            mac=info["mac"],
        )
