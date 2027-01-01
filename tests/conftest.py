from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fitatu.const import DOMAIN

SESSION = {
    "fitatu_user_id": "123",
    "bearer_token": "a",
    "refresh_token": "b",
    "base_url": "https://pl-pl.fitatu.com/api",
}


def item(name, energy, eaten):
    return {"name": name, "energy": energy, "eaten": eaten}


DAY = {
    "totals": {"energy": 1200.0},
    "eaten_totals": {"energy": 700.0},
    "activities": [{"energy": 300.0}],
    "meals": [
        {
            "meal_name": "Śniadanie",
            "meal_time": "08:00",
            "items": [item("Owsianka", 400, True)],
        },
        {
            "meal_name": "Obiad",
            "meal_time": "14:00",
            "items": [item("Kurczak", 300, True), item("Ryż", 200, False)],
        },
        {
            "meal_name": "Kolacja",
            "meal_time": "19:00",
            "items": [item("Kanapka", 300, False)],
        },
        {"meal_name": "Przekąska", "meal_time": "21:00", "items": []},
    ],
}
TARGETS = {"energy": 2000}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def api():
    with (
        patch("custom_components.fitatu.FitatuApiClient") as client_cls,
        patch("custom_components.fitatu.coordinator.FitatuTools") as tools_cls,
    ):

        def build(auth, **kwargs):
            client_cls.return_value.auth.to_session_data.return_value = {
                **SESSION,
                "bearer_token": auth.bearer_token,
            }
            return client_cls.return_value

        client_cls.side_effect = build
        tools_cls.return_value.get_day.return_value = DAY
        tools_cls.return_value.get_targets.return_value = TARGETS
        yield tools_cls.return_value, client_cls.return_value


@pytest.fixture
def entry(hass):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="123",
        data={"email": "a@b.pl", "password": "x", "session": SESSION},
    )
    entry.add_to_hass(hass)
    return entry
