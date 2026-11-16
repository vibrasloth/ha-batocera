"""The Batocera integration."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import BatoceraApi, BatoceraError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN
from .coordinator import BatoceraCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type BatoceraConfigEntry = ConfigEntry[BatoceraCoordinator]

ATTR_MESSAGE = "message"
ATTR_PATH = "path"
ATTR_CONFIG_ENTRY = "config_entry_id"

SERVICE_NOTIFY = "notify"
SERVICE_MESSAGE_BOX = "message_box"
SERVICE_LAUNCH_GAME = "launch_game"

_MESSAGE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_MESSAGE): cv.string,
        vol.Optional(ATTR_CONFIG_ENTRY): cv.string,
    }
)
_LAUNCH_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_PATH): cv.string,
        vol.Optional(ATTR_CONFIG_ENTRY): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register integration-wide services."""

    def _targets(call: ServiceCall) -> list[BatoceraCoordinator]:
        entries = [
            e
            for e in hass.config_entries.async_loaded_entries(DOMAIN)
            if ATTR_CONFIG_ENTRY not in call.data
            or e.entry_id == call.data[ATTR_CONFIG_ENTRY]
        ]
        if not entries:
            raise ServiceValidationError("No matching Batocera instance is loaded")
        return [e.runtime_data for e in entries]

    async def _run(call: ServiceCall, action) -> None:
        for coordinator in _targets(call):
            try:
                await action(coordinator.api)
            except BatoceraError as err:
                raise HomeAssistantError(f"{coordinator.api.host}: {err}") from err

    async def notify(call: ServiceCall) -> None:
        await _run(call, lambda api: api.notify(call.data[ATTR_MESSAGE]))

    async def message_box(call: ServiceCall) -> None:
        await _run(call, lambda api: api.messagebox(call.data[ATTR_MESSAGE]))

    async def launch_game(call: ServiceCall) -> None:
        await _run(call, lambda api: api.launch(call.data[ATTR_PATH]))

    hass.services.async_register(DOMAIN, SERVICE_NOTIFY, notify, _MESSAGE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_MESSAGE_BOX, message_box, _MESSAGE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_LAUNCH_GAME, launch_game, _LAUNCH_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BatoceraConfigEntry) -> bool:
    """Set up Batocera from a config entry."""
    api = BatoceraApi(
        async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT]
    )
    scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    coordinator = BatoceraCoordinator(hass, entry, api, scan_interval)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: BatoceraConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: BatoceraConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
