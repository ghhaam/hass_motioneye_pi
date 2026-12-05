"""Einrichtungs-, Reauth- und Optionsflow der Integration."""

import asyncio

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.device_registry import format_mac

from .client import MotionEyePiClient, MotionEyePiAuthError, MotionEyePiError
from .const import (
    CONF_PRIVATE_KEY_PATH,
    CONF_SCAN_INTERVAL,
    CONF_SHUTDOWN_COMMAND,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SHUTDOWN_COMMAND,
    DEFAULT_USERNAME,
    DOMAIN,
)

SCAN_INTERVAL_SCHEMA = vol.All(vol.Coerce(int), vol.Range(min=10, max=3600))

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
        vol.Required(CONF_USERNAME, default=DEFAULT_USERNAME): str,
        vol.Optional(CONF_PRIVATE_KEY_PATH, default=""): str,
        vol.Optional(CONF_PASSWORD, default=""): str,
        vol.Required(CONF_SHUTDOWN_COMMAND, default=DEFAULT_SHUTDOWN_COMMAND): str,
        vol.Required(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): SCAN_INTERVAL_SCHEMA,
    }
)

REAUTH_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_PRIVATE_KEY_PATH, default=""): str,
        vol.Optional(CONF_PASSWORD, default=""): str,
    }
)


def _client(entry_data: dict) -> MotionEyePiClient:
    """Client aus den Eintragdaten bauen."""
    return MotionEyePiClient(
        entry_data[CONF_HOST],
        entry_data[CONF_PORT],
        entry_data[CONF_USERNAME],
        entry_data[CONF_PASSWORD],
        entry_data[CONF_PRIVATE_KEY_PATH],
        entry_data[CONF_SHUTDOWN_COMMAND],
    )


class MotionEyePiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Einrichtung über die Benutzeroberfläche."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        """Adresse und SSH-Zugang prüfen und den Eintrag anlegen."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input[CONF_PRIVATE_KEY_PATH] and not user_input[CONF_PASSWORD]:
                errors["base"] = "auth_missing"
            else:
                client = _client(user_input)
                try:
                    info = await asyncio.to_thread(client.get_info)
                except MotionEyePiAuthError:
                    errors["base"] = "invalid_auth"
                except MotionEyePiError:
                    errors["base"] = "cannot_connect"
                else:
                    mac = format_mac(info["mac"])
                    await self.async_set_unique_id(mac)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=info["hostname"] or mac,
                        data={
                            CONF_HOST: user_input[CONF_HOST],
                            CONF_PORT: user_input[CONF_PORT],
                            CONF_USERNAME: user_input[CONF_USERNAME],
                            CONF_PRIVATE_KEY_PATH: user_input[CONF_PRIVATE_KEY_PATH],
                            CONF_PASSWORD: user_input[CONF_PASSWORD],
                            CONF_SHUTDOWN_COMMAND: user_input[CONF_SHUTDOWN_COMMAND],
                        },
                        options={CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL]},
                    )
        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data) -> ConfigFlowResult:
        """Der Pi hat die SSH-Anmeldung abgelehnt."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None) -> ConfigFlowResult:
        """Neuen Zugang prüfen und den Eintrag aktualisieren."""
        entry = self._get_reauth_entry()
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm", data_schema=REAUTH_SCHEMA)

        if not user_input[CONF_PRIVATE_KEY_PATH] and not user_input[CONF_PASSWORD]:
            return self.async_show_form(
                step_id="reauth_confirm", data_schema=REAUTH_SCHEMA, errors={"base": "auth_missing"}
            )

        client = _client({**entry.data, **user_input})
        try:
            await asyncio.to_thread(client.get_info)
        except MotionEyePiAuthError:
            return self.async_show_form(
                step_id="reauth_confirm", data_schema=REAUTH_SCHEMA, errors={"base": "invalid_auth"}
            )
        except MotionEyePiError:
            return self.async_show_form(
                step_id="reauth_confirm", data_schema=REAUTH_SCHEMA, errors={"base": "cannot_connect"}
            )

        self.hass.config_entries.async_update_entry(entry, data={**entry.data, **user_input})
        await self.hass.config_entries.async_reload(entry.entry_id)
        return self.async_abort(reason="reauth_successful")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Optionsflow bereitstellen."""
        return MotionEyePiOptionsFlow()


class MotionEyePiOptionsFlow(OptionsFlow):
    """Leseintervall und Shutdown-Befehl ändern."""

    async def async_step_init(self, user_input=None) -> ConfigFlowResult:
        """Die Optionen speichern."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self.config_entry.options
        data = self.config_entry.data
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ): SCAN_INTERVAL_SCHEMA,
                    vol.Required(
                        CONF_SHUTDOWN_COMMAND,
                        default=data[CONF_SHUTDOWN_COMMAND],
                    ): str,
                }
            ),
        )
