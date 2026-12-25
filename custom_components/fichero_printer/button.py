"""Buttons: feed paper, print a sample, switch off, re-learn the label gap."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory

from .const import MODEL_A4
from .entity import FicheroEntity
from .settings import entry_settings, printer_model


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    buttons = [FicheroFeedButton(entry), FicheroTestPrintButton(entry), FicheroPowerOffButton(entry)]
    # The A4 printer feeds continuous paper: there is no gap to learn.
    if printer_model(entry_settings(entry)) != MODEL_A4:
        buttons.append(FicheroCalibrateGapButton(entry))
    async_add_entities(buttons)


class FicheroFeedButton(FicheroEntity, ButtonEntity):
    """Advance to the next label, or feed the A4 roll past the tear bar."""

    _attr_translation_key = "feed"
    _attr_icon = "mdi:paper-roll-outline"

    def __init__(self, entry) -> None:
        super().__init__(entry, "feed")

    async def async_press(self) -> None:
        await self._manager.async_feed()


class FicheroTestPrintButton(FicheroEntity, ButtonEntity):
    """Print one sample with the current settings."""

    _attr_translation_key = "test_print"
    _attr_icon = "mdi:printer-check"

    def __init__(self, entry) -> None:
        super().__init__(entry, "test_print")

    async def async_press(self) -> None:
        await self._manager.async_test_print()


class FicheroPowerOffButton(FicheroEntity, ButtonEntity):
    """Let the printer switch itself off after a minute."""

    _attr_translation_key = "power_off"
    _attr_icon = "mdi:power"

    def __init__(self, entry) -> None:
        super().__init__(entry, "power_off")

    async def async_press(self) -> None:
        await self._manager.async_power_off()


class FicheroCalibrateGapButton(FicheroEntity, ButtonEntity):
    """Recover a printer that feeds blank labels after losing gap detection."""

    _attr_translation_key = "calibrate_gap"
    _attr_icon = "mdi:tape-measure"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry) -> None:
        super().__init__(entry, "calibrate_gap")

    async def async_press(self) -> None:
        await self._manager.async_calibrate_gap()
