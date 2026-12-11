from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries

from .const import DOMAIN


class ZeitplanConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up ha-Zeitplan; access administration is handled by its Lovelace card."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            return self.async_create_entry(title="ha-Zeitplan", data={})
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({}),
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        # OptionsFlow exposes config_entry as a read-only property after
        # Home Assistant has initialized the flow; do not assign it here.
        return ZeitplanOptionsFlow()


class ZeitplanOptionsFlow(config_entries.OptionsFlow):
    """Configure optional integration platforms."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Optional(
                    "calendar_enabled",
                    default=self.config_entry.options.get("calendar_enabled", True),
                ): bool,
                vol.Optional(
                    "calendar_show_vacation_when_false",
                    default=self.config_entry.options.get("calendar_show_vacation_when_false", False),
                ): bool,
                vol.Optional(
                    "calendar_show_home_when_false",
                    default=self.config_entry.options.get("calendar_show_home_when_false", True),
                ): bool,
                vol.Optional(
                    "calendar_show_away_when_false",
                    default=self.config_entry.options.get("calendar_show_away_when_false", True),
                ): bool,
                vol.Optional(
                    "calendar_show_zone_when_false",
                    default=self.config_entry.options.get("calendar_show_zone_when_false", True),
                ): bool,
                vol.Optional(
                    "calendar_show_binary_when_false",
                    default=self.config_entry.options.get("calendar_show_binary_when_false", True),
                ): bool,
                vol.Optional(
                    "calendar_show_state_when_false",
                    default=self.config_entry.options.get("calendar_show_state_when_false", True),
                ): bool,
                vol.Optional(
                    "calendar_show_calendar_when_false",
                    default=self.config_entry.options.get("calendar_show_calendar_when_false", False),
                ): bool,
            }),
        )
