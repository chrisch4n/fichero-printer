"""Persistent BLE session and printing for Fichero printers (D11s labels, A4 pages)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from functools import partial
import logging

from bleak import BleakClient
from bleak.exc import BleakCharacteristicNotFoundError, BleakDBusError, BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    BleakNotFoundError,
    establish_connection,
)

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from .bluez import prefer_le
from .const import (
    CONF_ADDRESS,
    CONF_A4_BANDS,
    CONF_A4_FEED,
    CONF_A4_PROTOCOL,
    CONF_A4_WIDTH,
    CONF_CHANNEL,
    CONF_CHUNK_DELAY,
    CONF_WRITE_MODE,
    CONF_DENSITY,
    CONF_FEED,
    CONF_FONT_SIZE,
    CONF_IDLE_OFF,
    CONF_LABEL_LENGTH,
    CONF_MARGIN,
    CONF_OFFSET,
    CONF_POWER_OFF_ON_DISCONNECT,
    CONF_STARTUP_DELAY,
    DEFAULT_FEED,
    DOMAIN,
    MODEL_A4,
    MODEL_D11S,
)
from .page import frame_to_raster, render_document
from .render import DOTS_PER_MM, render_text_raster
from .settings import entry_settings, model_from_name, printer_model, switchbot_entity

_LOGGER = logging.getLogger(__name__)
WRITE_UUID = "00002af1-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID = "00002af0-0000-1000-8000-00805f9b34fb"
PRINTHEAD_PX = 96
BYTES_PER_ROW = 12
# Without a SwitchBot the printer is switched on by hand: give it a moment.
MANUAL_POWER_TIMEOUT = 15
# Age a link needs before a label goes out (seconds). Labels sent 0.2 to 0.4 s
# after connecting lost the first rows or came out blank. Packets are not
# confirmed, and a new link still negotiates its timing for some seconds.
LABEL_LINK_AGE = 6
# Switching off: the printer has no such command, only an idle time in minutes.
# It counts as off after a minute without advertisements, and as still on (it
# may not switch off while charging) when it advertises after four minutes.
SHORTEST_AUTO_OFF = b"\x00\x01"
# Written back when the printer does not say what it was set to (20 minutes).
DEFAULT_AUTO_OFF = b"\x00\x14"
OFF_SILENCE = 60
OFF_TIMEOUT = 240
# How often battery and paper are read while connected and idle (seconds).
STATE_POLL_INTERVAL = 60
NAME_PREFIXES = ("FICHERO", "D11s_")
UART_SERVICE_UUIDS = {
    "000018f0-0000-1000-8000-00805f9b34fb",
    "0000ff00-0000-1000-8000-00805f9b34fb",
    "e7810a71-73ae-499d-8c15-faa9aef0c3f2",
    "49535343-fe7d-4ae5-8fa9-9fafd205e455",
}
# Write/notify pairs in order of preference. The D11s loses rows and the stop
# acknowledgement on FF02, so 2AF1/2AF0 comes first.
UART_PAIRS = (
    (WRITE_UUID, NOTIFY_UUID),
    ("0000ff02-0000-1000-8000-00805f9b34fb", "0000ff01-0000-1000-8000-00805f9b34fb"),
    ("49535343-8841-43f4-a8d4-ecbe34729bb3", "49535343-1e4d-4bd9-ba61-23c647249616"),
)
_STANDARD_SERVICES = {
    f"0000{short}-0000-1000-8000-00805f9b34fb" for short in ("1800", "1801", "180a", "180f")
}
A4_CHUNK = 200
# Band height (30 mm) for the settings that send a page in bands.
A4_BAND_ROWS = 240
# The printer never answers enable or paper type; the vendor app waits 1 s
# for each, which cost about 5 s per band with the raster wait.
A4_SETUP_PAUSE = 0.3
_CHANNEL_PAIRS = {"2af1": UART_PAIRS[0], "ff02": UART_PAIRS[1], "issc": UART_PAIRS[2]}


class PrinterNoReply(HomeAssistantError):
    """The printer did not answer a command in time."""


def _service_list(services) -> list:
    try:
        return list(services)
    except TypeError:  # not iterable (no services resolved)
        return []


def pick_uart(services, preferred: str | None = None):
    """Return the (write, notify) characteristics to talk to the printer, or None."""
    pairs = list(UART_PAIRS)
    if preferred in _CHANNEL_PAIRS:
        pairs.insert(0, _CHANNEL_PAIRS[preferred])
    for write_uuid, notify_uuid in pairs:
        write = services.get_characteristic(write_uuid)
        notify = services.get_characteristic(notify_uuid)
        if write is not None and notify is not None:
            return write, notify
    # Unknown layout: the first non-standard service that can write and notify.
    for service in _service_list(services):
        if service.uuid.lower() in _STANDARD_SERVICES:
            continue
        chars = list(service.characteristics)
        write = next((c for c in chars if "write-without-response" in c.properties), None) or next(
            (c for c in chars if "write" in c.properties), None
        )
        notify = next((c for c in chars if {"notify", "indicate"} & set(c.properties)), None)
        if write is not None and notify is not None:
            return write, notify
    return None


def describe_gatt(services) -> str:
    """Compact list of services and characteristics, for errors and debug logs."""
    def short(uuid: str) -> str:
        uuid = uuid.lower()
        return uuid[4:8] if uuid.endswith("-0000-1000-8000-00805f9b34fb") else uuid

    parts = []
    for service in _service_list(services):
        chars = ",".join(
            f"{short(c.uuid)}({'/'.join(sorted(c.properties))})" for c in service.characteristics
        )
        parts.append(f"{short(service.uuid)}[{chars}]")
    return " ".join(parts) or "no services"


def a4_band_ranges(raster: bytes, rows: int, bytes_per_row: int, band: int = A4_BAND_ROWS) -> list[tuple[int, int]]:
    """(first row, row count) of bands of at most `band` rows.

    A band ends on a blank row where the second half of the band has one, so
    the seam between two print jobs falls between lines of text.
    """
    blank = bytes(bytes_per_row)
    ranges = []
    start = 0
    while start < rows:
        end = min(start + band, rows)
        if end < rows:
            for last in range(end - 1, start + band // 2 - 1, -1):
                if raster[last * bytes_per_row : (last + 1) * bytes_per_row] == blank:
                    end = last + 1
                    break
        ranges.append((start, end - start))
        start = end
    return ranges


def a4_jobs(raster: bytes, rows: int, bytes_per_row: int, mode: str) -> list[tuple[int, int, bytes]]:
    """(rows, raster frames, data) of the printer jobs that make up a page.

    "single": the whole page as one raster. "stream": bands back to back in
    one job. "jobs": each band as a job of its own.
    """
    if mode == "single":
        return [(rows, 1, a4_raster_bands(raster, rows, bytes_per_row, rows))]
    ranges = a4_band_ranges(raster, rows, bytes_per_row)
    if mode == "stream":
        return [(rows, len(ranges), a4_raster_bands(raster, rows, bytes_per_row))]
    jobs = []
    for start, count in ranges:
        part = raster[start * bytes_per_row : (start + count) * bytes_per_row]
        jobs.append((count, 1, a4_raster_bands(part, count, bytes_per_row, count)))
    return jobs


def _without_notices(reply: bytes) -> bytes:
    """A reply without the FB xx notices the A4 printer sends while printing."""
    out = bytearray()
    index = 0
    while index < len(reply):
        if reply[index] == 0xFB:
            index += 2
            continue
        out.append(reply[index])
        index += 1
    return bytes(out)


def parse_auto_off(reply: bytes) -> bytes | None:
    """The idle time in a reply to 10 FF 13 as the two bytes 10 FF 12 takes.

    Documented are two bytes, high byte first; some printers send only the low
    byte or the minutes as text.
    """
    if len(reply) == 2 and not reply.isdigit():
        return reply
    if len(reply) == 1:
        return b"\x00" + reply
    text = reply.strip(b"\x00\r\n ")
    if text.isdigit() and int(text) <= 0xFFFF:
        return int(text).to_bytes(2, "big")
    return None


def a4_raster_bands(raster: bytes, rows: int, bytes_per_row: int, band: int = A4_BAND_ROWS) -> bytes:
    """GS v 0 frames of at most `band` rows, back to back."""
    out = bytearray()
    for start, count in a4_band_ranges(raster, rows, bytes_per_row, band):
        out += bytes([0x1D, 0x76, 0x30, 0, bytes_per_row & 0xFF, bytes_per_row >> 8, count & 0xFF, count >> 8])
        out += raster[start * bytes_per_row : (start + count) * bytes_per_row]
    return bytes(out)


class FicheroManager:
    """Own one printer session and its persisted favorites."""

    def __init__(self, hass: HomeAssistant, entry) -> None:
        self.hass = hass
        self.entry = entry
        self.client: BleakClient | None = None
        self._buffer = bytearray()
        self._response = asyncio.Event()
        self._operation_lock = asyncio.Lock()
        self._wake_lock = asyncio.Lock()
        self._listeners: set[Callable[[], None]] = set()
        self._store = Store(hass, 1, f"fichero_printer.{entry.entry_id}")
        self.favorites: list[str] = []
        self.status = "disconnected"
        self.last_error: str | None = None
        self._monitor_task: asyncio.Task | None = None
        self._monitor_stop = asyncio.Event()
        # Set by a manual disconnect so the monitor stops reconnecting until
        # the next connect or print request.
        self._hold = False
        # Last values read from the printer; None until the first reading.
        self.battery: int | None = None
        self.charging: bool | None = None
        self.paper_out: bool | None = None
        self.cover_open: bool | None = None
        # When the last print finished; kept across restarts.
        self.last_print: datetime | None = None
        self._last_state_read = 0.0
        self._write_char = WRITE_UUID
        self._notify_char = NOTIFY_UUID
        self._log_notifications = False
        self._overrun = False
        self._mtu: int | None = None
        self._paused_for: set[str] = set()
        self._connected_at: float | None = None
        # The printer's own idle time while a shorter one switches it off;
        # kept across restarts and written back on the next connection.
        self._auto_off: bytes | None = None
        self._off_since: float | None = None
        # Advertisements up to this moment are from before switching off.
        self._stale_before: float | None = None
        # Last job or connection, for switching off after a while.
        self._last_used: float | None = None
        self._was_paused = False

    @property
    def settings(self) -> dict:
        return entry_settings(self.entry)

    @property
    def model(self) -> str:
        return printer_model(self.settings)

    @property
    def _job_lock(self) -> asyncio.Lock:
        """Shared by all Fichero printers: one job at a time on the adapter."""
        return self.hass.data.setdefault(f"{DOMAIN}_job_lock", asyncio.Lock())

    @asynccontextmanager
    async def _job(self) -> AsyncIterator[None]:
        """Hold the job lock for one job of this printer."""
        async with self._job_lock:
            self.mark_used()
            try:
                yield
            finally:
                self.mark_used()

    def mark_used(self) -> None:
        """Start the time until the printer is switched off again."""
        self._last_used = asyncio.get_running_loop().time()

    def _idle_too_long(self) -> bool:
        minutes = int(self.settings[CONF_IDLE_OFF])
        if self.charging:
            self.mark_used()
        if minutes <= 0 or self._last_used is None:
            return False
        return asyncio.get_running_loop().time() - self._last_used >= minutes * 60

    async def _switch_off_when_idle(self) -> None:
        if self._job_lock.locked() or not self._idle_too_long():
            return
        _LOGGER.debug("Nothing printed for %s min, switching off", self.settings[CONF_IDLE_OFF])
        try:
            await self.async_power_off(only_when_idle=True)
        except Exception as err:  # noqa: BLE001 - tried again after the same time
            self.mark_used()
            _LOGGER.warning("Could not switch the idle printer off: %s", err)

    @property
    def connected(self) -> bool:
        return self.client is not None and self.client.is_connected

    async def async_start(self) -> None:
        """Start permanently monitoring the printer connection."""
        if self._monitor_task is None or self._monitor_task.done():
            self._monitor_stop.clear()
            self._monitor_task = self.entry.async_create_background_task(
                self.hass,
                self._connection_monitor(),
                "Fichero printer connection monitor",
            )

    async def async_stop(self) -> None:
        """Stop the background connection monitor."""
        self._monitor_stop.set()
        if self._monitor_task is not None:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            self._monitor_task = None

    async def _connection_monitor(self) -> None:
        """Keep the HA connection status synchronized with the printer."""
        while not self._monitor_stop.is_set():
            try:
                if self.connected:
                    if self.status not in ("connected", "printing", "calibrating"):
                        self._set_status("connected")
                    loop_time = asyncio.get_running_loop().time()
                    if (
                        loop_time - self._last_state_read >= STATE_POLL_INTERVAL
                        and not self._operation_lock.locked()
                    ):
                        async with self._operation_lock:
                            if self.connected:
                                await self._read_printer_state()
                    await self._switch_off_when_idle()
                elif not self._operation_lock.locked():
                    if self.status != "disconnected":
                        self._set_status("disconnected")

                    # Only try to connect when the printer is already
                    # advertising. Never press the SwitchBot from the monitor.
                    if self._off_since is not None:
                        self._check_switched_off()
                    target = None
                    if not self._hold and not self._paused_for:
                        target = self._reachable_printer()

                    if target is not None:
                        async with self._operation_lock:
                            if not self.connected:
                                try:
                                    await self._connect_to_printer(target)
                                except Exception as err:
                                    self.client = None
                                    # A printer switched off meanwhile is no error.
                                    self._set_status(
                                        "disconnected",
                                        None if self._is_unreachable(err) else str(err),
                                    )
                                    _LOGGER.debug(
                                        "Background printer connection failed: %s",
                                        err,
                                    )

            except asyncio.CancelledError:
                raise
            except Exception as err:
                self.client = None
                self._set_status("disconnected", str(err))
                _LOGGER.debug(
                    "Printer connection monitor error: %s",
                    err,
                )

            try:
                await asyncio.wait_for(
                    self._monitor_stop.wait(),
                    timeout=2,
                )
            except asyncio.TimeoutError:
                pass

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.favorites = list(data.get("favorites", []))
        try:
            self.last_print = datetime.fromisoformat(data["last_print"])
        except (KeyError, TypeError, ValueError):
            self.last_print = None
        try:
            self._auto_off = bytes.fromhex(data["auto_off"])
        except (KeyError, TypeError, ValueError):
            self._auto_off = None

    def _stored_data(self) -> dict:
        data: dict = {"favorites": self.favorites}
        if self._auto_off is not None:
            data["auto_off"] = self._auto_off.hex()
        if self.last_print is not None:
            data["last_print"] = self.last_print.isoformat()
        return data

    def _mark_printed(self) -> None:
        """Remember the time of a finished print."""
        self.last_print = datetime.now(timezone.utc)
        self._store.async_delay_save(self._stored_data, 1)

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    def _notify(self) -> None:
        for listener in self._listeners:
            listener()

    def notify_settings_changed(self) -> None:
        """Refresh entities after a setting changed without a reload."""
        self._notify()

    def _set_status(self, status: str, error: str | None = None) -> None:
        self.status = status
        self.last_error = error
        self._notify()

    async def _press_switchbot(self) -> bool:
        """Press the power button; False when none is configured."""
        entity_id = switchbot_entity(self.settings)
        if entity_id is None:
            return False
        domain = entity_id.split(".", 1)[0]
        if self.hass.states.get(entity_id) is None:
            raise HomeAssistantError(
                f"Configured SwitchBot entity {entity_id} does not exist"
            )
        # A SwitchBot Bot exposed as a switch is momentary: its on/off state is
        # not the printer state. Toggling guarantees one physical press even
        # when Home Assistant currently reports the switch as on.
        service = "press" if domain in ("button", "input_button") else "toggle"
        await self.hass.services.async_call(
            domain,
            service,
            {"entity_id": entity_id},
            blocking=True,
        )
        return True

    async def async_connect(self) -> None:
        """Wake the printer once and establish a usable BLE session."""
        self._hold = False
        await self._wake_and_wait_for_connection()

    async def _wake_and_wait_for_connection(self) -> None:
        """Wake immediately, then serialize the Bluetooth connection work."""
        async with self._wake_lock:
            if self.connected:
                return
            try:
                # Do this before waiting for the Bluetooth operation lock. The
                # background monitor can hold that lock for several seconds.
                settings = self.settings
                manual = switchbot_entity(settings) is None
                self._set_status("connecting" if manual else "powering_on")
                if await self._press_switchbot():
                    await asyncio.sleep(settings[CONF_STARTUP_DELAY])
                async with self._operation_lock:
                    if self.connected:
                        return
                    self._set_status("connecting")
                    try:
                        target = await self._resolve_printer(
                            timeout=MANUAL_POWER_TIMEOUT if manual else 30
                        )
                    except HomeAssistantError as err:
                        if manual:
                            # The scanner details are for debugging, not for the card.
                            _LOGGER.debug("Printer not found: %s", err)
                            raise HomeAssistantError(
                                "Printer not found - is it switched on?"
                            ) from err
                        raise
                    try:
                        await self._connect_to_printer(target)
                    except Exception as err:
                        if not self._is_unreachable(err):
                            raise
                        _LOGGER.debug("Printer not reachable: %s", err)
                        raise HomeAssistantError(
                            "Printer not found - is it switched on?"
                        ) from err
            except Exception as err:
                self._set_status("disconnected", str(err))
                raise HomeAssistantError(f"Could not connect to the printer: {err}") from err

    async def _connect_to_printer(self, target) -> None:
        """Connect to the printer and establish notifications."""
        for attempt in range(2):
            client = None
            ready = False
            try:
                # Resolve the same address again after cache recovery: HA may
                # now route it through another adapter or Bluetooth proxy.
                device = bluetooth.async_ble_device_from_address(
                    self.hass, target.address, connectable=True
                ) or target
                client = await establish_connection(
                    BleakClientWithServiceCache,
                    device,
                    device.name or device.address,
                    disconnected_callback=self._on_disconnect,
                    max_attempts=3,
                    use_services_cache=attempt == 0,
                )
                _LOGGER.debug("GATT of %s: %s", device.address, describe_gatt(client.services))
                pair = pick_uart(client.services, self.settings.get(CONF_CHANNEL))
                if pair is None:
                    raise BleakCharacteristicNotFoundError(WRITE_UUID)
                self._write_char, self._notify_char = pair
                _LOGGER.debug(
                    "Printer channel: write %s, notify %s, MTU %s",
                    getattr(pair[0], "uuid", pair[0]), getattr(pair[1], "uuid", pair[1]),
                    getattr(client, "mtu_size", "?"),
                )
                await client.start_notify(self._notify_char, self._on_notify)
                if not client.is_connected:
                    raise HomeAssistantError("Printer disconnected during notification setup")
                await self._learn_mtu(client)
                self.client = client
                self._connected_at = asyncio.get_running_loop().time()
                ready = True
                self._set_status("connected")
                _LOGGER.debug("Fichero printer connected: %s", device)
                self._remember_address(device.address)
                self._off_since = self._stale_before = None
                # Making way for another printer's page is not a use of this one.
                if not self._was_paused or self._last_used is None:
                    self.mark_used()
                self._was_paused = False
                await self._read_printer_state()
                await self._restore_auto_off()
                return
            except (BleakError, KeyError) as err:
                if any(reason in str(err) for reason in (
                    "org.bluez.Error.BREDR.ProfileUnavailable",
                    "br-connection-profile-unavailable",
                    "br-connection-not-supported",
                )):
                    if attempt or not await prefer_le(device):
                        raise HomeAssistantError(
                            f"BlueZ selected Bluetooth Classic for {target.address}, but this "
                            "integration requires BLE. Set the printer's PreferredBearer to le "
                            "on the Bluetooth host, or use a connectable ESPHome BLE proxy. "
                            f"Original error: {err}"
                        ) from err
                    continue
                if not isinstance(err, (BleakCharacteristicNotFoundError, BleakDBusError, KeyError)):
                    raise
                if isinstance(err, BleakDBusError) and err.dbus_error not in {
                    "org.freedesktop.DBus.Error.UnknownObject",
                    "org.freedesktop.DBus.Error.UnknownMethod",
                }:
                    raise
                if attempt or client is None:
                    services = describe_gatt(client.services) if client is not None else "unknown"
                    raise HomeAssistantError(
                        f"Printer GATT services unavailable for {target.address}: {err} "
                        f"(services: {services})"
                    ) from err
                _LOGGER.debug("Refreshing printer GATT cache for %s: %s", target.address, err)
                await client.clear_cache()
            finally:
                # Also release the connection when HA cancels setup on unload.
                if client is not None and not ready:
                    try:
                        await client.disconnect()
                    except Exception:
                        _LOGGER.debug("Failed to release printer connection", exc_info=True)

    def _remember_address(self, address: str) -> None:
        """Pin an entry set up without an address to the printer it found.

        Otherwise a second Fichero printer nearby could be picked up instead.
        """
        if self.entry.data.get(CONF_ADDRESS):
            return
        self.hass.config_entries.async_update_entry(
            self.entry, data={**self.entry.data, CONF_ADDRESS: address}
        )
        _LOGGER.debug("Remembered printer address %s", address)

    async def _resolve_printer(self, timeout: float = 12):
        """Wait for HA discovery, including advertisements from BLE proxies."""
        address = self.entry.data.get(CONF_ADDRESS)
        if request_scan := getattr(bluetooth, "async_request_active_scan", None):
            await request_scan(self.hass)
        deadline = asyncio.get_running_loop().time() + timeout
        while asyncio.get_running_loop().time() < deadline:
            if device := self._reachable_printer():
                return device
            await asyncio.sleep(0.5)

        target = address or "a device named FICHERO…/D11s_…"
        service_infos = bluetooth.async_discovered_service_info(
            self.hass, connectable=True
        )
        nearby = [
            self._describe_advertisement(info)
            for info in list(service_infos)[:8]
        ]
        scanner_count = bluetooth.async_scanner_count(
            self.hass, connectable=True
        )
        detail = f"{scanner_count} connectable Bluetooth scanner(s)"

        if nearby:
            detail += f"; nearby devices: {', '.join(nearby)}"
        else:
            detail += "; no connectable Bluetooth advertisements visible"

        raise HomeAssistantError(
            f"No connectable Fichero printer advertisement found for {target} "
            f"({detail})"
        )

    def _reachable_printer(self):
        """Return the printer if it advertises now.

        Home Assistant lists a device for minutes after its last advertisement.
        Connecting to one that was switched off takes a minute to fail.
        """
        if not self._seen_again():
            return None
        seen = self._last_seen()
        if seen is not None and asyncio.get_running_loop().time() - seen >= OFF_SILENCE:
            return None
        return self._visible_printer()

    @staticmethod
    def _is_unreachable(err: BaseException) -> bool:
        """True when no adapter or proxy can reach the printer."""
        return isinstance(err, BleakNotFoundError) or any(
            reason in str(err)
            for reason in ("No backend with an available connection slot", "no longer reachable")
        )

    def _visible_printer(self):
        """Return a currently visible configured or name-matched printer."""
        address = self.entry.data.get(CONF_ADDRESS)

        if address and (
            device := bluetooth.async_ble_device_from_address(
                self.hass, address, connectable=True
            )
        ):
            return device

        for service_info in bluetooth.async_discovered_service_info(
            self.hass, connectable=True
        ):
            device = service_info.device

            if address and device.address.lower() == address.lower():
                return device

            if address:
                continue

            name = service_info.name or device.name or ""
            named = model_from_name(name)
            if named is not None:
                # Another Fichero model must never be taken for this one.
                if named == self.model:
                    return device
                continue
            if self.model != MODEL_D11S:
                continue

            if name.lower().startswith(tuple(prefix.lower() for prefix in NAME_PREFIXES)):
                return device

            advertised_services = {
                uuid.lower()
                for uuid in (service_info.service_uuids or [])
            }

            if advertised_services & UART_SERVICE_UUIDS:
                return device

        return None

    @staticmethod
    def _describe_advertisement(service_info) -> str:
        """Build a compact diagnostic description for the dashboard card."""
        name = service_info.name or service_info.device.name or "unnamed"
        address = service_info.device.address
        services = [
            uuid.split("-", 1)[0]
            for uuid in (service_info.service_uuids or [])
        ]
        suffix = f"; services {','.join(services)}" if services else "; no services"
        return f"{name} [{address}{suffix}]"

    def _on_disconnect(self, _client) -> None:
        if _client is not self.client:
            return
        self.client = None
        self._set_status("disconnected")

    def _on_notify(self, _char, data: bytearray) -> None:
        if self._log_notifications:
            _LOGGER.debug("Printer says: %s", bytes(data[:24]).hex(" "))
        # AiYin printers report a raster they had to discard as FF 10 xx xx xx xx.
        if len(data) == 6 and data[:2] == b"\xff\x10":
            self._overrun = True
        self._buffer.extend(data)
        self._response.set()

    async def async_disconnect(self, power_off: bool = True) -> None:
        """Close the session; optionally press the SwitchBot to power off.

        ``power_off=False`` is used on unload: it releases BlueZ/proxy
        resources without pressing the physical power button (which could
        turn the printer on). A user disconnect also stops the monitor from
        reconnecting until the next connect or print request.
        """
        if power_off:
            self._hold = True
        async with self._operation_lock:
            client, self.client = self.client, None
            try:
                if client is not None:
                    await client.disconnect()
            finally:
                self._set_status("disconnected")
        if power_off and self.settings[CONF_POWER_OFF_ON_DISCONNECT]:
            await self._press_switchbot()

    async def _send(
        self, data: bytes, wait: bool = False, timeout: float = 3, response: bool = False
    ) -> bytes:
        if not self.connected:
            raise HomeAssistantError("Printer disconnected during operation")
        if wait:
            self._buffer.clear()
            self._response.clear()
        await self.client.write_gatt_char(self._write_char, data, response=response)
        if wait:
            try:
                await asyncio.wait_for(self._response.wait(), timeout)
                await asyncio.sleep(0.05)
            except TimeoutError as err:
                raise PrinterNoReply("Printer did not respond") from err
        return bytes(self._buffer)

    async def _request(self, data: bytes, timeout: float = 1.5) -> bytes:
        """Send a command whose answer is welcome but not required."""
        try:
            return await self._send(data, True, timeout)
        except PrinterNoReply:
            _LOGGER.debug("No reply to %s", data.hex(" "))
            return b""

    async def _send_chunked(
        self, data: bytes, chunk: int = 200, delay: float = 0.02, response: bool = False
    ) -> None:
        """Send data in packets of `chunk` bytes, pausing `delay` per 200 bytes.

        The pause is paced by bytes, not packets, so a link that only takes
        20-byte packets keeps the printer's data rate instead of slowing to a
        tenth of it.
        """
        since_pause = 0
        for offset in range(0, len(data), chunk):
            part = data[offset : offset + chunk]
            await self._send(part, response=response)
            since_pause += len(part)
            if delay and since_pause >= A4_CHUNK:
                await asyncio.sleep(delay)
                since_pause = 0
            elif not response:
                await asyncio.sleep(0)

    async def async_print(
        self,
        text: str,
        copies: int,
        multiline: bool = False,
        picture=None,
        dither: bool | None = None,
        align: str | None = None,
        valign: str | None = None,
        font_size: float | None = None,
        pages=None,
    ) -> None:
        if self.model == MODEL_A4:
            await self._async_print_a4(text, copies, picture, dither, align, font_size, pages)
            return
        if pages:
            raise HomeAssistantError("PDF documents can only be printed on the A4 printer")
        dither = True if dither is None else dither
        align = align or "center"
        valign = valign or "middle"
        text = text.strip()
        if not text and picture is None:
            raise HomeAssistantError("Label text cannot be empty")
        if not 1 <= copies <= 100:
            raise HomeAssistantError("Copies must be between 1 and 100")
        settings = self.settings
        label_rows = int(settings[CONF_LABEL_LENGTH]) * DOTS_PER_MM
        offset_px = round(float(settings[CONF_OFFSET]) * DOTS_PER_MM)
        # Render before waking the printer so invalid text fails fast.
        try:
            raster = await self.hass.async_add_executor_job(
                render_text_raster, text, label_rows, multiline, offset_px, picture, dither, align, valign
            )
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        async with self._job():
            await self._print_labels(settings, raster, label_rows, copies)

    async def _settle_link(self) -> None:
        """Let a new link settle; one that is old enough prints at once."""
        if self._connected_at is None:
            return
        age = asyncio.get_running_loop().time() - self._connected_at
        if age < LABEL_LINK_AGE:
            _LOGGER.debug("Link is %.1f s old, waiting before the label", age)
            await asyncio.sleep(LABEL_LINK_AGE - age)

    async def _print_labels(self, settings, raster: bytes, label_rows: int, copies: int) -> None:
        self._hold = False
        if not self.connected:
            await self._wake_and_wait_for_connection()
        await self._settle_link()

        async with self._operation_lock:
            if not self.connected:
                raise HomeAssistantError("Printer disconnected before printing")
            try:
                self._set_status("printing")
                await self._send(bytes([0x10, 0xFF, 0x10, 0, int(settings[CONF_DENSITY])]), True)
                await asyncio.sleep(0.1)
                for _ in range(copies):
                    status = await self._send(bytes([0x10, 0xFF, 0x40]), True)
                    if not status or status[-1] & 0x56:
                        raise HomeAssistantError("Printer is not ready (paper, cover, heat, or status error)")
                    await self._send(bytes([0x10, 0xFF, 0x84, 0]), True)
                    await self._send(b"\x00" * 12)
                    await self._send(bytes([0x10, 0xFF, 0xFE, 0x01]))
                    header = bytes([0x1D, 0x76, 0x30, 0, BYTES_PER_ROW, 0, label_rows & 0xFF, label_rows >> 8])
                    self._overrun = False
                    await self._send_chunked(header + raster)
                    await asyncio.sleep(0.5)
                    await self._send(bytes([0x1D, 0x0C]))
                    await asyncio.sleep(0.3)
                    reply = await self._send(bytes([0x10, 0xFF, 0xFE, 0x45]), True, 60)
                    if self._overrun:
                        raise HomeAssistantError("The printer discarded the label data, please print again")
                    _LOGGER.debug("Label stop reply: %s, packet size %s", reply.hex(" "), self._write_size())
                    self._check_stop_reply(_without_notices(reply))
                self._mark_printed()
                self._set_status("connected")
                await self._read_printer_state()
            except Exception:
                self._set_status("disconnected")
                raise

    def _peers(self) -> list[FicheroManager]:
        """Managers of the other Fichero printers set up in Home Assistant."""
        try:
            entries = list(self.hass.config_entries.async_entries(DOMAIN))
        except TypeError:
            return []
        return [
            entry.runtime_data
            for entry in entries
            if entry.entry_id != self.entry.entry_id
            and isinstance(getattr(entry, "runtime_data", None), FicheroManager)
        ]

    async def async_pause_for(self, owner: str) -> None:
        """Leave the Bluetooth adapter to another printer's A4 job.

        The monitor does not reconnect until resume_after, and a job for this
        printer waits for the page (_job_lock).
        """
        self._paused_for.add(owner)
        if not self.connected:
            return
        _LOGGER.debug("Disconnecting %s while %s prints a page", self.entry.entry_id, owner)
        self._was_paused = True
        try:
            async with asyncio.timeout(30):
                await self.async_disconnect(power_off=False)
        except Exception as err:  # noqa: BLE001 - the page prints anyway, only slower
            _LOGGER.debug("Could not disconnect %s: %s", self.entry.entry_id, err)

    def resume_after(self, owner: str) -> None:
        """Let the monitor reconnect once no A4 job needs the adapter."""
        self._paused_for.discard(owner)

    async def _learn_mtu(self, client) -> None:
        """Ask BlueZ for the link's MTU.

        BlueZ can report the default 23 bytes on the characteristic although
        the link negotiated more, which cut A4 pages into 20-byte packets.
        Acquiring the write channel returns the real value. Proxies and
        other backends report their MTU themselves and are left alone.
        """
        self._mtu = None
        backend = getattr(client, "_backend", None)
        acquire = getattr(backend, "_acquire_mtu", None)
        if acquire is None:
            return
        try:
            async with asyncio.timeout(5):
                await acquire()
        except Exception as err:  # noqa: BLE001 - only an optimisation
            _LOGGER.debug("Could not read the link MTU: %s", err)
            return
        mtu = getattr(backend, "_mtu_size", None)
        if isinstance(mtu, int):
            self._mtu = mtu
            _LOGGER.debug("Link MTU: %d", mtu)

    def _write_size(self) -> int:
        """Largest write without response the link takes (MTU - 3), at most A4_CHUNK."""
        size = getattr(self._write_char, "max_write_without_response_size", None)
        if isinstance(self._mtu, int) and self._mtu > 23:
            size = max(size if isinstance(size, int) else 0, self._mtu - 3)
        if not isinstance(size, int):
            return A4_CHUNK
        return max(20, min(A4_CHUNK, size))

    async def _async_print_a4(self, text, copies, picture, dither, align, font_size, pages) -> None:
        """Print a document on the A4 printer (roll paper), one frame at a time.

        Sequence of the web tool for this printer: density, continuous paper,
        wake-up bytes, enable, GS v 0 raster in paced chunks (ending in blank
        rows that feed the print past the tear bar), then stop, which the
        printer acknowledges with AA once printed. Other Fichero printers step
        off the Bluetooth adapter meanwhile: an idle second link slowed pages
        down more than tenfold.
        """
        text = text.strip()
        if not text and picture is None and not pages:
            raise HomeAssistantError("Nothing to print: give text, an image or a PDF")
        if not 1 <= copies <= 100:
            raise HomeAssistantError("Copies must be between 1 and 100")
        settings = self.settings
        try:
            frames = await self.hass.async_add_executor_job(
                partial(
                    render_document,
                    text,
                    font_pt=float(font_size or settings[CONF_FONT_SIZE]),
                    margin_mm=float(settings[CONF_MARGIN]),
                    align=align or "left",
                    picture=picture,
                    dither=dither,
                    pages=pages,
                    width_px=int(settings[CONF_A4_WIDTH]),
                )
            )
            # Blank rows are part of the page; the feed command is sent after
            # it, in _run_a4_job.
            feed_rows = self._a4_feed_rows if settings[CONF_A4_FEED] == "rows" else 0
            rasters = []
            for frame in frames:
                raster = await self.hass.async_add_executor_job(frame_to_raster, frame)
                rasters.append((frame.height + feed_rows, raster + bytes(feed_rows * (frame.width // 8))))
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        async with self._job():
            peers = self._peers()
            try:
                for peer in peers:
                    await peer.async_pause_for(self.entry.entry_id)
                await self._run_a4_job(rasters, copies)
            finally:
                for peer in peers:
                    peer.resume_after(self.entry.entry_id)

    @property
    def _a4_feed_rows(self) -> int:
        """Rows fed after an A4 page so its end can be torn off."""
        return max(0, int(self.settings[CONF_FEED])) * DOTS_PER_MM

    async def _run_a4_job(self, rasters, copies) -> None:
        settings = self.settings
        self._hold = False
        if not self.connected:
            await self._wake_and_wait_for_connection()

        async with self._operation_lock:
            if not self.connected:
                raise HomeAssistantError("Printer disconnected before printing")
            self._log_notifications = True
            try:
                self._set_status("printing")
                status = await self._send(bytes([0x10, 0xFF, 0x40]), True)
                if not status or status[-1] & 0x56:
                    raise HomeAssistantError("Printer is not ready (paper, cover, heat, or status error)")
                # The MTU may be learnt a moment after connecting.
                for _ in range(10):
                    if self._write_size() > 20:
                        break
                    await asyncio.sleep(0.3)
                chunk = self._write_size()
                delay = max(0, int(settings[CONF_CHUNK_DELAY])) / 1000
                safe = settings[CONF_WRITE_MODE] == "safe"
                protocol = settings[CONF_A4_PROTOCOL]
                bytes_per_row = int(settings[CONF_A4_WIDTH]) // 8
                feed_command = b""
                if settings[CONF_A4_FEED] == "command" and (feed := min(0xFFFF, self._a4_feed_rows)):
                    feed_command = bytes([0x10, 0xFF, 0xF0, feed & 0xFF, feed >> 8])
                jobs = []
                for rows, raster in rasters:
                    page_jobs = a4_jobs(raster, rows, bytes_per_row, settings[CONF_A4_BANDS])
                    last = len(page_jobs) - 1
                    jobs += [(*job, feed_command if i == last else b"") for i, job in enumerate(page_jobs)]
                _LOGGER.debug(
                    "A4 job (%s, %s): %d page(s) in %d job(s), %d bytes per row, chunks of %d bytes every %.0f ms%s",
                    protocol, settings[CONF_A4_BANDS], len(rasters), len(jobs), bytes_per_row, chunk,
                    delay * 1000, ", with response" if safe else "",
                )
                density = bytes([0x10, 0xFF, 0x10, 0, int(settings[CONF_DENSITY])])
                if protocol == "app":
                    await self._request(density, 1.5)
                    await asyncio.sleep(0.1)
                for _ in range(copies):
                    for rows, frame_count, payload, after in jobs:
                        self._overrun = False
                        if protocol == "app":
                            # Vendor app, roll paper: enable, wake-up, paper type 01.
                            # The printer answers neither; a short pause is enough.
                            await self._request(bytes([0x10, 0xFF, 0xFE, 0x01]), A4_SETUP_PAUSE)
                            await self._send(b"\x00" * 12)
                            await asyncio.sleep(0.05)
                            await self._request(bytes([0x10, 0xFF, 0x10, 0x03, 0x01]), A4_SETUP_PAUSE)
                        else:
                            # Web tool: density, continuous paper, wake-up, enable.
                            await self._request(density, 1.0)
                            await self._request(bytes([0x10, 0xFF, 0x84, 0x02]), 1.0)
                            await self._send(b"\x00" * 12)
                            await asyncio.sleep(0.05)
                            await self._request(bytes([0x10, 0xFF, 0xFE, 0x01]), 1.0)
                        started = asyncio.get_running_loop().time()
                        self._buffer.clear()
                        self._response.clear()
                        await self._send_chunked(payload, chunk, delay, safe)
                        _LOGGER.debug(
                            "Sent %d rows in %d raster(s) (%d bytes) in %.1f s",
                            rows, frame_count, len(payload),
                            asyncio.get_running_loop().time() - started,
                        )
                        if self._overrun:
                            raise HomeAssistantError(
                                "The printer discarded data: Bluetooth was too fast, raise the transfer pause"
                            )
                        # The stop below is answered once the band is printed,
                        # so a short pause is all the raster needs.
                        try:
                            await asyncio.wait_for(self._response.wait(), 0.5)
                        except TimeoutError:
                            pass
                        if after:
                            await self._send(after)
                            await asyncio.sleep(0.3)
                        # The data may still be on its way: allow for a slow link.
                        reply = await self._stop_a4_job(120 + len(payload) / 2000)
                        _LOGGER.debug(
                            "Stop reply: %s after %.1f s",
                            reply.hex(" "), asyncio.get_running_loop().time() - started,
                        )
                        if self._overrun:
                            raise HomeAssistantError(
                                "The printer discarded data: Bluetooth was too fast, raise the transfer pause"
                            )
                        self._check_stop_reply(reply)
                self._mark_printed()
                self._set_status("connected")
                await self._read_printer_state()
            except Exception:
                self._set_status("disconnected")
                raise
            finally:
                self._log_notifications = False

    async def _stop_a4_job(self, timeout: float) -> bytes:
        """End the job and wait until the printer reports it printed.

        While it prints, the printer also sends FB 00 / FB 03 notices. Those
        are not the answer to the stop command.
        """
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        reply = _without_notices(await self._send(bytes([0x10, 0xFF, 0xFE, 0x45]), True, timeout))
        while not reply:
            self._response.clear()
            try:
                await asyncio.wait_for(self._response.wait(), max(0.05, deadline - loop.time()))
            except TimeoutError as err:
                raise PrinterNoReply("Printer did not confirm the end of the page") from err
            reply = _without_notices(bytes(self._buffer))
        return reply

    @staticmethod
    def _check_stop_reply(reply: bytes) -> None:
        """AA (or OK) ends a job; FF xx reports why it failed."""
        if not reply or reply[0] == 0xAA or reply.startswith(b"OK"):
            return
        if len(reply) >= 2 and reply[0] == 0xFF:
            flags = reply[1]
            problems = [
                text for bit, text in (
                    (0x01, "overheated"), (0x02, "cover open"), (0x04, "out of paper"), (0x08, "battery low"),
                ) if flags & bit
            ]
            if problems:
                raise HomeAssistantError("Printer stopped: " + ", ".join(problems))

    async def _read_printer_state(self) -> None:
        """Read battery level and the status flags; the caller holds the lock.

        A failed reading keeps the previous values: it must never break a
        connection or a print.
        """
        try:
            reply = await self._send(bytes([0x10, 0xFF, 0x50, 0xF1]), True)
            # Two bytes: status, percent (00 56 = 86 %).
            if len(reply) >= 2 and 0 <= reply[-1] <= 100:
                self.battery = reply[-1]
            status = await self._send(bytes([0x10, 0xFF, 0x40]), True)
            if status:
                flags = status[-1]
                self.cover_open = bool(flags & 0x02)
                self.paper_out = bool(flags & 0x04)
                self.charging = bool(flags & 0x20)
        except Exception as err:
            _LOGGER.debug("Reading battery and status failed: %s", err)
        self._last_state_read = asyncio.get_running_loop().time()
        self._notify()

    async def async_feed(self) -> None:
        """Advance the paper without printing.

        The D11s moves to the next label, the A4 printer by the feed set for
        the end of a page. The feed goes out as a print job without a raster.
        """
        async with self._job():
            await self._feed()

    async def _feed(self) -> None:
        self._hold = False
        if not self.connected:
            await self._wake_and_wait_for_connection()
        async with self._operation_lock:
            if not self.connected:
                raise HomeAssistantError("Printer disconnected before feeding")
            try:
                status = await self._send(bytes([0x10, 0xFF, 0x40]), True)
                if not status or status[-1] & 0x56:
                    raise HomeAssistantError("Printer is not ready (paper, cover, heat, or status error)")
                if self.model == MODEL_A4:
                    rows = min(0xFFFF, self._a4_feed_rows or DEFAULT_FEED * DOTS_PER_MM)
                    paper = bytes([0x10, 0xFF, 0x10, 0x03, 0x01])
                    feed = bytes([0x10, 0xFF, 0xF0, rows & 0xFF, rows >> 8])
                else:
                    paper = bytes([0x10, 0xFF, 0x84, 0])
                    feed = bytes([0x1D, 0x0C])
                await self._request(paper, A4_SETUP_PAUSE)
                await self._send(b"\x00" * 12)
                await self._request(bytes([0x10, 0xFF, 0xFE, 0x01]), A4_SETUP_PAUSE)
                await self._send(feed)
                await asyncio.sleep(0.3)
                # Without a raster the printer may leave the stop unanswered.
                self._check_stop_reply(
                    _without_notices(await self._request(bytes([0x10, 0xFF, 0xFE, 0x45]), 5))
                )
                await self._read_printer_state()
            except HomeAssistantError as err:
                # Still connected after "no paper" and the like.
                self._set_status("connected" if self.connected else "disconnected", str(err))
                raise
            except Exception:
                self._set_status("disconnected")
                raise

    async def _read_auto_off(self) -> bytes | None:
        """The printer's idle time as the two bytes it takes back, or None."""
        await self._request(bytes([0x10, 0xFF, 0x13]))
        # The two bytes can arrive as separate packets.
        await asyncio.sleep(0.2)
        reply = _without_notices(bytes(self._buffer))
        value = parse_auto_off(reply)
        _LOGGER.debug("Automatic switch-off time: reply %s", reply.hex(" ") or "none")
        return value

    async def _write_auto_off(self, value: bytes) -> bool:
        reply = await self._request(bytes([0x10, 0xFF, 0x12]) + value)
        _LOGGER.debug("Automatic switch-off time set to %s: %s", value.hex(" "), reply.hex(" ") or "no reply")
        stored = await self._read_auto_off()
        return stored == value if stored is not None else b"OK" in reply

    async def _restore_auto_off(self) -> None:
        """Write back the idle time that async_power_off shortened."""
        if self._auto_off is None:
            return
        try:
            if not await self._write_auto_off(self._auto_off):
                _LOGGER.warning("The printer did not take back its automatic switch-off time")
                return
        except Exception as err:  # noqa: BLE001 - tried again on the next connection
            _LOGGER.debug("Restoring the automatic switch-off time failed: %s", err)
            return
        self._auto_off = None
        await self._store.async_save(self._stored_data())

    async def async_power_off(self, only_when_idle: bool = False) -> None:
        """Let the printer switch itself off after a minute.

        There is no command to switch it off at once. Its idle time is set to
        one minute and the link is closed, because reading the state every
        minute keeps it awake. The next connection restores the idle time.
        """
        async with self._job_lock, self._operation_lock:
            if only_when_idle and (not self.connected or not self._idle_too_long()):
                return
            if not self.connected:
                target = self._reachable_printer() if self._off_since is None else None
                if target is None:
                    raise HomeAssistantError("The printer is already off or out of reach")
                await self._connect_to_printer(target)
            current = await self._read_auto_off()
            if current != SHORTEST_AUTO_OFF:
                # An earlier value not yet restored is the printer's real one.
                self._auto_off = self._auto_off or current or DEFAULT_AUTO_OFF
                # Saved first, so a restart in between cannot lose it.
                await self._store.async_save(self._stored_data())
                if not await self._write_auto_off(SHORTEST_AUTO_OFF):
                    await self._restore_auto_off()
                    raise HomeAssistantError("The printer did not accept the shorter switch-off time")
            self._hold = True
            self._off_since = asyncio.get_running_loop().time()
            client, self.client = self.client, None
            try:
                await client.disconnect()
            finally:
                self._set_status("disconnected")

    def _last_seen(self) -> float | None:
        """When the printer last advertised, on the event loop's clock."""
        address = self.entry.data.get(CONF_ADDRESS)
        if not address:
            return None
        info = bluetooth.async_last_service_info(self.hass, address, connectable=True)
        return info.time if info is not None else None

    def _check_switched_off(self) -> None:
        """Resume automatic connections once the printer is off, or stayed on."""
        now = asyncio.get_running_loop().time()
        waited = now - self._off_since
        seen = self._last_seen()
        if waited >= OFF_SILENCE and (seen is None or now - seen >= OFF_SILENCE):
            _LOGGER.debug("Printer is off after %.0f s", waited)
            self._stale_before = now
        elif waited >= OFF_TIMEOUT:
            _LOGGER.warning("The printer did not switch off, connecting again")
        else:
            return
        self._off_since = None
        self._hold = False

    def _seen_again(self) -> bool:
        """False while only advertisements from before switching off are known."""
        if self._stale_before is None:
            return True
        seen = self._last_seen()
        if seen is None or seen <= self._stale_before:
            return False
        self._stale_before = None
        return True

    async def async_test_print(self) -> None:
        """Print a short sample with an icon, umlauts and the time."""
        from homeassistant.util import dt as dt_util

        german = (self.hass.config.language or "").startswith("de")
        title = "Testdruck" if german else "Test print"
        now = dt_util.now()
        stamp = now.strftime("%d.%m.%Y %H:%M" if german else "%Y-%m-%d %H:%M")
        if self.model == MODEL_A4:
            sample = "Umlaute: ä ö ü ß" if german else "Umlauts: ä ö ü ß"
            await self.async_print(f"# {title}\n[mdi:printer] Fichero A4\n{sample}\n{stamp}", 1)
        else:
            await self.async_print(f"[mdi:printer] {title}\n{stamp}", 1, multiline=True)

    async def async_calibrate_gap(self) -> None:
        """Re-learn the gap between labels.

        Recovers a printer that lost gap detection and feeds blank labels:
        switch to gap/label paper (10 FF 84 00), then let the printer measure
        the gap (10 FF 03), which feeds a label or two. The printer should be
        switched off and on again afterwards.
        """
        if self.model == MODEL_A4:
            raise HomeAssistantError("The A4 printer uses continuous paper and has no label gap")
        async with self._job():
            await self._calibrate_gap()
        self._notify_calibrated()

    async def _calibrate_gap(self) -> None:
        self._hold = False
        if not self.connected:
            await self._wake_and_wait_for_connection()
        async with self._operation_lock:
            if not self.connected:
                raise HomeAssistantError("Printer disconnected before calibrating")
            try:
                self._set_status("calibrating")
                await self._send(bytes([0x10, 0xFF, 0x84, 0x00]), True)
                await asyncio.sleep(0.1)
                try:
                    await self._send(bytes([0x10, 0xFF, 0x03]), True, 10)
                except HomeAssistantError:
                    # Some firmware learns the gap without answering.
                    _LOGGER.debug("No reply to the gap calibration command")
                await asyncio.sleep(0.5)
                self._set_status("connected")
            except Exception:
                self._set_status("disconnected")
                raise

    def _notify_calibrated(self) -> None:
        """Tell the user to power-cycle the printer after calibrating."""
        from homeassistant.components import persistent_notification

        german = (self.hass.config.language or "").startswith("de")
        persistent_notification.async_create(
            self.hass,
            "Die Etikettenlücke wurde neu eingemessen. Schalte den Drucker einmal aus "
            "und wieder ein, bevor du druckst."
            if german
            else "The label gap was measured again. Switch the printer off and on "
            "again before printing.",
            title="Fichero",
            notification_id=f"fichero_printer_calibrated_{self.entry.entry_id}",
        )

    async def async_save_favorite(self, text: str) -> None:
        text = text.strip()
        if not text:
            raise HomeAssistantError("Favorite text cannot be empty")
        if text not in self.favorites:
            # Replace the list so HA's state machine can detect that the sensor
            # attributes changed. Mutating it in place also changed the list in
            # the previously published state and suppressed dashboard updates.
            self.favorites = [*self.favorites, text]
            await self._store.async_save(self._stored_data())
            self._notify()

    async def async_delete_favorite(
        self, text: str | None = None, index: int | None = None
    ) -> None:
        """Delete a favorite by stable card index or legacy text value."""
        favorites = list(self.favorites)
        if index is not None:
            if index >= len(favorites):
                raise HomeAssistantError("Favorite no longer exists")
            favorites.pop(index)
        elif text is not None and text in favorites:
            favorites.remove(text)
        else:
            raise HomeAssistantError("Favorite no longer exists")
        self.favorites = favorites
        await self._store.async_save(self._stored_data())
        self._notify()
