"""DISTILLER PRO local polling."""
from datetime import timedelta
import asyncio
import logging
import aiohttp
from homeassistant.core import callback
from homeassistant.const import CONF_HOST, CONF_API_KEY, Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .api import fetch_state, InvalidAuth
from .names import channel_names

DOMAIN = "distiller_pro"
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]

async def async_setup_entry(hass, entry):
    session = async_get_clientsession(hass)
    async def update():
        try:
            data = await fetch_state(session, entry.data[CONF_HOST], entry.data[CONF_API_KEY])
            if data["id"] != entry.unique_id:
                raise ValueError("Controller identity changed")
            return data
        except (InvalidAuth, aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise UpdateFailed("Controller unavailable or API key rejected") from err

    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__),
        name=DOMAIN, update_method=update, update_interval=timedelta(seconds=15),
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # Re-add existing entities only when the controller's labels really change.
    # HA updates original_name during platform setup; user overrides and IDs stay intact.
    names = channel_names(coordinator.data)
    reload_pending = False

    @callback
    def sync_names():
        nonlocal reload_pending
        if not coordinator.last_update_success or reload_pending:
            return
        current = channel_names(coordinator.data)
        if current is not None and current != names:
            reload_pending = True
            hass.async_create_task(hass.config_entries.async_reload(entry.entry_id))

    entry.async_on_unload(coordinator.async_add_listener(sync_names))
    return True

async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id, None)
        return True
    return False
