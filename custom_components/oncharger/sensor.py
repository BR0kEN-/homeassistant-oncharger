from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, cast

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType

from .const import (
    CHARGER_CURRENT_KEY,
    CHARGER_DEVICE_TEMPERATURE_KEY,
    CHARGER_SESSION_ELAPSED_KEY,
    CHARGER_SESSION_ENERGY_KEY,
    CHARGER_STATE,
    CHARGER_STATE_KEY,
    CHARGER_TOTAL_ENERGY_KEY,
    CHARGER_VOLTAGE_KEY,
    DEVICE_TYPE,
    DOMAIN,
    THREE_PHASE,
    ChargerState,
)
from .coordinator import OnChargerCoordinator
from .entity import OnChargerEntity

POWER_KEY = "power"
TOTAL_POWER_KEY = "total_power"


@dataclass(frozen=True, kw_only=True)
class OnChargerSensorEntityDescription(SensorEntityDescription):
    normalize: Callable[[Any], Any] = lambda value: value


# Pylint misses the fields inherited through Home Assistant's dataclass metaclass.
# pylint: disable=unexpected-keyword-arg
def phase_descriptions(index: str = "") -> dict[str, OnChargerSensorEntityDescription]:
    return {
        f"{CHARGER_CURRENT_KEY}{index}": OnChargerSensorEntityDescription(
            key=f"{CHARGER_CURRENT_KEY}{index}",
            translation_key="current",
            device_class=SensorDeviceClass.CURRENT,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
            suggested_display_precision=2,
            normalize=lambda value: round(value / 1000, 2),
        ),
        f"{CHARGER_VOLTAGE_KEY}{index}": OnChargerSensorEntityDescription(
            key=f"{CHARGER_VOLTAGE_KEY}{index}",
            translation_key="voltage",
            device_class=SensorDeviceClass.VOLTAGE,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfElectricPotential.VOLT,
            suggested_display_precision=2,
            normalize=lambda value: round(value / 10, 2),
        ),
    }


def phase_power_description(index: str = "") -> SensorEntityDescription:
    return OnChargerSensorEntityDescription(
        key=f"{POWER_KEY}{index}",
        translation_key=POWER_KEY,
        icon="mdi:ev-plug-type2",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
    )


SESSION_ENERGY_DESCRIPTION = OnChargerSensorEntityDescription(
    key=CHARGER_SESSION_ENERGY_KEY,
    translation_key="session_energy",
    device_class=SensorDeviceClass.ENERGY,
    state_class=SensorStateClass.TOTAL,
    native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
    suggested_display_precision=2,
    normalize=lambda value: round(value / (36 * 100000), 2),
)

TOTAL_ENERGY_DESCRIPTION = OnChargerSensorEntityDescription(
    key=CHARGER_TOTAL_ENERGY_KEY,
    translation_key="total_energy",
    device_class=SensorDeviceClass.ENERGY,
    state_class=SensorStateClass.TOTAL_INCREASING,
    native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
    suggested_display_precision=2,
    normalize=lambda value: round(value / 1000, 2),
)

TOTAL_POWER_DESCRIPTION = OnChargerSensorEntityDescription(
    key=TOTAL_POWER_KEY,
    translation_key=TOTAL_POWER_KEY,
    icon="mdi:ev-plug-type2",
    device_class=SensorDeviceClass.POWER,
    state_class=SensorStateClass.MEASUREMENT,
    native_unit_of_measurement=UnitOfPower.WATT,
    suggested_display_precision=0,
)


def _safety_counter(key: str, translation_key: str) -> OnChargerSensorEntityDescription:
    return OnChargerSensorEntityDescription(
        key=key,
        translation_key=translation_key,
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:shield-alert-outline",
        normalize=int,
    )


ENTITY_DESCRIPTIONS: dict[str, OnChargerSensorEntityDescription] = {
    "gfcic": _safety_counter("gfcic", "safety_rcd_errors"),
    "nogndc": _safety_counter("nogndc", "safety_grounding_errors"),
    "stuckc": _safety_counter("stuckc", "safety_stuck_contactor_errors"),
    "voltCnt": _safety_counter("voltCnt", "safety_voltage_errors"),
    CHARGER_STATE_KEY: OnChargerSensorEntityDescription(
        key=CHARGER_STATE_KEY,
        translation_key="state",
        icon="mdi:ev-station",
        normalize=lambda value: CHARGER_STATE.get(value, ChargerState.ERROR),
    ),
    CHARGER_SESSION_ENERGY_KEY: SESSION_ENERGY_DESCRIPTION,
    CHARGER_DEVICE_TEMPERATURE_KEY: OnChargerSensorEntityDescription(
        key=CHARGER_DEVICE_TEMPERATURE_KEY,
        translation_key="device_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=2,
        normalize=lambda value: round(value / 10, 2),
    ),
    CHARGER_SESSION_ELAPSED_KEY: OnChargerSensorEntityDescription(
        key=CHARGER_SESSION_ELAPSED_KEY,
        translation_key="session_elapsed",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.SECONDS,
    ),
}

ENTITY_DESCRIPTIONS_1P: dict[str, OnChargerSensorEntityDescription] = {
    **phase_descriptions(""),
}

ENTITY_DESCRIPTIONS_3P: dict[str, OnChargerSensorEntityDescription] = {
    **phase_descriptions("1"),
    **phase_descriptions("2"),
    **phase_descriptions("3"),
}


# pylint: enable=unexpected-keyword-arg
async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: OnChargerCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        [
            OnChargerSensor(hass, coordinator, entry, description)
            for ent in coordinator.data
            if (description := ENTITY_DESCRIPTIONS.get(ent))
        ]
    )

    async_add_entities(
        [OnChargerTotalEnergySensor(hass, coordinator, entry, TOTAL_ENERGY_DESCRIPTION)]
    )

    if entry.data.get(DEVICE_TYPE, None) == THREE_PHASE:
        async_add_entities(
            [
                OnChargerSensor(hass, coordinator, entry, description)
                for ent in coordinator.data
                if (description := ENTITY_DESCRIPTIONS_3P.get(ent))
            ]
        )
        async_add_entities(
            [
                OnChargerPowerSensor(
                    hass, coordinator, entry, phase_power_description(phase)
                )
                for phase in ["1", "2", "3"]
            ]
        )
        async_add_entities(
            [
                OnChargerTotalPowerSensor(
                    hass, coordinator, entry, TOTAL_POWER_DESCRIPTION
                )
            ]
        )
    else:
        async_add_entities(
            [
                OnChargerSensor(hass, coordinator, entry, description)
                for ent in coordinator.data
                if (description := ENTITY_DESCRIPTIONS_1P.get(ent))
            ]
        )
        async_add_entities(
            [
                OnChargerPowerSensor(
                    hass, coordinator, entry, phase_power_description("")
                )
            ]
        )


class OnChargerSensor(OnChargerEntity, SensorEntity):
    entity_description: OnChargerSensorEntityDescription

    @property
    def native_value(self) -> StateType:
        value = self.coordinator.data.get(self.entity_description.key)
        if value is None:
            return None
        return cast(StateType, self.entity_description.normalize(value))


class OnChargerTotalEnergySensor(OnChargerSensor):
    @property
    def native_value(self) -> StateType:
        value = self.entity_description.normalize(
            self.coordinator.data[self.entity_description.key]
        )
        session_energy = SESSION_ENERGY_DESCRIPTION.normalize(
            self.coordinator.data[SESSION_ENERGY_DESCRIPTION.key]
        )
        return cast(float, value) + cast(float, session_energy)


class OnChargerPowerSensor(OnChargerSensor):
    @property
    def native_value(self) -> StateType:
        key = self.entity_description.key
        suffix = f"{key[-1]}" if key[-1] in ["1", "2", "3"] else ""
        value = round(
            (
                self.coordinator.data[f"{CHARGER_CURRENT_KEY}{suffix}"]
                * self.coordinator.data[f"{CHARGER_VOLTAGE_KEY}{suffix}"]
            )
            / 10000,
            0,
        )
        return cast(StateType, value)


class OnChargerTotalPowerSensor(OnChargerSensor):
    @property
    def native_value(self) -> StateType:
        value = round(
            (
                self.coordinator.data[f"{CHARGER_CURRENT_KEY}1"]
                * self.coordinator.data[f"{CHARGER_VOLTAGE_KEY}1"]
                + self.coordinator.data[f"{CHARGER_CURRENT_KEY}2"]
                * self.coordinator.data[f"{CHARGER_VOLTAGE_KEY}2"]
                + self.coordinator.data[f"{CHARGER_CURRENT_KEY}3"]
                * self.coordinator.data[f"{CHARGER_VOLTAGE_KEY}3"]
            )
            / 10000,
            0,
        )
        return cast(StateType, value)
