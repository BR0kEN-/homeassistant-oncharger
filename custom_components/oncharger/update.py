"""Optional read-only firmware checks for Oncharger."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import quote

import aiohttp
from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CHARGER_FIRMWARE_KEY,
    CHARGER_NAME_KEY,
    DOMAIN,
    FIRMWARE_PASSWORD,
    HTTP_TIMEOUT,
)
from .coordinator import OnchargerCoordinator
from .entity import OnchargerEntity

_LOGGER = logging.getLogger(__name__)

FIRMWARE = UpdateEntityDescription(
    key="firmware",
    translation_key="firmware",
    device_class=UpdateDeviceClass.FIRMWARE,
    entity_category=EntityCategory.DIAGNOSTIC,
)


@dataclass(frozen=True)
class FirmwareCheck:
    """Keep the service's availability flag separate from its version string."""

    installed: str
    reported: str | None
    available: bool


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Only contact the service when the user configured its own password."""
    if not entry.options.get(FIRMWARE_PASSWORD):
        return

    coordinator: OnchargerCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [OnchargerFirmwareUpdate(hass, coordinator, entry)], update_before_add=True
    )


class OnchargerFirmwareUpdate(OnchargerEntity, UpdateEntity):
    """Report firmware availability without offering installation."""

    def __init__(
        self, hass: HomeAssistant, coordinator: OnchargerCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(hass, coordinator, entry, FIRMWARE)
        # Cloud failures and the six-hour schedule are independent of local polling.
        self._checker = DataUpdateCoordinator[FirmwareCheck](
            hass,
            _LOGGER,
            name="Oncharger firmware",
            update_interval=timedelta(hours=6),
            update_method=self._async_check_firmware,
        )

    async def async_added_to_hass(self) -> None:
        """Subscribe to the firmware checker while this entity is loaded."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._checker.async_add_listener(self.async_write_ha_state)
        )

    async def async_update(self) -> None:
        """Run a manual or initial firmware check."""
        await self._checker.async_refresh()

    async def _async_check_firmware(self) -> FirmwareCheck:
        """Ask Oncharger whether this charger can upgrade from its current version."""
        installed = self.installed_version
        if not isinstance(installed, str) or not installed:
            raise UpdateFailed("Missing installed firmware version")

        device_id = self.coordinator.data.get(CHARGER_NAME_KEY)
        if not device_id:
            raise UpdateFailed("Missing charger ID")
        ocid = str(device_id)
        url = (
            "https://my.oncharger.com/api/check-update/"
            f"{quote(ocid, safe='')}/{quote(installed, safe='')}"
        )
        headers = {
            "x-ocid": ocid,
            "x-password": self._entry.options[FIRMWARE_PASSWORD],
        }
        try:
            async with async_get_clientsession(self.hass).get(
                url, headers=headers, allow_redirects=False, timeout=HTTP_TIMEOUT
            ) as response:
                if response.status != 200:
                    raise UpdateFailed(
                        f"Firmware service returned HTTP {response.status}"
                    )
                payload = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UpdateFailed("Cannot read Oncharger firmware information") from err

        if not isinstance(payload, dict) or not isinstance(payload.get("status"), bool):
            raise UpdateFailed("Invalid firmware check response")

        reported = payload.get("lastVersion")
        if reported is not None and not isinstance(reported, str):
            raise UpdateFailed("Invalid reported firmware version")
        reported = (reported or "").strip() or None
        if payload["status"] and not reported:
            raise UpdateFailed("Missing available firmware version")
        return FirmwareCheck(installed, reported, payload["status"])

    @property
    def available(self) -> bool:
        """Ignore results for an older installation after a firmware change."""
        return (
            super().available
            and self._checker.last_update_success
            and self._checker.data is not None
            and self._checker.data.installed == self.installed_version
        )

    @property
    def installed_version(self) -> str | None:
        """Return the locally reported charger firmware."""
        return self.coordinator.data.get(CHARGER_FIRMWARE_KEY)

    @property
    def latest_version(self) -> str | None:
        """Only advertise firmware that the service offers for this charger."""
        if not self.available:
            return None
        check = self._checker.data
        return check.reported if check.available else check.installed

    @property
    def extra_state_attributes(self) -> dict[str, str | None] | None:
        """Expose lastVersion even when the update is withheld."""
        if not self.available:
            return None
        return {"reported_version": self._checker.data.reported}
