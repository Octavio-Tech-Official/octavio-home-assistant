"""The Octavio integration: local control of the Octavio Bridge."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval

from .api import OctavioAuthError, OctavioClient, OctavioError
from .const import CONF_TOKEN, INFO_REFRESH_SECONDS
from .coordinator import OctavioCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.MEDIA_PLAYER,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]


@dataclass
class OctavioData:
    coordinator: OctavioCoordinator


type OctavioConfigEntry = ConfigEntry[OctavioData]


async def async_setup_entry(hass: HomeAssistant, entry: OctavioConfigEntry) -> bool:
    client = OctavioClient(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        entry.data.get(CONF_TOKEN),
    )
    try:
        info = await client.info()
        state = await client.state()
    except OctavioAuthError as err:
        raise ConfigEntryAuthFailed from err
    except OctavioError as err:
        raise ConfigEntryNotReady(str(err)) from err

    coordinator = OctavioCoordinator(hass, entry, client, info)
    coordinator.async_set_updated_data(state)
    entry.runtime_data = OctavioData(coordinator)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.start()
    entry.async_on_unload(
        async_track_time_interval(
            hass, coordinator.refresh_info, timedelta(seconds=INFO_REFRESH_SECONDS)
        )
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OctavioConfigEntry) -> bool:
    await entry.runtime_data.coordinator.stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
