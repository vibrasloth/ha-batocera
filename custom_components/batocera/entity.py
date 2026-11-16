"""Base entity for Batocera."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BatoceraCoordinator


class BatoceraEntity(CoordinatorEntity[BatoceraCoordinator]):
    """Common device info / unique id handling."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: BatoceraCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Batocera",
            model="EmulationStation",
            sw_version=coordinator.version,
            configuration_url=coordinator.api.base_url,
        )
