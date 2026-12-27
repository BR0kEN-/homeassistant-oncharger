from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CHARGER_CURRENT_KEY,
    CHARGER_VOLTAGE_KEY,
    DOMAIN,
    LOCAL_UPDATE_INTERVAL,
)
from .oncharger import OnCharger

_LOGGER = logging.getLogger(__name__)


class OnChargerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, oncharger: OnCharger, hass: HomeAssistant) -> None:
        self._oncharger = oncharger

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=LOCAL_UPDATE_INTERVAL),
        )

    async def async_validate_input(self) -> dict[str, Any]:
        return await self.hass.async_add_executor_job(self._oncharger.get_config)

    def _get_data(self) -> dict[str, Any]:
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
        return await self.hass.async_add_executor_job(self._get_data)

    async def async_set_param(self, param: str, value: str | float) -> None:
        await self.hass.async_add_executor_job(self._oncharger.set_param, param, value)
        await self.async_request_refresh()
