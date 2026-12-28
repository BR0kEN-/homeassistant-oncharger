from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CHARGER_FIRMWARE_KEY,
    CHARGER_NAME_KEY,
    DEVICE_NAME,
    DOMAIN,
    IP_ADDRESS,
)
from .coordinator import OnChargerCoordinator


class OnChargerEntity(CoordinatorEntity[OnChargerCoordinator]):
    _attr_has_entity_name = True

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: OnChargerCoordinator,
        entry: ConfigEntry,
        description: EntityDescription,
    ) -> None:
        super().__init__(coordinator)

        self.hass = hass
        self.entity_description = description
        self._entry = entry
        self._attr_extra_state_attributes = {
            "description": "none",
        }
        self._attr_unique_id = "-".join(
            [
                str(coordinator.data[CHARGER_NAME_KEY]),
                str(entry.data[DEVICE_NAME]),
                str(description.key),
            ]
        )

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            # Keep the three-part identifier so existing installations retain their device.
            identifiers={
                (  # pyright: ignore[reportArgumentType]
                    DOMAIN,
                    str(self.coordinator.data[CHARGER_NAME_KEY]),
                    str(self._entry.data[DEVICE_NAME]),
                )
            },
            name=self._entry.data[DEVICE_NAME],
            manufacturer="OnCharger",
            model="Wi-Fi",
            sw_version=self.coordinator.data.get(CHARGER_FIRMWARE_KEY),
            configuration_url=f"http://{self._entry.data[IP_ADDRESS]}",
        )

    @property
    def name(self) -> str:
        original = super().name
        key = self.entity_description.key
        suffix = f" {key[-1]}" if key[-1] in ["1", "2", "3"] else ""
        return f"{original}{suffix}"
