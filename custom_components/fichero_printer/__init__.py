"""Home Assistant integration for the Fichero/D11s label printer."""

from __future__ import annotations

import base64
from pathlib import Path

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import (
    CARD_URL,
    CONF_LABEL_LENGTH,
    DOMAIN,
    PLATFORMS,
    SERVICE_CALIBRATE_GAP,
    SERVICE_CONNECT,
    SERVICE_DELETE_FAVORITE,
    SERVICE_DISCONNECT,
    SERVICE_PRINT,
    SERVICE_SAVE_FAVORITE,
    VERSION,
    WS_ICONS,
    WS_PREVIEW,
)
from .images import async_load_image
from .manager import FicheroManager
from .render import (
    ALIGNMENTS,
    DOTS_PER_MM,
    MAX_TEXT_LENGTH,
    WIFI_SECURITY,
    VERTICAL_ALIGNMENTS,
    render_icon_png,
    render_preview_png,
    search_icons,
    wifi_token,
)
from .settings import entry_settings

SERVICE_ENTRY_SCHEMA = vol.Schema({vol.Required("config_entry_id"): cv.string})
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
# Card uploads are scaled down in the browser; this only guards the socket.
MAX_IMAGE_DATA = 4 * 1024 * 1024
# Text may be empty when an image is given; the manager rejects a label
# with neither.
SERVICE_PRINT_SCHEMA = SERVICE_ENTRY_SCHEMA.extend(
    {
        vol.Optional("text", default=""): cv.string,
        vol.Optional("copies", default=1): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional("multiline", default=False): cv.boolean,
        vol.Exclusive("image", "image"): cv.string,
        vol.Exclusive("image_entity", "image"): cv.entity_domain(["camera", "image"]),
        vol.Exclusive("image_data", "image"): vol.All(cv.string, vol.Length(max=MAX_IMAGE_DATA)),
        vol.Optional("dither", default=True): cv.boolean,
        vol.Optional("align", default="center"): vol.In(ALIGNMENTS),
        vol.Optional("valign", default="middle"): vol.In(VERTICAL_ALIGNMENTS),
        vol.Optional("wifi_ssid"): cv.string,
        vol.Optional("wifi_password", default=""): cv.string,
        vol.Optional("wifi_security", default="WPA"): vol.In(WIFI_SECURITY),
        vol.Optional("wifi_hidden", default=False): cv.boolean,
    }
)
SERVICE_SAVE_FAVORITE_SCHEMA = SERVICE_ENTRY_SCHEMA.extend({vol.Required("text"): cv.string})
SERVICE_DELETE_FAVORITE_SCHEMA = SERVICE_ENTRY_SCHEMA.extend(
    {
        vol.Exclusive("text", "favorite"): cv.string,
        vol.Exclusive("index", "favorite"): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)


async def async_setup(hass: HomeAssistant, _config: dict) -> bool:
    """Register services and the bundled dashboard card once."""
    frontend_file = Path(__file__).parent / "frontend" / "fichero-printer-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(frontend_file), cache_headers=False)]
    )
    # The query string changes with releases so dashboards cannot keep serving
    # an older card script from the browser cache after a HACS update.
    add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
    websocket_api.async_register_command(hass, ws_preview)
    websocket_api.async_register_command(hass, ws_icons)

    def manager_for(call: ServiceCall) -> FicheroManager:
        entry = hass.config_entries.async_get_entry(call.data["config_entry_id"])
        if entry is None or entry.domain != DOMAIN or entry.runtime_data is None:
            raise HomeAssistantError("Fichero printer configuration is not loaded")
        return entry.runtime_data

    async def handle_connect(call: ServiceCall) -> None:
        await manager_for(call).async_connect()

    async def handle_disconnect(call: ServiceCall) -> None:
        await manager_for(call).async_disconnect()

    async def handle_print(call: ServiceCall) -> None:
        manager = manager_for(call)
        picture = await async_load_image(
            hass,
            data=call.data.get("image_data"),
            source=call.data.get("image"),
            entity_id=call.data.get("image_entity"),
        )
        text = call.data["text"]
        if ssid := call.data.get("wifi_ssid"):
            # The Wi-Fi QR code goes left of the text.
            try:
                token = wifi_token(
                    ssid,
                    call.data["wifi_password"],
                    call.data["wifi_security"],
                    call.data["wifi_hidden"],
                )
            except ValueError as err:
                raise HomeAssistantError(str(err)) from err
            text = f"{token} {text}"
        await manager.async_print(
            text,
            call.data["copies"],
            call.data["multiline"],
            picture=picture,
            dither=call.data["dither"],
            align=call.data["align"],
            valign=call.data["valign"],
        )

    async def handle_calibrate(call: ServiceCall) -> None:
        await manager_for(call).async_calibrate_gap()

    async def handle_save(call: ServiceCall) -> None:
        await manager_for(call).async_save_favorite(call.data["text"])

    async def handle_delete(call: ServiceCall) -> None:
        await manager_for(call).async_delete_favorite(
            text=call.data.get("text"), index=call.data.get("index")
        )

    hass.services.async_register(DOMAIN, SERVICE_CONNECT, handle_connect, schema=SERVICE_ENTRY_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_DISCONNECT, handle_disconnect, schema=SERVICE_ENTRY_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_PRINT, handle_print, schema=SERVICE_PRINT_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SAVE_FAVORITE, handle_save, schema=SERVICE_SAVE_FAVORITE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_CALIBRATE_GAP, handle_calibrate, schema=SERVICE_ENTRY_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_DELETE_FAVORITE, handle_delete, schema=SERVICE_DELETE_FAVORITE_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one configured printer."""
    manager = FicheroManager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager
    if not hasattr(config_entries, "OptionsFlowWithReload"):
        # Older cores: apply changed options by reloading the entry.
        entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await manager.async_start()
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_PREVIEW,
        vol.Required("config_entry_id"): str,
        vol.Required("text"): vol.All(str, vol.Length(max=MAX_TEXT_LENGTH)),
        vol.Optional("multiline", default=False): bool,
        vol.Optional("image_data"): vol.All(str, vol.Length(max=MAX_IMAGE_DATA)),
        vol.Optional("dither", default=True): bool,
        vol.Optional("align", default="center"): vol.In(ALIGNMENTS),
        vol.Optional("valign", default="middle"): vol.In(VERTICAL_ALIGNMENTS),
    }
)
@websocket_api.async_response
async def ws_preview(hass: HomeAssistant, connection, msg: dict) -> None:
    """Render a label preview for the dashboard card without printing."""
    entry = hass.config_entries.async_get_entry(msg["config_entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Printer configuration not found")
        return
    label_rows = int(entry_settings(entry)[CONF_LABEL_LENGTH]) * DOTS_PER_MM
    try:
        picture = await async_load_image(hass, data=msg.get("image_data"))
        png = await hass.async_add_executor_job(
            render_preview_png,
            msg["text"],
            label_rows,
            msg["multiline"],
            2,
            picture,
            msg["dither"],
            msg["align"],
            msg["valign"],
        )
    except (ValueError, HomeAssistantError) as err:
        connection.send_error(msg["id"], "invalid_label", str(err))
        return
    connection.send_result(
        msg["id"],
        {
            "image": "data:image/png;base64," + base64.b64encode(png).decode(),
            "label_length_mm": label_rows // DOTS_PER_MM,
        },
    )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Disconnect and unload one printer."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.async_stop()
    await entry.runtime_data.async_disconnect(power_off=False)
    return True


def _icon_results(icon_set: str, query: str, limit: int) -> dict:
    names, total = search_icons(icon_set, query, limit)
    return {
        "icons": [
            {
                "name": name,
                "image": "data:image/png;base64,"
                + base64.b64encode(render_icon_png(icon_set, name)).decode(),
            }
            for name in names
        ],
        "total": total,
    }


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_ICONS,
        vol.Optional("icon_set", default="mdi"): vol.In(["mdi", "m3o"]),
        vol.Optional("query", default=""): vol.All(str, vol.Length(max=60)),
        vol.Optional("limit", default=60): vol.All(int, vol.Range(min=1, max=120)),
    }
)
@websocket_api.async_response
async def ws_icons(hass: HomeAssistant, connection, msg: dict) -> None:
    """Search the bundled icon fonts and return previews as they print."""
    result = await hass.async_add_executor_job(
        _icon_results, msg["icon_set"], msg["query"], msg["limit"]
    )
    connection.send_result(msg["id"], result)
