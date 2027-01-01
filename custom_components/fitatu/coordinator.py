from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
import logging
from typing import Any

from fitatu_api import FitatuApiClient, FitatuApiError, FitatuAuthError, FitatuTools
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ADD_ACTIVITY,
    CONF_ONLY_EATEN,
    CONF_SESSION,
    DOMAIN,
    SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class FitatuData:
    consumed: float
    target: float | None
    burned: float
    remaining: float | None
    last_meal: dict[str, Any] | None = field(default=None)


def compute(
    day: dict[str, Any],
    targets: dict[str, Any],
    *,
    only_eaten: bool,
    add_activity: bool,
) -> FitatuData:
    consumed = (day["eaten_totals"] if only_eaten else day["totals"])["energy"]
    burned = round(sum(activity["energy"] for activity in day["activities"]), 2)
    target = targets.get("energy")
    remaining = None
    if target is not None:
        remaining = round(target + (burned if add_activity else 0) - consumed, 2)

    last_meal = None
    for index, meal in enumerate(day["meals"]):
        items = [item for item in meal["items"] if item["eaten"] or not only_eaten]
        if not items:
            continue
        order = (meal["meal_time"] or "", index)
        if last_meal is None or order >= last_meal["order"]:
            last_meal = {
                "order": order,
                "name": meal["meal_name"],
                "time": meal["meal_time"],
                "energy": round(sum(item["energy"] for item in items), 2),
                "items": [item["name"] for item in items],
            }
    if last_meal:
        del last_meal["order"]
    return FitatuData(consumed, target, burned, remaining, last_meal)


class FitatuCoordinator(DataUpdateCoordinator[FitatuData]):
    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: FitatuApiClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = client
        self._tools = FitatuTools(client)

    async def _async_update_data(self) -> FitatuData:
        today = dt_util.now().date()
        try:
            try:
                day, targets = await self.hass.async_add_executor_job(
                    self._fetch, today
                )
            except FitatuAuthError as err:
                _LOGGER.info("Fitatu session expired (%s), signing in again", err)
                await self.hass.async_add_executor_job(self._login)
                day, targets = await self.hass.async_add_executor_job(
                    self._fetch, today
                )
        except FitatuAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FitatuApiError as err:
            raise UpdateFailed(str(err)) from err
        self._save_refreshed_tokens()
        options = self.config_entry.options
        return compute(
            day,
            targets,
            only_eaten=options.get(CONF_ONLY_EATEN, False),
            add_activity=options.get(CONF_ADD_ACTIVITY, False),
        )

    def _fetch(self, day: date) -> tuple[dict[str, Any], dict[str, Any]]:
        iso = day.isoformat()
        return self._tools.get_day(iso), self._tools.get_targets(iso)

    def _login(self) -> None:
        password = self.config_entry.data.get(CONF_PASSWORD)
        if not password:
            raise FitatuAuthError("no stored password")
        client = FitatuApiClient.login(
            self.config_entry.data[CONF_EMAIL], password, persist_tokens=False
        )
        self.client.close()
        self.client = client
        self._tools = FitatuTools(client)

    def _save_refreshed_tokens(self) -> None:
        session = self.client.auth.to_session_data(include_tokens=True)
        if session != self.config_entry.data[CONF_SESSION]:
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                data={**self.config_entry.data, CONF_SESSION: session},
            )
