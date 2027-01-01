from unittest.mock import patch

from fitatu_api import FitatuApiError, FitatuAuthError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fitatu.const import DOMAIN

from .conftest import SESSION

USER_INPUT = {"email": "a@b.pl", "password": "x"}


async def test_user_flow(hass, api):
    with patch("custom_components.fitatu.config_flow._login", return_value=SESSION):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
        await hass.async_block_till_done()

    assert result["type"] == "create_entry"
    assert result["title"] == "a@b.pl"
    assert result["result"].unique_id == "123"
    assert result["data"]["password"] == "x"


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (FitatuAuthError("no"), "invalid_auth"),
        (FitatuApiError("down"), "cannot_connect"),
    ],
)
async def test_user_flow_errors(hass, error, expected):
    with patch("custom_components.fitatu.config_flow._login", side_effect=error):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
    assert result["errors"] == {"base": expected}


async def test_already_configured(hass, entry):
    with patch("custom_components.fitatu.config_flow._login", return_value=SESSION):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
    assert result["reason"] == "already_configured"


async def test_reauth(hass, api):
    tools, _ = api
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="123",
        data={"email": "a@b.pl", "session": SESSION},
    )
    entry.add_to_hass(hass)
    tools.get_day.side_effect = FitatuAuthError("expired")
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress()
    assert flows[0]["step_id"] == "reauth_confirm"

    tools.get_day.side_effect = None
    fresh = {**SESSION, "bearer_token": "fresh"}
    with patch("custom_components.fitatu.config_flow._login", return_value=fresh):
        result = await hass.config_entries.flow.async_configure(
            flows[0]["flow_id"], {"password": "x"}
        )
        await hass.async_block_till_done()

    assert result["reason"] == "reauth_successful"
    assert entry.data["session"]["bearer_token"] == "fresh"
    assert entry.data["password"] == "x"
    assert entry.state.value == "loaded"


async def test_options(hass, api, entry):
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"only_eaten": True, "add_activity": True}
    )
    await hass.async_block_till_done()

    assert hass.states.get("sensor.fitatu_calories_remaining").state == "1600.0"
    assert hass.states.get("sensor.fitatu_last_meal").state == "Obiad"
