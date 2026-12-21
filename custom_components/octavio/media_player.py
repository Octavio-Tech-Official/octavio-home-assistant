"""Media player for the Octavio Bridge."""

from __future__ import annotations

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OctavioConfigEntry
from .const import MODIFIED_LABELS, PRESET_CUSTOM, PRESET_IDS, SOURCE_LABELS
from .entity import OctavioEntity

SOURCE_STREAM = "stream"

BASE_FEATURES = (
    MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.VOLUME_STEP
    | MediaPlayerEntityFeature.VOLUME_MUTE
)
TRANSPORT_FEATURES = (
    MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OctavioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([OctavioMediaPlayer(entry.runtime_data.coordinator, "player")])


class OctavioMediaPlayer(OctavioEntity, MediaPlayerEntity):
    """Power, volume, source, preset and now playing."""

    _attr_name = None  # the device name
    _attr_device_class = MediaPlayerDeviceClass.RECEIVER

    @property
    def _state(self) -> dict:
        return self.coordinator.data or {}

    @property
    def supported_features(self) -> MediaPlayerEntityFeature:
        features = BASE_FEATURES
        # Inputs and presets exist on the Bridge only.
        if self.coordinator.has_key("source"):
            features |= MediaPlayerEntityFeature.SELECT_SOURCE
        if self.coordinator.has_key("preset"):
            features |= MediaPlayerEntityFeature.SELECT_SOUND_MODE
        # Transport only applies to streaming; the Bridge refuses it on inputs.
        if self._state.get("source", SOURCE_STREAM) == SOURCE_STREAM:
            features |= TRANSPORT_FEATURES
        return features

    @property
    def state(self) -> MediaPlayerState | None:
        if self._state.get("power") == "standby":
            return MediaPlayerState.OFF
        return {
            "playing": MediaPlayerState.PLAYING,
            "paused": MediaPlayerState.PAUSED,
        }.get(self._state.get("playback"), MediaPlayerState.ON)

    @property
    def volume_level(self) -> float | None:
        volume = self._state.get("volume")
        return volume / 100 if isinstance(volume, int) else None

    @property
    def is_volume_muted(self) -> bool | None:
        mute = self._state.get("mute")
        return None if mute is None else mute == "on"

    # Sources: the names printed on the device, in the language of Home Assistant.

    def _source_name(self, source_id: str, default: str) -> str:
        labels = SOURCE_LABELS.get(source_id)
        return self.localized(labels) if labels else default

    @property
    def _sources(self) -> dict[str, str]:
        return {
            s["id"]: self._source_name(s["id"], s["name"])
            for s in self.coordinator.info.get("sources", [])
        }

    @property
    def source_list(self) -> list[str]:
        return list(self._sources.values())

    @property
    def source(self) -> str | None:
        source = self._state.get("source")
        if source is None:
            return None
        if source == SOURCE_STREAM:
            return self._source_name(SOURCE_STREAM, "Streaming")
        return self._sources.get(source, source)

    async def async_select_source(self, source: str) -> None:
        for source_id, name in self._sources.items():
            if name == source:
                await self.coordinator.command("source", source_id)
                return

    # Sound modes: the three presets, under the names given in the app.

    @property
    def sound_mode_list(self) -> list[str] | None:
        if not self.coordinator.has_key("preset"):
            return None
        modes = [self.coordinator.preset_name(p) for p in PRESET_IDS]
        # Shown only while settings differ from the presets; choosing it does nothing.
        if self._state.get("preset") == PRESET_CUSTOM:
            modes.append(self.localized(MODIFIED_LABELS))
        return modes

    @property
    def sound_mode(self) -> str | None:
        preset = self._state.get("preset")
        if preset == PRESET_CUSTOM:
            return self.localized(MODIFIED_LABELS)
        return self.coordinator.preset_name(preset) if preset in PRESET_IDS else None

    async def async_select_sound_mode(self, sound_mode: str) -> None:
        for preset in PRESET_IDS:
            if self.coordinator.preset_name(preset) == sound_mode:
                await self.coordinator.command("preset", preset)
                return

    # Now playing.

    @property
    def media_title(self) -> str | None:
        return self._state.get("media_title")

    @property
    def media_artist(self) -> str | None:
        return self._state.get("media_artist")

    @property
    def media_album_name(self) -> str | None:
        return self._state.get("media_album")

    @property
    def media_image_url(self) -> str | None:
        return self._state.get("media_artwork")

    @property
    def app_name(self) -> str | None:
        # On a physical input the service is the input itself, already in `source`.
        if self._state.get("source", SOURCE_STREAM) != SOURCE_STREAM:
            return None
        return self._state.get("media_service")

    # Commands.

    async def async_turn_on(self) -> None:
        await self.coordinator.command("power", "on")

    async def async_turn_off(self) -> None:
        await self.coordinator.command("power", "standby")

    async def async_set_volume_level(self, volume: float) -> None:
        await self.coordinator.command("volume", round(volume * 100))

    async def async_volume_up(self) -> None:
        await self.coordinator.command("volume", "up")

    async def async_volume_down(self) -> None:
        await self.coordinator.command("volume", "down")

    async def async_mute_volume(self, mute: bool) -> None:
        await self.coordinator.command("mute", "on" if mute else "off")

    async def async_media_play(self) -> None:
        await self.coordinator.command("playback", "play")

    async def async_media_pause(self) -> None:
        await self.coordinator.command("playback", "pause")

    async def async_media_next_track(self) -> None:
        await self.coordinator.command("playback", "next")

    async def async_media_previous_track(self) -> None:
        await self.coordinator.command("playback", "previous")
