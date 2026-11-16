"""Binary sensors for Batocera."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BatoceraConfigEntry
from .entity import BatoceraEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BatoceraConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            BatoceraGameRunningSensor(coordinator, "game_running"),
            BatoceraIdleSensor(coordinator, "idle"),
        ]
    )


class BatoceraGameRunningSensor(BatoceraEntity, BinarySensorEntity):
    """On while a game is running."""

    _attr_translation_key = "game_running"
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.game is not None


class BatoceraIdleSensor(BatoceraEntity, BinarySensorEntity):
    """On when no game, scraper, installer or update is running."""

    _attr_translation_key = "idle"
    _attr_icon = "mdi:sleep"

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.idle
