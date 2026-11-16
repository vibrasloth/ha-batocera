"""Minimal async client for the Batocera EmulationStation HTTP API (port 1234)."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import aiohttp

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=10)


class BatoceraError(Exception):
    """Base error."""


class BatoceraConnectionError(BatoceraError):
    """Batocera could not be reached."""


class BatoceraForbiddenError(BatoceraError):
    """Batocera refused the request (PublicWebAccess disabled)."""


class BatoceraApi:
    """Talks to EmulationStation's built-in web server.

    Note: several endpoints use HTTP 201 to signal a "negative" answer
    (no game running / not idle), so status codes are checked explicitly.
    """

    def __init__(self, session: aiohttp.ClientSession, host: str, port: int) -> None:
        self._session = session
        self.host = host
        self.port = port

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def media_url(self, relative: str | None) -> str | None:
        """Turn a relative media path from the API into an absolute URL."""
        if not relative:
            return None
        if relative.startswith(("http://", "https://")):
            return relative
        return f"{self.base_url}/{relative.lstrip('/')}"

    async def _request(
        self, method: str, path: str, body: str | None = None
    ) -> tuple[int, str]:
        url = f"{self.base_url}{path}"
        try:
            async with self._session.request(
                method,
                url,
                data=body.encode("utf-8") if body is not None else None,
                headers={"Content-Type": "text/plain; charset=utf-8"} if body is not None else None,
                timeout=REQUEST_TIMEOUT,
            ) as resp:
                text = await resp.text(errors="replace")
                if resp.status == 403:
                    raise BatoceraForbiddenError(
                        "Access forbidden - enable PublicWebAccess on Batocera"
                    )
                if resp.status >= 400:
                    raise BatoceraError(f"{method} {path} returned HTTP {resp.status}")
                return resp.status, text
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise BatoceraConnectionError(f"Error talking to {url}: {err}") from err

    async def _get_json(self, path: str) -> tuple[int, Any]:
        status, text = await self._request("GET", path)
        try:
            return status, json.loads(text) if text.strip() else None
        except ValueError as err:
            raise BatoceraError(f"Invalid JSON from {path}") from err

    # ---- read endpoints -------------------------------------------------

    async def get_caps(self) -> dict[str, Any]:
        _, data = await self._get_json("/caps")
        return data if isinstance(data, dict) else {}

    async def get_running_game(self) -> dict[str, Any] | None:
        """Return the running game's metadata, or None when nothing is running."""
        status, data = await self._get_json("/runningGame")
        if status == 201 or not isinstance(data, dict) or ("msg" in data and "name" not in data):
            return None
        return data

    async def is_idle(self) -> bool:
        status, data = await self._get_json("/isIdle")
        if isinstance(data, list) and data:
            return bool(data[0])
        return status == 200

    async def get_systems(self) -> list[dict[str, Any]]:
        _, data = await self._get_json("/systems")
        return data if isinstance(data, list) else []

    # ---- actions --------------------------------------------------------

    async def emu_kill(self) -> None:
        await self._request("GET", "/emukill")

    async def reload_games(self) -> None:
        await self._request("GET", "/reloadgames")

    async def restart(self) -> None:
        await self._request("GET", "/restart")

    async def quit(self) -> None:
        await self._request("GET", "/quit")

    async def notify(self, message: str) -> None:
        await self._request("POST", "/notify", message)

    async def messagebox(self, message: str) -> None:
        await self._request("POST", "/messagebox", message)

    async def launch(self, rom_path: str) -> None:
        await self._request("POST", "/launch", rom_path)
