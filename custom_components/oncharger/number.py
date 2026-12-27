"""Home Assistant component for accessing the Oncharger API.

The number component controls charging current and voltage limits.
"""

from __future__ import annotations

from typing import cast

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
    NumberDeviceClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfElectricCurrent, UnitOfElectricPotential
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CHARGER_MAX_AVAILABLE_POWER_KEY,
    CHARGER_MAX_CHARGING_CURRENT_KEY,
    CHARGER_MAX_VOLTAGE_KEY,
    CHARGER_MIN_VOLTAGE_KEY,
    DOMAIN,
)
from .coordinator import OnchargerCoordinator
from .entity import OnchargerEntity

ENTITY_DESCRIPTIONS: dict[str, NumberEntityDescription] = {
    CHARGER_MAX_CHARGING_CURRENT_KEY: NumberEntityDescription(
        key=CHARGER_MAX_CHARGING_CURRENT_KEY,
        translation_key="maximum_charging_current",
        device_class=NumberDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        native_min_value=6,
        mode=NumberMode.BOX,
    ),
    CHARGER_MIN_VOLTAGE_KEY: NumberEntityDescription(
        key=CHARGER_MIN_VOLTAGE_KEY,
        translation_key="minimum_voltage",
        device_class=NumberDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        native_min_value=160,
        native_max_value=229,
        native_step=1,
        mode=NumberMode.BOX,
    ),
    CHARGER_MAX_VOLTAGE_KEY: NumberEntityDescription(
        key=CHARGER_MAX_VOLTAGE_KEY,
        translation_key="maximum_voltage",
        device_class=NumberDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        native_min_value=210,
        native_max_value=269,
        native_step=1,
        mode=NumberMode.BOX,
    ),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Create Oncharger number entities in HASS."""
    coordinator: OnchargerCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        [
            OnchargerNumber(hass, coordinator, entry, description)
            for ent in coordinator.data
            if (description := ENTITY_DESCRIPTIONS.get(ent))
        ]
    )


class OnchargerNumber(OnchargerEntity, NumberEntity):
    """Representation of the Oncharger number."""

    entity_description: NumberEntityDescription

    @property
    def native_max_value(self) -> float:
        """Use the device limit for current and the description for voltage."""
        if self.entity_description.key == CHARGER_MAX_CHARGING_CURRENT_KEY:
            return cast(float, self.coordinator.data[CHARGER_MAX_AVAILABLE_POWER_KEY])
        return super().native_max_value

    @property
    def native_value(self) -> float | None:
        """Return the value reported by the charger."""
        return cast(
            float | None, self.coordinator.data.get(self.entity_description.key)
        )

    async def async_set_native_value(self, value: float) -> None:
        """Write the requested charger setting."""
        key = self.entity_description.key
        if key == CHARGER_MAX_CHARGING_CURRENT_KEY:
            await self.coordinator.async_set_charging_current(value)
            return

        if not (
            self.native_min_value <= value <= self.native_max_value
            and float(value).is_integer()
        ):
            raise ServiceValidationError(
                f"Voltage must be a whole number from {self.native_min_value:g} "
                f"to {self.native_max_value:g} V"
            )

        other_key = (
            CHARGER_MAX_VOLTAGE_KEY
            if key == CHARGER_MIN_VOLTAGE_KEY
            else CHARGER_MIN_VOLTAGE_KEY
        )
        other_voltage = self.coordinator.data.get(other_key)
        if other_voltage is not None and (
            (key == CHARGER_MIN_VOLTAGE_KEY and value > other_voltage)
            or (key == CHARGER_MAX_VOLTAGE_KEY and value < other_voltage)
        ):
            raise ServiceValidationError(
                "Minimum voltage must not exceed maximum voltage",
            )

        if key in (CHARGER_MAX_VOLTAGE_KEY, CHARGER_MIN_VOLTAGE_KEY):
            await self.coordinator.async_set_voltage(int(value), key)
