"""Charging, paper and cover state read from the printer."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .entity import FicheroEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities(
        [
            FicheroFlagSensor(entry, "charging", None, BinarySensorDeviceClass.BATTERY_CHARGING),
            FicheroFlagSensor(entry, "paper_out", "paper_out", BinarySensorDeviceClass.PROBLEM),
            FicheroFlagSensor(entry, "cover_open", "cover_open", BinarySensorDeviceClass.OPENING),
        ]
    )


class FicheroFlagSensor(FicheroEntity, BinarySensorEntity):
    """One flag of the printer's status byte; keeps the last reading."""

    def __init__(self, entry, attribute: str, translation_key: str | None, device_class) -> None:
        super().__init__(entry, attribute)
        self._attribute = attribute
        self._attr_device_class = device_class
        if translation_key:
            self._attr_translation_key = translation_key

    @property
    def is_on(self) -> bool | None:
        return getattr(self._manager, self._attribute)
