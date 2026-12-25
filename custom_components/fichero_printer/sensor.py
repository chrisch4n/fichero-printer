"""Connection-status sensor for the Fichero printer."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.const import CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo

from .const import CONF_FONT_SIZE, CONF_LABEL_LENGTH, CONF_MARGIN, CONF_OFFSET, DOMAIN, MODEL_A4, MODEL_LABELS
from .entity import FicheroEntity
from .settings import entry_settings, printer_model, switchbot_entity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([FicheroStatusSensor(entry), FicheroBatterySensor(entry), FicheroLastPrintSensor(entry)])


class FicheroBatterySensor(FicheroEntity, SensorEntity):
    """Battery level, read while connected; keeps the last reading."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, entry) -> None:
        super().__init__(entry, "battery")

    @property
    def native_value(self) -> int | None:
        return self._manager.battery

    @property
    def icon(self) -> str | None:
        # The device class icon does not show charging.
        if self._manager.charging and self._manager.battery is not None:
            level = min(100, max(10, round(self._manager.battery / 10) * 10))
            return "mdi:battery-charging-100" if level == 100 else f"mdi:battery-charging-{level}"
        return None


class FicheroLastPrintSensor(FicheroEntity, SensorEntity):
    """When the last print finished; kept across restarts."""

    _attr_translation_key = "last_print"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:clock-check-outline"

    def __init__(self, entry) -> None:
        super().__init__(entry, "last_print")

    @property
    def native_value(self):
        return self._manager.last_print


class FicheroStatusSensor(SensorEntity):
    """Expose live state and card data."""

    _attr_icon = "mdi:printer-pos"
    _attr_has_entity_name = True
    _attr_translation_key = "status"

    def __init__(self, entry) -> None:
        self._entry = entry
        self._manager = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_status"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.data[CONF_NAME],
            manufacturer="Fichero / AiYin",
            model=MODEL_LABELS[printer_model(entry_settings(entry))],
        )

    @property
    def native_value(self):
        return self._manager.status

    @property
    def available(self) -> bool:
        return True

    @property
    def extra_state_attributes(self):
        settings = entry_settings(self._entry)
        model = printer_model(settings)
        if model == MODEL_A4:
            media = {"font_size": settings[CONF_FONT_SIZE], "margin_mm": settings[CONF_MARGIN]}
        else:
            media = {"label_length_mm": settings[CONF_LABEL_LENGTH], "offset_mm": settings[CONF_OFFSET]}
        return {
            "connected": self._manager.connected,
            "favorites": self._manager.favorites,
            "config_entry_id": self._entry.entry_id,
            "model": model,
            **media,
            "switchbot": switchbot_entity(settings),
            "battery": self._manager.battery,
            "charging": self._manager.charging,
            "paper_out": self._manager.paper_out,
            "cover_open": self._manager.cover_open,
            "last_error": self._manager.last_error,
        }

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._manager.add_listener(self.async_write_ha_state))
