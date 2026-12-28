from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LANGUAGE, EVENT_CORE_CONFIG_UPDATE, Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryError,
    ConfigEntryNotReady,
)

from .const import DOMAIN, IP_ADDRESS
from .coordinator import OnChargerCoordinator
from .oncharger import InvalidAuth, OnCharger

PLATFORMS = [
    Platform.SENSOR,
    Platform.NUMBER,
    Platform.LOCK,
    Platform.SWITCH,
    Platform.UPDATE,
]


async def update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if not entry.data.get(IP_ADDRESS):
        raise ConfigEntryError(
            "Add OnCharger again with the charger’s local IP address.",
        )

    oncharger = OnCharger(entry.data)
    coordinator = OnChargerCoordinator(
        oncharger,
        hass,
    )

    try:
        await coordinator.async_validate_input()
    except InvalidAuth as invalid_auth_error:
        raise ConfigEntryAuthFailed from invalid_auth_error
    except ConnectionError as connection_error:
        raise ConfigEntryNotReady from connection_error

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    # Home Assistant loads entity names and descriptions during platform setup.
    language = hass.config.language
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def _on_config_update(event: Event) -> None:
        if CONF_LANGUAGE in event.data and hass.config.language != language:
            hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(
        hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, _on_config_update)
    )
    entry.async_on_unload(entry.add_update_listener(update_listener))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok
