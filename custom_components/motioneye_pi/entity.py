"""Gemeinsame Basis aller Entitäten dieser Integration."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, WEB_UI_PORT
from .coordinator import MotionEyePiCoordinator


class MotionEyePiEntity(CoordinatorEntity[MotionEyePiCoordinator]):
    """Entity, die am motionEye-Pi hängt."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MotionEyePiCoordinator, key: str) -> None:
        """Schlüssel und Gerät für diese Entity setzen."""
        super().__init__(coordinator)
        data = coordinator.data
        mac = data.mac if data else coordinator.config_entry.unique_id
        self._attr_unique_id = f"{mac}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, mac)},
            name=data.hostname if data and data.hostname else "motionEye Pi",
            manufacturer=MANUFACTURER,
            model=data.model if data else None,
            sw_version=data.kernel if data else None,
            serial_number=mac,
            configuration_url=f"http://{coordinator.client.host}:{WEB_UI_PORT}/",
        )
