"""Selects: active preset, preset at power-up, preset per input, spatial algorithm."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OctavioConfigEntry
from .const import (
    AUTO_PRESET_SOURCES,
    DEFAULT_PRESET_ICON,
    MODIFIED_LABELS,
    PRESET_CUSTOM,
    PRESET_ICONS,
    PRESET_IDS,
    PRESET_NONE,
)
from .entity import OctavioEntity

# "No preset": options mix it with free preset names, so Home Assistant cannot
# translate them; the label follows the language set in Home Assistant.
NONE_LABELS = {
    "de": "Keins",
    "en": "None",
    "es": "Ninguno",
    "fr": "Aucun",
    "it": "Nessuno",
    "nl": "Geen",
    "pl": "Brak",
    "pt": "Nenhum",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OctavioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    entities: list[SelectEntity] = []
    if coordinator.has_key("preset"):
        entities.append(OctavioPresetSelect(coordinator, "preset"))
    keys = ["boot_preset"] + [f"auto_preset_{s}" for s in AUTO_PRESET_SOURCES]
    entities += [
        OctavioPresetSetting(coordinator, key) for key in keys if coordinator.has_key(key)
    ]
    if coordinator.has_key("spatial_algorithm"):
        if _thx_available(coordinator):
            entities.append(OctavioSpatialAlgorithmSelect(coordinator, "spatial_algorithm"))
        else:
            _add_when_thx_available(entry, coordinator, async_add_entities)
    async_add_entities(entities)


def _thx_available(coordinator) -> bool:
    return (coordinator.data or {}).get("thx_available") == "yes"


def _add_when_thx_available(entry, coordinator, async_add_entities) -> None:
    """THX can be enabled at any time: show the choice as soon as it is."""

    added = False

    @callback
    def _check() -> None:
        nonlocal added
        if not added and _thx_available(coordinator):
            added = True
            async_add_entities([OctavioSpatialAlgorithmSelect(coordinator, "spatial_algorithm")])

    entry.async_on_unload(coordinator.async_add_listener(_check))


class OctavioPresetSelect(OctavioEntity, SelectEntity):
    """Active preset; its icon follows the preset."""

    _attr_translation_key = "preset"

    @property
    def options(self) -> list[str]:
        options = [self.coordinator.preset_name(p) for p in PRESET_IDS]
        # Shown only while settings differ from the presets; choosing it does nothing.
        if self.key_value == PRESET_CUSTOM:
            options.append(self.localized(MODIFIED_LABELS))
        return options

    @property
    def current_option(self) -> str | None:
        if self.key_value == PRESET_CUSTOM:
            return self.localized(MODIFIED_LABELS)
        return self.coordinator.preset_name(self.key_value) if self.key_value in PRESET_IDS else None

    @property
    def icon(self) -> str:
        if self.key_value in PRESET_IDS:
            return PRESET_ICONS.get(self.coordinator.preset_icon(self.key_value), DEFAULT_PRESET_ICON)
        return DEFAULT_PRESET_ICON

    async def async_select_option(self, option: str) -> None:
        for preset in PRESET_IDS:
            if self.coordinator.preset_name(preset) == option:
                await self.coordinator.command("preset", preset)
                return


class OctavioPresetSetting(OctavioEntity, SelectEntity):
    """A preset choice that can also be "none" (boot_preset, auto_preset_*)."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:playlist-play"

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._attr_translation_key = key

    @property
    def _none_label(self) -> str:
        return self.localized(NONE_LABELS)

    @property
    def options(self) -> list[str]:
        return [self._none_label] + [self.coordinator.preset_name(p) for p in PRESET_IDS]

    @property
    def current_option(self) -> str | None:
        if self.key_value == PRESET_NONE:
            return self._none_label
        return self.coordinator.preset_name(self.key_value) if self.key_value in PRESET_IDS else None

    async def async_select_option(self, option: str) -> None:
        value = PRESET_NONE
        for preset in PRESET_IDS:
            if self.coordinator.preset_name(preset) == option:
                value = preset
        await self.coordinator.command(self.key, value)


class OctavioSpatialAlgorithmSelect(OctavioEntity, SelectEntity):
    """Spatial engine of the active preset; THX only where the device allows it."""

    _attr_translation_key = "spatial_algorithm"
    _attr_icon = "mdi:surround-sound-7-1"
    _attr_options = ["ircam", "thx"]

    @property
    def available(self) -> bool:
        # Kept once shown; unavailable if THX is disabled again.
        return super().available and _thx_available(self.coordinator)

    @property
    def current_option(self) -> str | None:
        return self.key_value if self.key_value in self._attr_options else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.command(self.key, option)
