from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CHARGER_ECO_MODE_KEY, DOMAIN
from .coordinator import OnChargerCoordinator
from .entity import OnChargerEntity


def _safety_switch(key: str, translation_key: str) -> SwitchEntityDescription:
    return SwitchEntityDescription(
        key=key,
        translation_key=translation_key,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:shield-check-outline",
    )


SWITCH_DESCRIPTIONS = (
    SwitchEntityDescription(
        key=CHARGER_ECO_MODE_KEY,
        translation_key=CHARGER_ECO_MODE_KEY,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:leaf",
    ),
    SwitchEntityDescription(
        key="dynamicLoad",
        translation_key="dynamic_load",
        icon="mdi:current-ac",
    ),
    _safety_switch("gfcit", "safety_rcd"),
    _safety_switch("groundt", "safety_grounding"),
    _safety_switch("relayt", "safety_power_contactor"),
    _safety_switch("tempt", "safety_station_temperature"),
    _safety_switch("ventt", "safety_battery_temperature"),
    _safety_switch("diodet", "safety_ev_connector"),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: OnChargerCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        [
            OnChargerSwitch(hass, coordinator, entry, description)
            for description in SWITCH_DESCRIPTIONS
            if description.key in coordinator.data
        ]
    )


class OnChargerSwitch(OnChargerEntity, SwitchEntity):
    @property
    def is_on(self) -> bool | None:
        value = self.coordinator.data.get(self.entity_description.key)
        return bool(value) if value in (0, 1) else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_param(self.entity_description.key, 1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_param(self.entity_description.key, 0)
