"""Pair a StayFree device and select an optional phone."""
import secrets
import string
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig
from . import DOMAIN
from .api import SyncError, pair


class Flow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.identity = "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(13))

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors = {}
        if user_input:
            code = user_input["code"].strip()
            if len(code) != 6 or not code.isascii() or not code.isdigit():
                errors["code"] = "invalid_code"
            else:
                try:
                    key = await pair(
                        async_get_clientsession(self.hass), self.identity,
                        self.hass.config.time_zone, code,
                    )
                except SyncError:
                    errors["base"] = "pair_failed"
                else:
                    return self.async_create_entry(
                        title="Focus Ferry", data={"key": key, "install_id": self.identity}
                    )
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required("code"): str}), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()


class Options(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        schema = vol.Schema({
            vol.Optional("source"): EntitySelector(EntitySelectorConfig(domain="sensor", integration="mobile_app"))
        })
        return self.async_show_form(step_id="init", data_schema=self.add_suggested_values_to_schema(schema, self.config_entry.options))
