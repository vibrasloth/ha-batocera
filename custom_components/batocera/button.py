"""Buttons for Batocera."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BatoceraConfigEntry
from .api import BatoceraApi, BatoceraError
from .coordinator import BatoceraCoordinator
from .entity import BatoceraEntity


@dataclass(frozen=True, kw_only=True)
class BatoceraButtonDescription(ButtonEntityDescription):
    press_fn: Callable[[BatoceraApi], Awaitable[None]]


BUTTONS: tuple[BatoceraButtonDescription, ...] = (
    BatoceraButtonDescription(
        key="emu_kill",
        translation_key="emu_kill",
        icon="mdi:stop-circle-outline",
        press_fn=lambda api: api.emu_kill(),
    ),
    BatoceraButtonDescription(
        key="reload_games",
        translation_key="reload_games",
        icon="mdi:refresh",
        press_fn=lambda api: api.reload_games(),
    ),
    BatoceraButtonDescription(
        key="restart",
        translation_key="restart",
        device_class=ButtonDeviceClass.RESTART,
        entity_registry_enabled_default=False,
        press_fn=lambda api: api.restart(),
    ),
    BatoceraButtonDescription(
        key="quit",
        translation_key="quit",
        icon="mdi:exit-to-app",
        entity_registry_enabled_default=False,
        press_fn=lambda api: api.quit(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BatoceraConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(BatoceraButton(coordinator, desc) for desc in BUTTONS)


class BatoceraButton(BatoceraEntity, ButtonEntity):
    entity_description: BatoceraButtonDescription

    def __init__(
        self, coordinator: BatoceraCoordinator, description: BatoceraButtonDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        try:
            await self.entity_description.press_fn(self.coordinator.api)
        except BatoceraError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
