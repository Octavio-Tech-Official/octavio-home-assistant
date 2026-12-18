"""Client for the Octavio Bridge IP control API (PROTOCOL.md, API v1)."""

from __future__ import annotations

from collections.abc import AsyncIterator
import json
from typing import Any

import aiohttp

TIMEOUT = aiohttp.ClientTimeout(total=30)


class OctavioError(Exception):
    """Base error."""


class OctavioConnectionError(OctavioError):
    """The device cannot be reached."""


class OctavioAuthError(OctavioError):
    """Token missing or wrong."""


class OctavioCommandError(OctavioError):
    """The device refused a command."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


class OctavioClient:
    """HTTP and WebSocket client for one device."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        token: str | None = None,
    ) -> None:
        self._session = session
        self._base = f"http://{host}:{port}/v1"
        self._headers = {"Authorization": f"Bearer {token}"} if token else {}

    async def _request(self, method: str, path: str, body: Any = None) -> dict[str, Any]:
        try:
            async with self._session.request(
                method,
                self._base + path,
                json=body,
                headers=self._headers,
                timeout=TIMEOUT,
            ) as resp:
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, json.JSONDecodeError) as err:
            raise OctavioConnectionError(str(err)) from err
        if isinstance(data, dict) and data.get("ok") is False:
            error = data.get("error") or {}
            code = error.get("code", "failed")
            if code == "unauthorized":
                raise OctavioAuthError(error.get("message", ""))
            raise OctavioCommandError(code, error.get("message", ""))
        if not isinstance(data, dict):
            raise OctavioConnectionError("unexpected answer")
        return data

    async def info(self) -> dict[str, Any]:
        """Identity, keys, source and preset names."""
        return await self._request("GET", "/info")

    async def state(self) -> dict[str, Any]:
        """Full current state."""
        return await self._request("GET", "/state")

    async def set(self, key: str, value: str | int) -> dict[str, Any]:
        """Write one key; returns the state read back."""
        data = await self._request("PUT", f"/{key}", {"value": str(value)})
        return data.get("state", {})

    async def events(self) -> AsyncIterator[dict[str, Any]]:
        """Yield the initial state, then every change, until the link drops."""
        try:
            async with self._session.ws_connect(
                self._base + "/events", headers=self._headers, heartbeat=30
            ) as ws:
                async for msg in ws:
                    if msg.type != aiohttp.WSMsgType.TEXT:
                        break
                    yield json.loads(msg.data)
        except aiohttp.WSServerHandshakeError as err:
            if err.status == 401:
                raise OctavioAuthError("invalid token") from err
            raise OctavioConnectionError(str(err)) from err
        except (aiohttp.ClientError, TimeoutError) as err:
            raise OctavioConnectionError(str(err)) from err
