"""Base entity for Octavio."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MODELS
from .coordinator import OctavioCoordinator


class OctavioEntity(CoordinatorEntity[OctavioCoordinator]):
    """An entity bound to one key of the device state."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: OctavioCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self.key = key
        info = coordinator.info
        device_id = coordinator.config_entry.unique_id or coordinator.config_entry.entry_id
        self._attr_unique_id = f"{device_id}_{key}"
        connections = set()
        if info.get("mac"):
            connections.add((CONNECTION_NETWORK_MAC, info["mac"].lower()))
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            connections=connections,
            manufacturer="Octavio",
            model=MODELS.get(info.get("model", ""), "Bridge"),
            name=info.get("name") or "Octavio",
            serial_number=info.get("serial"),
            sw_version=info.get("firmware"),
        )

    @property
    def key_value(self) -> Any:
        """Current value of this entity's key (None if unknown)."""
        return (self.coordinator.data or {}).get(self.key)

    def localized(self, labels: dict[str, str]) -> str:
        """Label in the language set in Home Assistant, English otherwise."""
        language = (self.hass.config.language or "en").split("-")[0]
        return labels.get(language, labels["en"])

    @property
    def is_standby(self) -> bool:
        return (self.coordinator.data or {}).get("power") == "standby"
