"""Sensor: format of the signal received on the optical input."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OctavioConfigEntry
from .entity import OctavioEntity

FORMATS = ["none", "pcm", "ac3", "ac3_stereo"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OctavioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    if coordinator.has_key("input_format"):
        async_add_entities([OctavioInputFormat(coordinator, "input_format")])


class OctavioInputFormat(OctavioEntity, SensorEntity):
    _attr_translation_key = "input_format"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = FORMATS
    _attr_icon = "mdi:waveform"

    @property
    def native_value(self) -> str | None:
        return self.key_value if self.key_value in FORMATS else None
