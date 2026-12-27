"""Oncharger integration."""

from __future__ import annotations

from homeassistant.exceptions import HomeAssistantError

import logging
from typing import Any, Literal

from urllib.parse import urlparse
import requests

from .const import (
    CHARGER_MAX_CHARGING_CURRENT_KEY,
    CHARGER_DYNAMIC_LOAD_KEY,
    CHARGER_MAX_VOLTAGE_KEY,
    CHARGER_MIN_VOLTAGE_KEY,
    HTTP_TIMEOUT,
    IP_ADDRESS,
    PASSWORD,
    USERNAME,
)

_LOGGER = logging.getLogger(__name__)


class Oncharger:
    """Oncharger instance."""

    def __init__(self, data: dict[str, Any]) -> None:
        """Init oncharger."""
        self._api_url = urlparse(f"http://{data[IP_ADDRESS]}")
        self._username = data[USERNAME]
        self._password = data[PASSWORD]

    def get_config(self) -> dict[str, Any]:
        """Get config data for Oncharger component."""
        return self._get_request(path="config")

    def get_status(self) -> dict[str, Any]:
        """Get status data for Oncharger component."""
        return self._get_request(path="status")

    def set_max_charging_current(self, charging_current: float) -> None:
        """Set Oncharger max charging current."""
        self._get_request(
            path="api",
            query=f"param={CHARGER_MAX_CHARGING_CURRENT_KEY}&value={charging_current}",
        )

    def set_lock_unlock(self, lock: bool) -> None:
        """Set Oncharger lock/unlock."""
        self._get_request(
            path="api",
            query=f"param=lock&value={str(lock).lower()}",
        )

    def set_voltage(self, voltage: int, boundary: Literal["minVolt", "maxVolt"]) -> None:
        """Set the maximum charging voltage in volts."""
        self._get_request(
            path="api", query=f"param={boundary}&value={voltage}",
        )

    def set_dynamic_load(self, enabled: bool) -> None:
        """Set the charger's Dynamic Load flag."""
        self._get_request(
            path="api", query=f"param={CHARGER_DYNAMIC_LOAD_KEY}&value={int(enabled)}"
        )

    def set_boost_config(
        self, conn: int, amp: int, is_total_limit: int, ip: str
    ) -> None:
        """Set Oncharger boost config."""
        self._get_request(
            path="save-pm",
            query=f"conn={conn}&amp={amp}&isTotalLimit={is_total_limit}&ip={ip}",
        )

    def _get_request(self, path: str, query: str | None = None) -> dict[str, Any]:
        """Make GET request to the Oncharger API."""
        url = self._api_url._replace(path=f"/{path}", query=query or "")
        _LOGGER.debug(f"Oncharger request: GET {url.geturl()}")
        try:
            r = requests.get(
                url.geturl(),
                params={"login": self._username, "pass": self._password},
                timeout=HTTP_TIMEOUT,
            )
            r.raise_for_status()
            _LOGGER.debug(f"Oncharger status: {r.status_code}")
            _LOGGER.debug(f"Oncharger response: {r.text}")
            json = r.json()

            if json.get("err.auth.msg"):
                raise InvalidAuth

            return json
        except TimeoutError as timeout_error:
            raise ConnectionError from timeout_error
        except requests.exceptions.ConnectionError as connection_error:
            raise ConnectionError from connection_error
        except requests.exceptions.HTTPError as http_error:
            if http_error.response.status_code == 403:
                raise InvalidAuth from http_error
            raise ConnectionError from http_error


class InvalidAuth(HomeAssistantError):
    """Error to indicate there is invalid auth."""
