"""Polling coordinator for Batocera."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BatoceraApi, BatoceraError
from .const import (
    DOMAIN,
    EVENT_GAME_STARTED,
    EVENT_GAME_STOPPED,
    SYSTEMS_REFRESH_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class BatoceraData:
    """Snapshot of the Batocera state."""

    game: dict[str, Any] | None
    idle: bool
    systems: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def system(self) -> dict[str, Any] | None:
        if self.game is None:
            return None
        return self.systems.get(self.game.get("systemName", ""))


class BatoceraCoordinator(DataUpdateCoordinator[BatoceraData]):
    """Polls /runningGame and /isIdle; /systems occasionally."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: BatoceraApi,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {api.host}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.api = api
        self.version: str | None = None
        self._systems: dict[str, dict[str, Any]] = {}
        self._systems_fetched_at = 0.0
        self._last_game_id: str | None = None
        self._first_update = True

    async def _async_update_data(self) -> BatoceraData:
        try:
            if self.version is None:
                caps = await self.api.get_caps()
                self.version = caps.get("Version")

            if time.monotonic() - self._systems_fetched_at > SYSTEMS_REFRESH_INTERVAL:
                systems = await self.api.get_systems()
                self._systems = {s["name"]: s for s in systems if "name" in s}
                self._systems_fetched_at = time.monotonic()

            game = await self.api.get_running_game()
            idle = await self.api.is_idle()
        except BatoceraError as err:
            # Force a caps/systems refetch once it comes back (ES may have updated).
            self.version = None
            self._systems_fetched_at = 0.0
            raise UpdateFailed(str(err)) from err

        data = BatoceraData(game=game, idle=idle, systems=self._systems)
        self._fire_events(data)
        return data

    def _fire_events(self, data: BatoceraData) -> None:
        game_id = data.game.get("id") if data.game else None
        previous = self._last_game_id
        self._last_game_id = game_id

        if self._first_update:
            # Don't fire events for whatever was already running at startup.
            self._first_update = False
            return
        if game_id == previous:
            return

        base = {"entry_id": self.config_entry.entry_id, "host": self.api.host}
        if previous is not None:
            self.hass.bus.async_fire(EVENT_GAME_STOPPED, {**base, "game_id": previous})
        if data.game is not None:
            system = data.system or {}
            self.hass.bus.async_fire(
                EVENT_GAME_STARTED,
                {
                    **base,
                    "game_id": game_id,
                    "name": data.game.get("name"),
                    "system": data.game.get("systemName"),
                    "system_fullname": system.get("fullname"),
                    "path": data.game.get("path"),
                },
            )
