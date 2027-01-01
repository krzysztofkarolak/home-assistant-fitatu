from __future__ import annotations

from fitatu_api import FitatuApiClient, FitatuAuthContext
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import CONF_SESSION
from .coordinator import FitatuCoordinator

PLATFORMS = [Platform.SENSOR]

type FitatuConfigEntry = ConfigEntry[FitatuCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: FitatuConfigEntry) -> bool:
    client = await hass.async_add_executor_job(
        _build_client, dict(entry.data[CONF_SESSION])
    )
    coordinator = FitatuCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FitatuConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await hass.async_add_executor_job(entry.runtime_data.client.close)
    return unloaded


def _build_client(session: dict) -> FitatuApiClient:
    return FitatuApiClient(
        FitatuAuthContext.from_session_data(session), persist_tokens=False
    )
