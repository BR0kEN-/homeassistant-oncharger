"""Home Assistant component for accessing the Oncharger API.

The lock component creates a lock entity."""

from __future__ import annotations

from homeassistant.components.lock import LockEntity, LockEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CHARGER_LOCK_KEY,
    CHARGER_LOCKED_UNLOCKED_KEY,
    DOMAIN,
)
from .coordinator import OnchargerCoordinator
from .entity import OnchargerEntity

ENTITY_DESCRIPTIONS: dict[str, LockEntityDescription] = {
    CHARGER_LOCKED_UNLOCKED_KEY: LockEntityDescription(
        key=CHARGER_LOCKED_UNLOCKED_KEY,
        translation_key=CHARGER_LOCK_KEY,
    ),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Create Oncharger lock entities in HASS."""
    coordinator: OnchargerCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        [
            OnchargerLock(hass, coordinator, entry, description)
            for ent in coordinator.data
            if (description := ENTITY_DESCRIPTIONS.get(ent))
        ]
    )


class OnchargerLock(OnchargerEntity, LockEntity):
    @property
    def is_locked(self) -> bool:
        return self.coordinator.data[CHARGER_LOCKED_UNLOCKED_KEY]  # type: ignore[no-any-return]

    async def async_lock(self) -> None:
        await self.coordinator.async_set_param(CHARGER_LOCK_KEY, "true")

    async def async_unlock(self) -> None:
        await self.coordinator.async_set_param(CHARGER_LOCK_KEY, "false")
