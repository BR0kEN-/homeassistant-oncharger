from __future__ import annotations

from typing import Any

from homeassistant.components.lock import LockEntity, LockEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CHARGER_LOCK_KEY,
    CHARGER_LOCKED_UNLOCKED_KEY,
    DOMAIN,
)
from .coordinator import OnChargerCoordinator
from .entity import OnChargerEntity

ENTITY_DESCRIPTIONS: dict[str, LockEntityDescription] = {
    CHARGER_LOCKED_UNLOCKED_KEY: LockEntityDescription(
        key=CHARGER_LOCKED_UNLOCKED_KEY,
        translation_key=CHARGER_LOCK_KEY,
    ),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: OnChargerCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        [
            OnChargerLock(hass, coordinator, entry, description)
            for ent in coordinator.data
            if (description := ENTITY_DESCRIPTIONS.get(ent))
        ]
    )


class OnChargerLock(OnChargerEntity, LockEntity):
    @property
    def is_locked(self) -> bool:
        return self.coordinator.data[CHARGER_LOCKED_UNLOCKED_KEY]

    async def async_lock(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_param(CHARGER_LOCK_KEY, "true")

    async def async_unlock(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_param(CHARGER_LOCK_KEY, "false")
