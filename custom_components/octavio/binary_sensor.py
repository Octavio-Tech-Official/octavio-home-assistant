"""Binary sensor: problem reported by the device (health = fault)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OctavioConfigEntry
from .entity import OctavioEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OctavioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    if coordinator.has_key("health"):
        async_add_entities([OctavioHealth(coordinator, "health")])


class OctavioHealth(OctavioEntity, BinarySensorEntity):
    """On when an internal subsystem of the device does not answer."""

    _attr_translation_key = "health"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool | None:
        return None if self.key_value is None else self.key_value == "fault"
