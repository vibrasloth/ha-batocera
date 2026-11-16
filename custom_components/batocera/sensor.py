"""Sensors for Batocera."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BatoceraConfigEntry
from .const import GAME_ATTRIBUTES, PICTURE_KEYS
from .entity import BatoceraEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BatoceraConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            BatoceraCurrentGameSensor(coordinator, "current_game"),
            BatoceraCurrentSystemSensor(coordinator, "current_system"),
        ]
    )


class BatoceraCurrentGameSensor(BatoceraEntity, SensorEntity):
    """Name of the game being played (None when nothing is running)."""

    _attr_translation_key = "current_game"
    _attr_icon = "mdi:gamepad-variant"

    @property
    def native_value(self) -> str | None:
        game = self.coordinator.data.game
        return game.get("name") if game else None

    @property
    def entity_picture(self) -> str | None:
        game = self.coordinator.data.game
        if not game:
            return None
        for key in PICTURE_KEYS:
            if game.get(key):
                return self.coordinator.api.media_url(game[key])
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        game = data.game
        if not game:
            return {"playing": False}
        system = data.system or {}
        attrs: dict[str, Any] = {
            "playing": True,
            "game_id": game.get("id"),
            "path": game.get("path"),
            "system": game.get("systemName"),
            "system_fullname": system.get("fullname"),
        }
        for key in GAME_ATTRIBUTES:
            if key in game:
                attrs[key] = game[key]
        for key in PICTURE_KEYS + ("video",):
            if game.get(key):
                attrs[f"{key}_url"] = self.coordinator.api.media_url(game[key])
        return attrs


class BatoceraCurrentSystemSensor(BatoceraEntity, SensorEntity):
    """Full name of the system of the running game."""

    _attr_translation_key = "current_system"
    _attr_icon = "mdi:controller-classic"

    @property
    def native_value(self) -> str | None:
        data = self.coordinator.data
        if not data.game:
            return None
        system = data.system or {}
        return system.get("fullname") or data.game.get("systemName")

    @property
    def entity_picture(self) -> str | None:
        system = self.coordinator.data.system
        if system and system.get("logo"):
            return self.coordinator.api.media_url(system["logo"])
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if not data.game:
            return {}
        system = data.system or {}
        return {
            "name": data.game.get("systemName"),
            "manufacturer": system.get("manufacturer"),
            "total_games": system.get("totalGames"),
        }
