"""Print density as a select entity."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory

from .const import CONF_DENSITY, DENSITY_LEVELS, MODEL_A4
from .entity import FicheroEntity
from .settings import entry_settings, printer_model

DENSITIES = ["light", "medium", "dark"]
A4_DENSITIES = [str(level) for level in range(1, DENSITY_LEVELS[MODEL_A4] + 1)]


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    if printer_model(entry_settings(entry)) == MODEL_A4:
        async_add_entities([FicheroA4DensitySelect(entry)])
    else:
        async_add_entities([FicheroDensitySelect(entry)])


class FicheroDensitySelect(FicheroEntity, SelectEntity):
    """How dark the printer burns the label."""

    _attr_translation_key = "density"
    _attr_icon = "mdi:contrast-box"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = DENSITIES

    def __init__(self, entry) -> None:
        super().__init__(entry, CONF_DENSITY)

    @property
    def current_option(self) -> str:
        return self.options[min(len(self.options) - 1, max(0, int(self.settings[CONF_DENSITY])))]

    async def async_select_option(self, option: str) -> None:
        self._store_setting(CONF_DENSITY, self.options.index(option))


class FicheroA4DensitySelect(FicheroDensitySelect):
    """Five darkness levels of the A4 printer."""

    _attr_translation_key = "density_a4"
    _attr_options = A4_DENSITIES
