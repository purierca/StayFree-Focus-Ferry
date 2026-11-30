"""Focus Ferry."""
from datetime import timedelta
import logging

from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SyncError, usage

DOMAIN = "focus_ferry"


async def async_setup_entry(hass, entry):
    async def refresh():
        try:
            return await usage(async_get_clientsession(hass), entry.data)
        except (SyncError, ValueError, TypeError, AttributeError, KeyError) as err:
            raise UpdateFailed("Could not read StayFree sessions") from err

    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name=DOMAIN, config_entry=entry,
        update_method=refresh, update_interval=timedelta(minutes=1), always_update=False,
    )
    entry.runtime_data = coordinator
    await coordinator.async_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    entry.async_on_unload(entry.add_update_listener(reload_entry))
    return True


async def reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, ["sensor"])
