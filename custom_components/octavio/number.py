"""Numbers: maximum volume and power-on volume."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OctavioConfigEntry
from .entity import OctavioEntity

NUMBERS = {"max_volume": "mdi:volume-high", "power_on_volume": "mdi:volume-medium"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OctavioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        OctavioNumber(coordinator, key, icon)
        for key, icon in NUMBERS.items()
        if coordinator.has_key(key)
    )


class OctavioNumber(OctavioEntity, NumberEntity):
    """A 0-100 volume setting."""

    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, key: str, icon: str) -> None:
        super().__init__(coordinator, key)
        self._attr_translation_key = key
        self._attr_icon = icon

    @property
    def native_value(self) -> float | None:
        # power_on_volume also reads "last" or "limit": no fixed value then.
        return self.key_value if isinstance(self.key_value, int) else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.command(self.key, round(value))
