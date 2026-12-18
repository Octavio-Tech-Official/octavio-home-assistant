"""Buttons: one per preset, with the name and icon chosen in the app."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OctavioConfigEntry
from .const import DEFAULT_PRESET_ICON, PRESET_ICONS, PRESET_IDS
from .entity import OctavioEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OctavioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    if coordinator.has_key("preset"):
        async_add_entities(OctavioPresetButton(coordinator, p) for p in PRESET_IDS)


class OctavioPresetButton(OctavioEntity, ButtonEntity):
    """Load a preset (wakes the device if needed)."""

    def __init__(self, coordinator, preset_id: str) -> None:
        super().__init__(coordinator, f"preset_{preset_id}")
        self.preset_id = preset_id

    @property
    def name(self) -> str:
        return self.coordinator.preset_name(self.preset_id)

    @property
    def icon(self) -> str:
        return PRESET_ICONS.get(self.coordinator.preset_icon(self.preset_id), DEFAULT_PRESET_ICON)

    async def async_press(self) -> None:
        await self.coordinator.command("preset", self.preset_id)
