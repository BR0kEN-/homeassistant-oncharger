"""Oncharger integration."""

from __future__ import annotations

from homeassistant.exceptions import HomeAssistantError

import logging
from typing import Any, Literal

from urllib.parse import urlparse
import requests

from .const import HTTP_TIMEOUT, IP_ADDRESS, PASSWORD, USERNAME

_LOGGER = logging.getLogger(__name__)


class Oncharger:
    def __init__(self, data: dict[str, Any]) -> None:
        self._api_url = urlparse(f"http://{data[IP_ADDRESS]}")
        self._username = data[USERNAME]
        self._password = data[PASSWORD]

    def get_config(self) -> dict[str, Any]:
        return self._get_request(path="config")

    def get_status(self) -> dict[str, Any]:
        return self._get_request(path="status")

    def set_param(self, param: str, value: str | float) -> None:
        self._get_request(
            path="api",
            query=f"param={param}&value={value}",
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
