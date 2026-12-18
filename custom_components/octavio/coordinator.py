"""Live state of one Octavio Bridge, pushed over the WebSocket event stream."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api import OctavioAuthError, OctavioClient, OctavioConnectionError, OctavioError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

RETRY_MIN = 2
RETRY_MAX = 60


class OctavioCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Holds the device state; data is the flat key → value map of /v1/state."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: OctavioClient,
        info: dict[str, Any],
    ) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN)
        self.client = client
        self.info = info
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        """Start listening to the event stream."""
        self._task = self.config_entry.async_create_background_task(
            self.hass, self._listen(), f"{DOMAIN} events"
        )

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def _listen(self) -> None:
        delay = RETRY_MIN
        while True:
            try:
                async for msg in self.client.events():
                    delay = RETRY_MIN
                    await self._on_message(msg)
                err: Exception = OctavioConnectionError("event stream closed")
            except OctavioAuthError:
                self.config_entry.async_start_reauth(self.hass)
                return
            except OctavioError as err_:
                err = err_
            if self.last_update_success:
                _LOGGER.info("Lost connection to %s: %s", self.info.get("name"), err)
            self.async_set_update_error(err)
            await asyncio.sleep(delay)
            delay = min(delay * 2, RETRY_MAX)

    async def _on_message(self, msg: dict[str, Any]) -> None:
        if "state" in msg:
            self.async_set_updated_data(dict(msg["state"]))
        elif "key" in msg and self.data is not None:
            self.async_set_updated_data({**self.data, msg["key"]: msg["value"]})

    async def refresh_info(self, _now: Any = None) -> None:
        """Re-read names and icons: they can change in the app without any event."""
        try:
            info = await self.client.info()
        except OctavioError:
            return
        if info != self.info:
            self.info = info
            self.async_update_listeners()

    async def command(self, key: str, value: str | int) -> None:
        """Send a command; the event stream confirms it."""
        try:
            await self.client.set(key, value)
        except OctavioAuthError as err:
            raise ConfigEntryAuthFailed from err
        except OctavioError as err:
            raise HomeAssistantError(f"{key}: {err}") from err

    # Helpers for entities.

    def preset_name(self, preset_id: str) -> str:
        for preset in self.info.get("presets", []):
            if preset.get("id") == preset_id:
                return preset.get("name") or f"Preset {preset_id}"
        return f"Preset {preset_id}"

    def preset_icon(self, preset_id: str) -> str | None:
        for preset in self.info.get("presets", []):
            if preset.get("id") == preset_id:
                return preset.get("icon")
        return None

    def has_key(self, key: str) -> bool:
        """Keys depend on the service version on the device."""
        return any(k.get("key") == key for k in self.info.get("keys", []))
