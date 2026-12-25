"""Config and options flow for Fichero Label Printer."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    A4_PROTOCOLS,
    CHANNELS,
    CONF_A4_PROTOCOL,
    CONF_A4_WIDTH,
    CONF_WRITE_MODE,
    WRITE_MODES,
    CONF_A4_BANDS,
    A4_BAND_MODES,
    CONF_A4_FEED,
    A4_FEED_MODES,
    CONF_ADDRESS,
    CONF_CHANNEL,
    CONF_CHUNK_DELAY,
    DEFAULT_CHUNK_DELAY,
    CONF_DENSITY,
    CONF_FEED,
    CONF_FONT_SIZE,
    CONF_IDLE_OFF,
    CONF_LABEL_LENGTH,
    CONF_MARGIN,
    CONF_MODEL,
    CONF_OFFSET,
    CONF_POWER_OFF_ON_DISCONNECT,
    CONF_STARTUP_DELAY,
    CONF_SWITCHBOT_ENTITY,
    DEFAULT_IDLE_OFF,
    DEFAULT_NAMES,
    DENSITY_LEVELS,
    DOMAIN,
    MAX_FEED,
    MAX_FONT_SIZE,
    MAX_IDLE_OFF,
    MAX_MARGIN,
    MAX_OFFSET_MM,
    MIN_FONT_SIZE,
    MODEL_A4,
    MODEL_AUTO,
    MODEL_D11S,
    MODELS,
)
from .settings import DEFAULTS, entry_settings, model_from_name, printer_model, switchbot_entity

# Reloads the entry after the options are saved (HA 2025.8+). Older cores fall
# back to an update listener registered in async_setup_entry.
OptionsFlowBase = getattr(config_entries, "OptionsFlowWithReload", config_entries.OptionsFlow)

_SWITCHBOT_SELECTOR = selector.EntitySelector(
    selector.EntitySelectorConfig(domain=["switch", "button", "input_button"])
)
_DENSITY_SELECTORS = {
    model: selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[str(level) for level in range(DENSITY_LEVELS[model])],
            mode=selector.SelectSelectorMode.LIST,
            translation_key="density" if model == MODEL_D11S else "density_a4",
        )
    )
    for model in MODELS
}
_OFFSET_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=-MAX_OFFSET_MM,
        max=MAX_OFFSET_MM,
        step=0.5,
        unit_of_measurement="mm",
        mode=selector.NumberSelectorMode.SLIDER,
    )
)
_MARGIN_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=0, max=MAX_MARGIN, step=1, unit_of_measurement="mm", mode=selector.NumberSelectorMode.SLIDER
    )
)
_FEED_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(min=0, max=MAX_FEED, step=1, unit_of_measurement="mm", mode=selector.NumberSelectorMode.SLIDER)
)
_FONT_SIZE_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=MIN_FONT_SIZE, max=MAX_FONT_SIZE, step=1, unit_of_measurement="pt", mode=selector.NumberSelectorMode.BOX
    )
)
_IDLE_OFF_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=0, max=MAX_IDLE_OFF, step=5, unit_of_measurement="min", mode=selector.NumberSelectorMode.BOX
    )
)
_CHANNEL_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(options=list(CHANNELS), mode=selector.SelectSelectorMode.DROPDOWN, translation_key="channel")
)
_CHUNK_DELAY_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(min=0, max=100, step=1, unit_of_measurement="ms", mode=selector.NumberSelectorMode.BOX)
)
_A4_PROTOCOL_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(options=list(A4_PROTOCOLS), mode=selector.SelectSelectorMode.LIST, translation_key="a4_protocol")
)
_A4_WIDTH_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(options=["1632", "1648", "1680"], mode=selector.SelectSelectorMode.LIST, translation_key="a4_width")
)
_WRITE_MODE_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(options=list(WRITE_MODES), mode=selector.SelectSelectorMode.LIST, translation_key="write_mode")
)
_A4_BANDS_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(options=list(A4_BAND_MODES), mode=selector.SelectSelectorMode.LIST, translation_key="a4_bands")
)
_A4_FEED_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(options=list(A4_FEED_MODES), mode=selector.SelectSelectorMode.LIST, translation_key="a4_feed")
)
_MODEL_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[MODEL_AUTO, *MODELS], mode=selector.SelectSelectorMode.LIST, translation_key="model"
    )
)


def _settings_schema(current: dict[str, Any], model: str = MODEL_D11S) -> dict:
    """Fields shared by setup and options, pre-filled with the current values."""
    switchbot = switchbot_entity(current)
    density = min(DENSITY_LEVELS[model] - 1, max(0, int(current[CONF_DENSITY])))
    schema = {
        # Optional: without a SwitchBot the printer is switched on by hand and
        # Home Assistant connects as soon as it advertises.
        vol.Optional(
            CONF_SWITCHBOT_ENTITY,
            description={"suggested_value": switchbot} if switchbot else None,
        ): _SWITCHBOT_SELECTOR,
        vol.Required(CONF_STARTUP_DELAY, default=float(current[CONF_STARTUP_DELAY])): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=30)
        ),
    }
    if model == MODEL_A4:
        schema.update({
            vol.Required(CONF_DENSITY, default=str(density)): _DENSITY_SELECTORS[model],
            vol.Required(CONF_MARGIN, default=float(current[CONF_MARGIN])): _MARGIN_SELECTOR,
            vol.Required(CONF_FONT_SIZE, default=float(current[CONF_FONT_SIZE])): _FONT_SIZE_SELECTOR,
            vol.Required(CONF_FEED, default=float(current[CONF_FEED])): _FEED_SELECTOR,
            vol.Required(CONF_CHANNEL, default=str(current[CONF_CHANNEL])): _CHANNEL_SELECTOR,
            vol.Required(CONF_CHUNK_DELAY, default=float(current[CONF_CHUNK_DELAY])): _CHUNK_DELAY_SELECTOR,
            vol.Required(CONF_WRITE_MODE, default=str(current[CONF_WRITE_MODE])): _WRITE_MODE_SELECTOR,
            vol.Required(CONF_A4_PROTOCOL, default=str(current[CONF_A4_PROTOCOL])): _A4_PROTOCOL_SELECTOR,
            vol.Required(CONF_A4_WIDTH, default=str(current[CONF_A4_WIDTH])): _A4_WIDTH_SELECTOR,
            vol.Required(CONF_A4_BANDS, default=str(current[CONF_A4_BANDS])): _A4_BANDS_SELECTOR,
            vol.Required(CONF_A4_FEED, default=str(current[CONF_A4_FEED])): _A4_FEED_SELECTOR,
        })
    else:
        schema.update({
            vol.Required(CONF_LABEL_LENGTH, default=int(current[CONF_LABEL_LENGTH])): vol.All(
                vol.Coerce(int), vol.Range(min=10, max=100)
            ),
            vol.Required(CONF_DENSITY, default=str(density)): _DENSITY_SELECTORS[model],
            vol.Required(CONF_OFFSET, default=float(current[CONF_OFFSET])): _OFFSET_SELECTOR,
        })
    schema[vol.Required(CONF_IDLE_OFF, default=float(current[CONF_IDLE_OFF]))] = _IDLE_OFF_SELECTOR
    schema[vol.Required(
        CONF_POWER_OFF_ON_DISCONNECT, default=bool(current[CONF_POWER_OFF_ON_DISCONNECT])
    )] = bool
    return schema


def _clean(user_input: dict[str, Any], model: str = MODEL_D11S) -> dict[str, Any]:
    """Normalise form values; an empty SwitchBot field means 'none'."""
    data = dict(user_input)
    data[CONF_SWITCHBOT_ENTITY] = (data.get(CONF_SWITCHBOT_ENTITY) or "").strip()
    data[CONF_DENSITY] = int(data[CONF_DENSITY])
    data[CONF_IDLE_OFF] = int(round(float(data.get(CONF_IDLE_OFF, DEFAULT_IDLE_OFF))))
    if model == MODEL_A4:
        data[CONF_MARGIN] = float(round(float(data[CONF_MARGIN])))
        data[CONF_FONT_SIZE] = int(round(float(data[CONF_FONT_SIZE])))
        data[CONF_FEED] = int(round(float(data.get(CONF_FEED, 20))))
        data[CONF_CHUNK_DELAY] = int(round(float(data.get(CONF_CHUNK_DELAY, DEFAULT_CHUNK_DELAY))))
        data[CONF_CHANNEL] = data.get(CONF_CHANNEL) or "auto"
        data[CONF_WRITE_MODE] = data.get(CONF_WRITE_MODE) or "fast"
        data[CONF_A4_PROTOCOL] = data.get(CONF_A4_PROTOCOL) or "app"
        data[CONF_A4_WIDTH] = int(data.get(CONF_A4_WIDTH) or 1648)
        data[CONF_A4_BANDS] = data.get(CONF_A4_BANDS) or "single"
        data[CONF_A4_FEED] = data.get(CONF_A4_FEED) or "command"
    else:
        data[CONF_LABEL_LENGTH] = int(data[CONF_LABEL_LENGTH])
        data[CONF_OFFSET] = round(float(data[CONF_OFFSET]) * 2) / 2
    if not data[CONF_SWITCHBOT_ENTITY]:
        # Pressing nothing on disconnect is the only meaningful choice.
        data[CONF_POWER_OFF_ON_DISCONNECT] = False
    return data


class FicheroConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a Fichero printer without requiring it to be awake."""

    VERSION = 1

    def __init__(self) -> None:
        self._base: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return FicheroOptionsFlow()

    def _discovered(self) -> dict[str, str]:
        """Nearby Fichero printers that are not set up yet, by address."""
        try:
            from homeassistant.components import bluetooth

            infos = list(bluetooth.async_discovered_service_info(self.hass, connectable=True) or [])
        except Exception:  # Bluetooth not set up: the address can still be typed
            return {}
        configured = {unique_id for unique_id in self._async_current_ids() if unique_id}
        found = {}
        for info in infos:
            name = info.name or ""
            if not (model_from_name(name) or name.lower().startswith(("fichero", "d11s_"))):
                continue
            if info.address.lower() not in configured:
                found[info.address.upper()] = name
        return found

    async def async_step_user(self, user_input=None):
        discovered = self._discovered()
        if user_input is not None:
            address = (user_input.get(CONF_ADDRESS) or "").strip().upper()
            model = user_input.get(CONF_MODEL) or MODEL_AUTO
            if model == MODEL_AUTO:
                model = (
                    model_from_name(discovered.get(address))
                    or model_from_name(user_input.get(CONF_NAME))
                    or MODEL_D11S
                )
            name = (user_input.get(CONF_NAME) or "").strip() or DEFAULT_NAMES[model]
            await self.async_set_unique_id((address or name).lower())
            self._abort_if_unique_id_configured()
            self._base = {CONF_NAME: name, CONF_ADDRESS: address, CONF_MODEL: model}
            return await self.async_step_settings()

        options = [
            selector.SelectOptionDict(value=address, label=f"{name} ({address})")
            for address, name in discovered.items()
        ]
        schema = vol.Schema(
            {
                vol.Optional(CONF_ADDRESS): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=options, custom_value=True, mode=selector.SelectSelectorMode.DROPDOWN
                    )
                ),
                vol.Required(CONF_MODEL, default=MODEL_AUTO): _MODEL_SELECTOR,
                vol.Optional(CONF_NAME): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_settings(self, user_input=None):
        model = self._base[CONF_MODEL]
        if user_input is not None:
            return self.async_create_entry(
                title=self._base[CONF_NAME], data={**self._base, **_clean(user_input, model)}
            )
        return self.async_show_form(
            step_id="settings",
            data_schema=vol.Schema(_settings_schema({**DEFAULTS, **self._base}, model)),
            description_placeholders={"name": self._base[CONF_NAME]},
        )


class FicheroOptionsFlow(OptionsFlowBase):
    """Change label or page, print and power settings after setup."""

    async def async_step_init(self, user_input=None):
        current = entry_settings(self.config_entry)
        model = printer_model(current)
        if user_input is not None:
            return self.async_create_entry(data=_clean(user_input, model))
        return self.async_show_form(
            step_id="init", data_schema=vol.Schema(_settings_schema(current, model))
        )
