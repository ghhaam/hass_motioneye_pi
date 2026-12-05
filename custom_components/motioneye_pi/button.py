"""Den Knopf zum Herunterfahren des motionEye-Pi."""

import asyncio
from dataclasses import replace

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .client import MotionEyePiError
from .coordinator import MotionEyePiConfigEntry, MotionEyePiCoordinator
from .entity import MotionEyePiEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MotionEyePiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Den Shutdown-Knopf anlegen."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities([MotionEyePiShutdownButton(coordinator)])


class MotionEyePiShutdownButton(MotionEyePiEntity, ButtonEntity):
    """Der Knopf, der den Pi herunterfährt."""

    def __init__(self, coordinator: MotionEyePiCoordinator) -> None:
        """Knopf auf den Pi legen."""
        super().__init__(coordinator, "shutdown")
        self._attr_name = "Shut down"
        self._attr_icon = "mdi:power"

    async def async_press(self) -> None:
        """Den Shutdown-Befehl über SSH senden."""
        data = self.coordinator.data
        if data is None or not data.online:
            raise HomeAssistantError("The Raspberry Pi is offline.")
        client = self.coordinator.client
        try:
            await asyncio.to_thread(client.shutdown)
        except MotionEyePiError as err:
            raise HomeAssistantError(str(err)) from err
        # Der Pi geht in den nächsten Sekunden aus; als offline merken.
        self.coordinator.async_set_updated_data(replace(data, online=False))
