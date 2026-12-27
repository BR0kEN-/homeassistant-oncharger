from __future__ import annotations
import logging
import math
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfElectricCurrent,
    STATE_UNKNOWN,
    ATTR_UNIT_OF_MEASUREMENT,
)
from homeassistant.core import HomeAssistant, Event, EventStateChangedData
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util.unit_conversion import ElectricCurrentConverter

from .const import (
    CHARGER_DYNAMIC_LOAD_KEY,
    DOMAIN,
)
from .coordinator import OnchargerCoordinator
from .entity import OnchargerEntity

DYNAMIC_LOAD_DESCRIPTION = SwitchEntityDescription(
    key=CHARGER_DYNAMIC_LOAD_KEY,
    translation_key="dynamic_load",
    icon="mdi:current-ac",
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Create Oncharger switch entities in HASS."""
    coordinator: OnchargerCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SwitchEntity] = []

    if CHARGER_DYNAMIC_LOAD_KEY in coordinator.data:
        entities.append(
            OnchargerDynamicLoadSwitch(
                hass, coordinator, entry, DYNAMIC_LOAD_DESCRIPTION
            )
        )
    async_add_entities(entities)


class OnchargerDynamicLoadSwitch(OnchargerEntity, SwitchEntity):
    @property
    def is_on(self) -> bool | None:
        value = self.coordinator.data.get(CHARGER_DYNAMIC_LOAD_KEY)
        return bool(value) if value in (0, 1) else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_param(CHARGER_DYNAMIC_LOAD_KEY, 1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_param(CHARGER_DYNAMIC_LOAD_KEY, 0)
