"""DataUpdateCoordinator for the Oncharger integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any, Literal

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .oncharger import Oncharger
from .const import (
    CHARGER_CURRENT_KEY,
    CHARGER_VOLTAGE_KEY,
    DOMAIN,
    LOCAL_UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class OnchargerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Oncharger Coordinator class."""

    def __init__(self, oncharger: Oncharger, hass: HomeAssistant) -> None:
        """Initialize."""
        self._oncharger = oncharger

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=LOCAL_UPDATE_INTERVAL),
        )

    def _validate(self) -> None:
        """Validate using Oncharger API."""
        return self._oncharger.get_config()

    async def async_validate_input(self) -> None:
        """Get new sensor data for Oncharger component."""
        return await self.hass.async_add_executor_job(self._validate)

    def _get_data(self) -> dict[str, Any]:
        """Get new sensor data for Oncharger component."""
        try:
            data = self._oncharger.get_config() | self._oncharger.get_status()

            # The single-phase current entity uses "amp" in its unique ID.
            phase_current = f"{CHARGER_CURRENT_KEY}1"
            if data.get(phase_current) is not None:
                data[CHARGER_CURRENT_KEY] = data[phase_current]

            # Three-phase firmware can report the first voltage as "volt".
            phase_voltage = f"{CHARGER_VOLTAGE_KEY}1"
            if data.get(phase_voltage) is None:
                data[phase_voltage] = data[CHARGER_VOLTAGE_KEY]

            return data
        except ConnectionError as http_error:
            raise UpdateFailed from http_error

    async def _async_update_data(self) -> dict[str, Any]:
        """Get new sensor data for Oncharger component."""
        return await self.hass.async_add_executor_job(self._get_data)

    def _set_charging_current(self, charging_current: float) -> None:
        """Set maximum charging current for Oncharger."""
        self._oncharger.set_max_charging_current(charging_current)

    async def async_set_charging_current(self, charging_current: float) -> None:
        """Set maximum charging current for Oncharger."""
        await self.hass.async_add_executor_job(
            self._set_charging_current,
            charging_current,
        )
        await self.async_request_refresh()

    def _set_lock_unlock(self, lock: bool) -> None:
        """Set Oncharger to locked or unlocked."""
        self._oncharger.set_lock_unlock(lock)

    async def async_set_lock_unlock(self, lock: bool) -> None:
        """Set Oncharger to locked or unlocked."""
        await self.hass.async_add_executor_job(self._set_lock_unlock, lock)
        await self.async_request_refresh()

    async def async_set_voltage(self, voltage: int, boundary: Literal["minVolt", "maxVolt"]) -> None:
        """Set the min/max voltage and refresh the reported configuration."""
        await self.hass.async_add_executor_job(self._oncharger.set_voltage, voltage, boundary)
        await self.async_request_refresh()

    async def async_set_dynamic_load(self, enabled: bool) -> None:
        """Write Dynamic Load and refresh the charger's reported configuration."""
        await self.hass.async_add_executor_job(
            self._oncharger.set_dynamic_load, enabled
        )
        await self.async_request_refresh()

    def _set_boost_config(self, *args) -> None:
        """Set Oncharger boost config."""
        self._oncharger.set_boost_config(*args)

    async def async_set_boost_config(self, *args) -> None:
        """Set Oncharger boost config."""
        await self.hass.async_add_executor_job(self._set_boost_config, *args)
        await self.async_request_refresh()
