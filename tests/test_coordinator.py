from unittest.mock import MagicMock, patch

from fitatu_api import FitatuAuthError

from custom_components.fitatu.coordinator import compute

from .conftest import DAY, SESSION, TARGETS


def test_compute_all():
    data = compute(DAY, TARGETS, only_eaten=False, add_activity=False)
    assert (data.consumed, data.remaining, data.burned) == (1200, 800, 300)
    assert data.last_meal == {
        "name": "Kolacja",
        "time": "19:00",
        "energy": 300,
        "items": ["Kanapka"],
    }


def test_compute_eaten_with_activity():
    data = compute(DAY, TARGETS, only_eaten=True, add_activity=True)
    assert (data.consumed, data.remaining) == (700, 1600)
    assert data.last_meal["name"] == "Obiad"
    assert data.last_meal["items"] == ["Kurczak"]


def test_compute_empty_day():
    day = {
        "totals": {"energy": 0.0},
        "eaten_totals": {"energy": 0.0},
        "activities": [],
        "meals": [],
    }
    data = compute(day, {"energy": None}, only_eaten=False, add_activity=True)
    assert (data.consumed, data.remaining, data.last_meal) == (0, None, None)


async def test_sensors(hass, api, entry):
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.fitatu_calories_consumed").state == "1200.0"
    remaining = hass.states.get("sensor.fitatu_calories_remaining")
    assert remaining.state == "800.0"
    assert remaining.attributes["target"] == 2000
    last = hass.states.get("sensor.fitatu_last_meal")
    assert last.state == "Kolacja"
    assert last.attributes["items"] == ["Kanapka"]


async def test_refreshed_tokens_are_saved(hass, api, entry):
    _, client = api
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    client.auth.to_session_data.return_value = {**SESSION, "bearer_token": "new"}
    await entry.runtime_data.async_refresh()
    assert entry.data["session"]["bearer_token"] == "new"


async def test_expired_session_signs_in_again(hass, api, entry):
    tools, _ = api
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    fresh = MagicMock()
    fresh.auth.to_session_data.return_value = {**SESSION, "bearer_token": "relogged"}
    tools.get_day.side_effect = [FitatuAuthError("Invalid JWT Token"), DAY]
    with patch(
        "custom_components.fitatu.coordinator.FitatuApiClient.login",
        return_value=fresh,
    ) as login:
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()

    login.assert_called_once_with("a@b.pl", "x", persist_tokens=False)
    assert entry.data["session"]["bearer_token"] == "relogged"
    assert hass.states.get("sensor.fitatu_calories_consumed").state == "1200.0"
    assert not hass.config_entries.flow.async_progress()


async def test_wrong_password_starts_reauth(hass, api, entry):
    tools, _ = api
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    tools.get_day.side_effect = FitatuAuthError("Invalid JWT Token")
    with patch(
        "custom_components.fitatu.coordinator.FitatuApiClient.login",
        side_effect=FitatuAuthError("wrong"),
    ):
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()

    flows = hass.config_entries.flow.async_progress()
    assert flows[0]["step_id"] == "reauth_confirm"
