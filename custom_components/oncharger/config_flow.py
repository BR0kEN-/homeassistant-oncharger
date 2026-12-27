from __future__ import annotations

import logging
from typing import Any

import homeassistant.helpers.config_validation as cv
import probatio
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import AbortFlow
from homeassistant.helpers.selector import selector

from .const import (
    CHARGER_NAME_KEY,
    DEVICE_NAME,
    DEVICE_TYPE,
    DOMAIN,
    FIRMWARE_PASSWORD,
    IP_ADDRESS,
    LOCAL,
    PASSWORD,
    SINGLE_PHASE,
    THREE_PHASE,
    USERNAME,
)
from .coordinator import OnChargerCoordinator
from .oncharger import InvalidAuth, OnCharger

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = probatio.Schema(
    {
        probatio.Required(DEVICE_TYPE, default=SINGLE_PHASE): probatio.In(
            (SINGLE_PHASE, THREE_PHASE)
        ),
        probatio.Required(DEVICE_NAME, default=DOMAIN.capitalize()): cv.string,
    }
)
LOCAL_SCHEMA = probatio.Schema(
    {
        probatio.Required(IP_ADDRESS): probatio.All(cv.string, probatio.Length(min=1)),
        probatio.Required(USERNAME): cv.string,
        probatio.Required(PASSWORD): cv.string,
    }
)


async def validate_input(hass: HomeAssistant, data: dict) -> dict[str, Any]:
    oncharger = OnCharger(data)
    coordinator = OnChargerCoordinator(oncharger, hass)
    coordinator_data = await coordinator.async_validate_input()

    return {"title": data[DEVICE_NAME], "unique_id": coordinator_data[CHARGER_NAME_KEY]}


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._device_name = None
        self._device_type = None

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        return OptionsFlowHandler()

    async def async_step_user(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="user", data_schema=USER_SCHEMA, errors={}
            )

        self._device_name = user_input[DEVICE_NAME]
        self._device_type = user_input[DEVICE_TYPE]

        return await self.async_step_local()

    async def async_step_local(self, user_input=None):
        if user_input is None:
            return self.async_show_form(step_id=LOCAL, data_schema=LOCAL_SCHEMA)

        user_input[DEVICE_NAME] = self._device_name
        user_input[DEVICE_TYPE] = self._device_type

        errors = {}

        try:
            info = await validate_input(self.hass, user_input)

            await self.async_set_unique_id(f"{info['unique_id']}-{LOCAL}")
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=info["title"],
                data=user_input,
            )
        except ConnectionError:
            errors["base"] = "cannot_connect"
        except InvalidAuth:
            errors["base"] = "invalid_auth"
        except AbortFlow as abort_flow_error:
            errors["base"] = abort_flow_error.reason
        except Exception:  # pylint: disable=broad-exception-caught
            _LOGGER.exception("Unexpected error connecting to OnCharger")
            errors["base"] = "unknown"

        data_schema = self.add_suggested_values_to_schema(LOCAL_SCHEMA, user_input)
        return self.async_show_form(
            step_id=LOCAL, data_schema=data_schema, errors=errors
        )


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Configure the separate firmware service password."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """An empty password disables cloud checks."""
        if user_input is not None:
            return self.async_create_entry(
                title="", data=user_input if user_input.get(FIRMWARE_PASSWORD) else {}
            )

        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema(
                {
                    probatio.Optional(FIRMWARE_PASSWORD): selector(
                        {"text": {"type": "password"}}
                    )
                }
            ),
        )
