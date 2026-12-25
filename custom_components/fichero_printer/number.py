"""Number entities for settings that are tuned while printing."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfLength, UnitOfTime

from .const import (
    CONF_FONT_SIZE,
    CONF_IDLE_OFF,
    CONF_LABEL_LENGTH,
    CONF_MARGIN,
    CONF_OFFSET,
    MAX_FONT_SIZE,
    MAX_IDLE_OFF,
    MAX_MARGIN,
    MAX_OFFSET_MM,
    MIN_FONT_SIZE,
    MODEL_A4,
)
from .entity import FicheroEntity
from .settings import entry_settings, printer_model


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([FicheroIdleOffNumber(entry)])
    if printer_model(entry_settings(entry)) == MODEL_A4:
        async_add_entities([FicheroMarginNumber(entry), FicheroFontSizeNumber(entry)])
    else:
        async_add_entities([FicheroOffsetNumber(entry), FicheroLabelLengthNumber(entry)])


class FicheroIdleOffNumber(FicheroEntity, NumberEntity):
    """Minutes without a job until the printer is switched off (0 = never)."""

    _attr_translation_key = "idle_off"
    _attr_icon = "mdi:timer-off-outline"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 0
    _attr_native_max_value = MAX_IDLE_OFF
    _attr_native_step = 5
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_mode = NumberMode.BOX

    def __init__(self, entry) -> None:
        super().__init__(entry, CONF_IDLE_OFF)

    @property
    def native_value(self) -> int:
        return int(self.settings[CONF_IDLE_OFF])

    async def async_set_native_value(self, value: float) -> None:
        # The new time counts from now.
        self._manager.mark_used()
        self._store_setting(CONF_IDLE_OFF, int(round(value)))


class FicheroOffsetNumber(FicheroEntity, NumberEntity):
    """Shift the content along the label (positive = right in reading direction)."""

    _attr_translation_key = "offset"
    _attr_icon = "mdi:arrow-left-right"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = -MAX_OFFSET_MM
    _attr_native_max_value = MAX_OFFSET_MM
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = UnitOfLength.MILLIMETERS
    _attr_mode = NumberMode.BOX

    def __init__(self, entry) -> None:
        super().__init__(entry, CONF_OFFSET)

    @property
    def native_value(self) -> float:
        return float(self.settings[CONF_OFFSET])

    async def async_set_native_value(self, value: float) -> None:
        self._store_setting(CONF_OFFSET, round(value * 2) / 2)


class FicheroLabelLengthNumber(FicheroEntity, NumberEntity):
    """Physical label length along the paper."""

    _attr_translation_key = "label_length"
    _attr_icon = "mdi:ruler"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 10
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfLength.MILLIMETERS
    _attr_mode = NumberMode.BOX

    def __init__(self, entry) -> None:
        super().__init__(entry, CONF_LABEL_LENGTH)

    @property
    def native_value(self) -> int:
        return int(self.settings[CONF_LABEL_LENGTH])

    async def async_set_native_value(self, value: float) -> None:
        self._store_setting(CONF_LABEL_LENGTH, int(round(value)))


class FicheroMarginNumber(FicheroEntity, NumberEntity):
    """Blank border around an A4 page."""

    _attr_translation_key = "margin"
    _attr_icon = "mdi:border-outside"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 0
    _attr_native_max_value = MAX_MARGIN
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfLength.MILLIMETERS
    _attr_mode = NumberMode.BOX

    def __init__(self, entry) -> None:
        super().__init__(entry, CONF_MARGIN)

    @property
    def native_value(self) -> float:
        return float(self.settings[CONF_MARGIN])

    async def async_set_native_value(self, value: float) -> None:
        self._store_setting(CONF_MARGIN, round(value))


class FicheroFontSizeNumber(FicheroEntity, NumberEntity):
    """Font size used when a print does not set one."""

    _attr_translation_key = "font_size"
    _attr_icon = "mdi:format-size"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = MIN_FONT_SIZE
    _attr_native_max_value = MAX_FONT_SIZE
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "pt"
    _attr_mode = NumberMode.BOX

    def __init__(self, entry) -> None:
        super().__init__(entry, CONF_FONT_SIZE)

    @property
    def native_value(self) -> int:
        return int(self.settings[CONF_FONT_SIZE])

    async def async_set_native_value(self, value: float) -> None:
        self._store_setting(CONF_FONT_SIZE, int(round(value)))
