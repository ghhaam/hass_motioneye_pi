"""Sensoren für den motionEye-Pi."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import MotionEyePiConfigEntry, MotionEyePiCoordinator
from .entity import MotionEyePiEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MotionEyePiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Den Online-Sensor anlegen."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities([MotionEyePiOnlineSensor(coordinator)])


class MotionEyePiOnlineSensor(MotionEyePiEntity, BinarySensorEntity):
    """Der Online-Zustand des Pi."""

    def __init__(self, coordinator: MotionEyePiCoordinator) -> None:
        """Sensor auf den Pi legen."""
        super().__init__(coordinator, "online")
        self._attr_name = "Online"
        self._attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
        self._attr_icon = "mdi:console-network"

    @property
    def is_on(self) -> bool | None:
        """Steht der SSH-Port des Pi?"""
        data = self.coordinator.data
        return data.online if data else None
