"""Switches: spatial, night mode, loudness, room correction, power-on volume."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OctavioConfigEntry
from .entity import OctavioEntity

SOUND_SWITCHES = {
    "spatial": "mdi:surround-sound",
    "night": "mdi:weather-night",
    "loudness": "mdi:equalizer",
    "room_eq": "mdi:home-sound-out",
}
DEFAULT_POWER_ON_VOLUME = 30


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OctavioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    entities: list[SwitchEntity] = [
        OctavioSwitch(coordinator, key, icon)
        for key, icon in SOUND_SWITCHES.items()
        if coordinator.has_key(key)
    ]
    if coordinator.has_key("power_on_volume"):
        entities.append(OctavioKeepVolumeSwitch(coordinator, "power_on_volume_last"))
    async_add_entities(entities)


class OctavioSwitch(OctavioEntity, SwitchEntity):
    """An on/off key of the device."""

    def __init__(self, coordinator, key: str, icon: str) -> None:
        super().__init__(coordinator, key)
        self._attr_translation_key = key
        self._attr_icon = icon
        if key == "room_eq":
            self._attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool | None:
        return None if self.key_value is None else self.key_value == "on"

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.command(self.key, "on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.command(self.key, "off")


class OctavioKeepVolumeSwitch(OctavioEntity, SwitchEntity):
    """On: the device wakes up at the volume it had before standby."""

    _attr_translation_key = "power_on_volume_last"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:volume-source"

    @property
    def _power_on(self) -> Any:
        return (self.coordinator.data or {}).get("power_on_volume")

    @property
    def is_on(self) -> bool | None:
        return None if self._power_on is None else self._power_on == "last"

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.command("power_on_volume", "last")

    async def async_turn_off(self, **kwargs: Any) -> None:
        volume = (self.coordinator.data or {}).get("volume")
        if not isinstance(volume, int):
            volume = DEFAULT_POWER_ON_VOLUME
        await self.coordinator.command("power_on_volume", volume)
