"""Config flow: discovered on the network (mDNS) or added by IP address."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import OctavioAuthError, OctavioClient, OctavioError
from .const import CONF_TOKEN, DEFAULT_PORT, DOMAIN, MODELS


def device_id(info: dict[str, Any]) -> str | None:
    """Same identifier as the mDNS TXT "id": serial number, else MAC address."""
    return info.get("serial") or (info.get("mac") or "").lower() or None


class OctavioConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._port = DEFAULT_PORT
        self._name: str | None = None

    async def _fetch_info(
        self, host: str, port: int, token: str | None
    ) -> tuple[dict[str, Any] | None, str | None]:
        client = OctavioClient(async_get_clientsession(self.hass), host, port, token)
        try:
            return await client.info(), None
        except OctavioAuthError:
            return None, "invalid_auth"
        except OctavioError:
            return None, "cannot_connect"

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input.get(CONF_TOKEN) or None
            info, error = await self._fetch_info(
                user_input[CONF_HOST], user_input[CONF_PORT], token
            )
            if info is not None:
                await self.async_set_unique_id(device_id(info))
                self._abort_if_unique_id_configured(
                    updates={CONF_HOST: user_input[CONF_HOST], CONF_PORT: user_input[CONF_PORT]}
                )
                return self._create(info, user_input[CONF_HOST], user_input[CONF_PORT], token)
            errors["base"] = error or "cannot_connect"
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
                vol.Optional(CONF_TOKEN): str,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        props = discovery_info.properties
        if props.get("model") not in MODELS:
            return self.async_abort(reason="not_supported")
        self._host = discovery_info.host
        await self.async_set_unique_id(props.get("id"))
        self._abort_if_unique_id_configured(updates={CONF_HOST: self._host})
        # The service announces the text port; HTTP is on the default port.
        self._name = discovery_info.name.split(".")[0]
        self.context["title_placeholders"] = {"name": self._name}
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        assert self._host is not None
        if user_input is not None:
            token = user_input.get(CONF_TOKEN) or None
            info, error = await self._fetch_info(self._host, self._port, token)
            if info is not None:
                return self._create(info, self._host, self._port, token)
            errors["base"] = error or "cannot_connect"
        return self.async_show_form(
            step_id="discovery_confirm",
            data_schema=vol.Schema({vol.Optional(CONF_TOKEN): str}),
            description_placeholders={"name": self._name or self._host},
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = user_input.get(CONF_TOKEN) or None
            info, error = await self._fetch_info(
                entry.data[CONF_HOST], entry.data[CONF_PORT], token
            )
            if info is not None:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: token}
                )
            errors["base"] = error or "cannot_connect"
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Optional(CONF_TOKEN): str}),
            errors=errors,
        )

    def _create(
        self, info: dict[str, Any], host: str, port: int, token: str | None
    ) -> ConfigFlowResult:
        data = {CONF_HOST: host, CONF_PORT: port}
        if token:
            data[CONF_TOKEN] = token
        model = MODELS.get(info.get("model", ""), "Bridge")
        return self.async_create_entry(title=info.get("name") or f"Octavio {model}", data=data)
