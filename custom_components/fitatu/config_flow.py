from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from fitatu_api import FitatuApiClient, FitatuApiError, FitatuAuthError
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import callback
import voluptuous as vol

from .const import CONF_ADD_ACTIVITY, CONF_ONLY_EATEN, CONF_SESSION, DOMAIN


def _login(email: str, password: str) -> dict[str, Any]:
    with FitatuApiClient.login(email, password, persist_tokens=False) as client:
        return client.auth.to_session_data(include_tokens=True)


class FitatuConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> FitatuOptionsFlow:
        return FitatuOptionsFlow()

    async def _try_login(
        self, email: str, password: str, errors: dict[str, str]
    ) -> dict[str, Any] | None:
        try:
            session = await self.hass.async_add_executor_job(_login, email, password)
        except FitatuAuthError:
            errors["base"] = "invalid_auth"
        except FitatuApiError:
            errors["base"] = "cannot_connect"
        else:
            if session.get("fitatu_user_id"):
                return session
            errors["base"] = "cannot_connect"
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            session = await self._try_login(
                user_input[CONF_EMAIL], user_input[CONF_PASSWORD], errors
            )
            if session:
                await self.async_set_unique_id(session["fitatu_user_id"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_EMAIL],
                    data={
                        CONF_EMAIL: user_input[CONF_EMAIL],
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                        CONF_SESSION: session,
                    },
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_EMAIL): str, vol.Required(CONF_PASSWORD): str}
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            session = await self._try_login(
                entry.data[CONF_EMAIL], user_input[CONF_PASSWORD], errors
            )
            if session:
                await self.async_set_unique_id(session["fitatu_user_id"])
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                        CONF_SESSION: session,
                    },
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            description_placeholders={"email": entry.data[CONF_EMAIL]},
            errors=errors,
        )


class FitatuOptionsFlow(OptionsFlowWithReload):
    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        schema = vol.Schema(
            {
                vol.Required(CONF_ONLY_EATEN, default=False): bool,
                vol.Required(CONF_ADD_ACTIVITY, default=False): bool,
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema, self.config_entry.options
            ),
        )
