"""Connection lifecycle regression tests with simulated HA and BLE boundaries."""

import asyncio
from datetime import datetime
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest


@pytest.fixture
def manager_module(monkeypatch):
    # Keep HA optional for the CLI suite; load the real manager with only its
    # HA boundary stubbed, and use the installed Bleak/connector implementations.
    modules = {
        name: ModuleType(name)
        for name in (
            "homeassistant", "homeassistant.components",
            "homeassistant.components.bluetooth", "homeassistant.core",
            "homeassistant.exceptions", "homeassistant.helpers",
            "homeassistant.helpers.storage", "fichero_test_integration",
        )
    }
    root = Path(__file__).parents[1] / "custom_components" / "fichero_printer"
    modules["fichero_test_integration"].__path__ = [str(root)]
    modules["homeassistant.core"].HomeAssistant = object
    modules["homeassistant.exceptions"].HomeAssistantError = type("HomeAssistantError", (Exception,), {})
    modules["homeassistant.helpers.storage"].Store = Mock()
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    name = "fichero_test_integration.manager"
    spec = importlib.util.spec_from_file_location(name, root / "manager.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def session(manager_module):
    target = SimpleNamespace(address="AA:BB:CC:DD:EE:FF", name="FICHERO_test")
    manager_module.bluetooth.async_ble_device_from_address = Mock(return_value=target)
    manager = manager_module.FicheroManager(Mock(data={}), SimpleNamespace(entry_id="test", data={}))
    manager._press_switchbot = AsyncMock()
    return manager, target


def client(missing=False):
    return SimpleNamespace(
        is_connected=True,
        services=SimpleNamespace(get_characteristic=Mock(return_value=None if missing else object())),
        start_notify=AsyncMock(), clear_cache=AsyncMock(), disconnect=AsyncMock(),
    )


def test_recovers_missing_gatt_services(manager_module, session):
    manager, target = session
    stale, fresh = client(missing=True), client()
    manager_module.establish_connection = AsyncMock(side_effect=[stale, fresh])
    asyncio.run(manager._connect_to_printer(target))
    stale.clear_cache.assert_awaited_once()
    stale.disconnect.assert_awaited_once()
    stale.start_notify.assert_not_awaited()
    assert manager.client is fresh
    assert manager.status == "connected"
    calls = manager_module.establish_connection.call_args_list
    assert calls[0].kwargs["use_services_cache"] is True
    assert calls[1].kwargs["use_services_cache"] is False
    assert manager_module.bluetooth.async_ble_device_from_address.call_count == 2


def test_missing_services_retry_is_bounded(manager_module, session):
    manager, target = session
    first, second = client(True), client(True)
    manager_module.establish_connection = AsyncMock(side_effect=[first, second])
    with pytest.raises(manager_module.HomeAssistantError, match="GATT services unavailable"):
        asyncio.run(manager._connect_to_printer(target))
    assert manager.client is None
    first.disconnect.assert_awaited_once()
    second.disconnect.assert_awaited_once()
    second.clear_cache.assert_not_awaited()


@pytest.mark.parametrize("error", [RuntimeError("notify failed"), asyncio.CancelledError()])
def test_notification_failure_or_cancellation_releases_client(manager_module, session, error):
    manager, target = session
    connection = client()
    connection.start_notify.side_effect = error
    manager_module.establish_connection = AsyncMock(return_value=connection)
    with pytest.raises(type(error)):
        asyncio.run(manager._connect_to_printer(target))
    connection.disconnect.assert_awaited_once()
    assert manager.client is None


def test_old_disconnect_callback_does_not_clear_new_session(session):
    manager, _ = session
    old, current = client(), client()
    manager.client = current
    manager._on_disconnect(old)
    assert manager.client is current
    manager._on_disconnect(current)
    assert manager.client is None


def test_unload_releases_ble_without_switchbot(session):
    manager, _ = session
    connection = client()
    manager.client = connection
    asyncio.run(manager.async_disconnect(power_off=False))
    connection.disconnect.assert_awaited_once()
    manager._press_switchbot.assert_not_awaited()
    assert manager.client is None
    assert manager.status == "disconnected"


def test_success_does_not_clear_cache_or_disconnect(manager_module, session):
    manager, target = session
    connection = client()
    manager_module.establish_connection = AsyncMock(return_value=connection)
    asyncio.run(manager._connect_to_printer(target))
    connection.clear_cache.assert_not_awaited()
    connection.disconnect.assert_not_awaited()
    assert manager.connected


@pytest.mark.parametrize("reason", [
    ("org.bluez.Error.BREDR.ProfileUnavailable", "No more profiles to connect to"),
    ("org.bluez.Error.Failed", "br-connection-not-supported"),
    ("org.bluez.Error.Failed", "br-connection-profile-unavailable"),
])
@pytest.mark.parametrize("wrapped", [False, True])
def test_bredr_failure_selects_le_and_retries(manager_module, session, wrapped, reason):
    manager, target = session
    error = manager_module.BleakDBusError(reason[0], [reason[1]])
    if wrapped:
        error = manager_module.BleakError(f"Connection failed: {error}")
    connection = client()
    manager_module.establish_connection = AsyncMock(side_effect=[error, connection])
    manager_module.prefer_le = AsyncMock(return_value=True)
    asyncio.run(manager._connect_to_printer(target))
    manager_module.prefer_le.assert_awaited_once_with(target)
    assert manager.connected


def test_bredr_unsupported_reports_actionable_error(manager_module, session):
    manager, target = session
    manager_module.establish_connection = AsyncMock(side_effect=manager_module.BleakDBusError(
        "org.bluez.Error.BREDR.ProfileUnavailable", ["No more profiles to connect to"]))
    manager_module.prefer_le = AsyncMock(return_value=False)
    with pytest.raises(manager_module.HomeAssistantError, match="PreferredBearer"):
        asyncio.run(manager._connect_to_printer(target))
    assert manager_module.establish_connection.await_count == 1


def test_switchbot_press_actually_connects_without_monitor(manager_module, session, monkeypatch):
    manager, target = session
    manager.entry.data = {"startup_delay": 0}
    manager._resolve_printer = AsyncMock(return_value=target)
    connection = client()
    manager_module.establish_connection = AsyncMock(return_value=connection)
    asyncio.run(manager.async_connect())
    manager._press_switchbot.assert_awaited_once()
    assert manager.connected
    # Another connect must not turn an already-connected printer off.
    asyncio.run(manager.async_connect())
    assert manager._press_switchbot.await_count == 1


def test_wake_failure_preserves_bluez_error(manager_module, session):
    manager, target = session
    manager.entry.data = {"startup_delay": 0}
    manager._resolve_printer = AsyncMock(return_value=target)
    manager._connect_to_printer = AsyncMock(side_effect=RuntimeError("BlueZ diagnostic"))
    with pytest.raises(manager_module.HomeAssistantError, match="BlueZ diagnostic"):
        asyncio.run(manager.async_connect())
    assert manager.last_error == "BlueZ diagnostic"
    manager._press_switchbot.assert_awaited_once()


def test_switchbot_press_does_not_wait_for_background_connection_lock(session):
    manager, _ = session
    manager.entry.data = {"startup_delay": 0}

    async def run():
        await manager._operation_lock.acquire()
        task = asyncio.create_task(manager.async_connect())
        try:
            # The service call must happen while the background operation still
            # owns the Bluetooth lock.
            for _ in range(10):
                if manager._press_switchbot.await_count:
                    break
                await asyncio.sleep(0)
            manager._press_switchbot.assert_awaited_once()
            assert manager._operation_lock.locked()
            assert not task.done()
        finally:
            manager._operation_lock.release()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    asyncio.run(run())


def test_concurrent_wake_requests_only_press_once(session):
    manager, _ = session
    manager.entry.data = {"startup_delay": 0}
    connected = asyncio.Event()

    async def connect(_target):
        manager.client = SimpleNamespace(is_connected=True)
        connected.set()

    async def run():
        manager._resolve_printer = AsyncMock(return_value=object())
        manager._connect_to_printer = connect
        await asyncio.gather(manager.async_connect(), manager.async_connect())
        await connected.wait()

    asyncio.run(run())
    manager._press_switchbot.assert_awaited_once()


@pytest.mark.parametrize("fails", [False, True])
def test_bluez_sets_only_target_preferred_bearer(manager_module, monkeypatch, fails):
    import dbus_fast
    import dbus_fast.aio
    bluez = sys.modules["fichero_test_integration.bluez"]
    monkeypatch.setattr(bluez.sys, "platform", "linux")
    bus = SimpleNamespace(connect=AsyncMock(), disconnect=Mock(), call=AsyncMock(return_value=SimpleNamespace(
        message_type=dbus_fast.MessageType.ERROR if fails else dbus_fast.MessageType.METHOD_RETURN,
        error_name="org.freedesktop.DBus.Error.UnknownProperty", body=[])))
    factory = Mock(return_value=bus)
    monkeypatch.setattr(dbus_fast.aio, "MessageBus", factory)
    device = SimpleNamespace(address="AA:BB:CC:DD:EE:FF", details={"path": "/org/bluez/hci1/dev_AA_BB_CC_DD_EE_FF"})
    assert asyncio.run(bluez.prefer_le(device)) is (not fails)
    message = bus.call.call_args.args[0]
    assert message.path == device.details["path"]
    assert message.member == "Set"
    assert message.body[:2] == ["org.bluez.Device1", "PreferredBearer"]
    assert message.body[2].value == "le"
    bus.disconnect.assert_called_once()


def test_bluez_never_changes_local_host_for_proxy(manager_module, monkeypatch):
    import dbus_fast.aio
    bluez = sys.modules["fichero_test_integration.bluez"]
    monkeypatch.setattr(bluez.sys, "platform", "linux")
    factory = Mock()
    monkeypatch.setattr(dbus_fast.aio, "MessageBus", factory)
    device = SimpleNamespace(address="AA:BB:CC:DD:EE:FF", details={"source": "esphome-proxy"})
    assert asyncio.run(bluez.prefer_le(device)) is False
    factory.assert_not_called()


def test_monitor_does_not_join_startup_tasks_and_stops_on_unload(session):
    manager, _ = session

    async def run():
        started = asyncio.Event()
        startup_tasks = []
        background_tasks = []

        async def monitor():
            started.set()
            await asyncio.Event().wait()

        def create_startup_task(coro, *args):
            task = asyncio.create_task(coro)
            startup_tasks.append(task)
            return task

        def create_background_task(hass, coro, name):
            assert hass is manager.hass
            task = asyncio.create_task(coro, name=name)
            background_tasks.append(task)
            return task

        manager.hass.async_create_task = create_startup_task
        manager.entry.async_create_background_task = create_background_task
        manager._connection_monitor = monitor
        try:
            await manager.async_start()
            await asyncio.wait_for(started.wait(), 1)
            # A permanent monitor must not be awaited by HA's startup barrier.
            assert not startup_tasks
            await manager.async_start()
            assert len(background_tasks) == 1
            await manager.async_stop()
            assert background_tasks[0].cancelled()
            assert manager._monitor_task is None
        finally:
            for task in startup_tasks + background_tasks:
                task.cancel()
            await asyncio.gather(*startup_tasks, *background_tasks, return_exceptions=True)

    asyncio.run(run())


def test_delete_favorite_by_card_index(session):
    manager, _ = session
    manager.favorites = ["Kitchen", "Garage", "Office"]
    previously_published = manager.favorites
    manager._store = SimpleNamespace(async_save=AsyncMock())
    listener = Mock()
    manager.add_listener(listener)

    asyncio.run(manager.async_delete_favorite(index=1))

    assert manager.favorites == ["Kitchen", "Office"]
    assert previously_published == ["Kitchen", "Garage", "Office"]
    manager._store.async_save.assert_awaited_once_with(
        {"favorites": ["Kitchen", "Office"]}
    )
    listener.assert_called_once()


def test_save_favorite_replaces_published_list(session):
    manager, _ = session
    manager.favorites = ["Kitchen"]
    previously_published = manager.favorites
    manager._store = SimpleNamespace(async_save=AsyncMock())
    listener = Mock()
    manager.add_listener(listener)

    asyncio.run(manager.async_save_favorite("Garage"))

    assert manager.favorites == ["Kitchen", "Garage"]
    assert previously_published == ["Kitchen"]
    manager._store.async_save.assert_awaited_once_with(
        {"favorites": ["Kitchen", "Garage"]}
    )
    listener.assert_called_once()


def test_delete_missing_favorite_reports_error(manager_module, session):
    manager, _ = session
    manager.favorites = ["Kitchen"]
    manager._store = SimpleNamespace(async_save=AsyncMock())

    with pytest.raises(manager_module.HomeAssistantError, match="no longer exists"):
        asyncio.run(manager.async_delete_favorite(index=4))

    manager._store.async_save.assert_not_awaited()


def test_manual_power_connects_without_switchbot_or_delay(manager_module, session, monkeypatch):
    manager, target = session
    manager._press_switchbot = manager_module.FicheroManager._press_switchbot.__get__(manager)
    manager.entry.data = {"startup_delay": 30}
    manager._resolve_printer = AsyncMock(return_value=target)
    manager_module.establish_connection = AsyncMock(return_value=client())
    sleep = AsyncMock()
    monkeypatch.setattr(manager_module.asyncio, "sleep", sleep)
    asyncio.run(manager.async_connect())
    assert manager.connected
    sleep.assert_not_awaited()
    assert manager._resolve_printer.call_args.kwargs["timeout"] == manager_module.MANUAL_POWER_TIMEOUT


def test_manual_power_reports_switched_off_printer(manager_module, session):
    manager, _ = session
    manager._press_switchbot = manager_module.FicheroManager._press_switchbot.__get__(manager)
    manager._resolve_printer = AsyncMock(side_effect=manager_module.HomeAssistantError("nothing"))
    with pytest.raises(manager_module.HomeAssistantError, match="switched on"):
        asyncio.run(manager.async_connect())


def test_user_disconnect_stops_auto_reconnect_until_next_connect(manager_module, session):
    manager, target = session
    connection = client()
    manager.client = connection
    asyncio.run(manager.async_disconnect())
    connection.disconnect.assert_awaited_once()
    manager._press_switchbot.assert_not_awaited()
    assert manager._hold
    manager._visible_printer = Mock(return_value=target)

    async def one_monitor_pass():
        manager._monitor_stop.clear()
        task = asyncio.create_task(manager._connection_monitor())
        await asyncio.sleep(0.05)
        manager._monitor_stop.set()
        await task

    manager_module.establish_connection = AsyncMock(return_value=client())
    asyncio.run(one_monitor_pass())
    manager._visible_printer.assert_not_called()
    assert not manager.connected
    manager._resolve_printer = AsyncMock(return_value=target)
    asyncio.run(manager.async_connect())
    assert not manager._hold and manager.connected


def test_disconnect_presses_switchbot_only_when_configured(session):
    manager, _ = session
    manager.entry.data = {"switchbot_entity": "switch.bot", "power_off_on_disconnect": True}
    asyncio.run(manager.async_disconnect())
    manager._press_switchbot.assert_awaited_once()


def test_gap_calibration_sets_label_mode_then_learns_gap(manager_module, session, monkeypatch):
    manager, _ = session
    sent = []

    async def write(_uuid, data, response=False):
        sent.append(bytes(data))
        if bytes(data) != b"\x10\xff\x03":  # the gap measurement may stay silent
            manager._on_notify(None, bytearray(b"OK"))

    manager.client = SimpleNamespace(is_connected=True, write_gatt_char=write)
    manager._notify_calibrated = Mock()
    real_wait_for = asyncio.wait_for

    async def quick_wait_for(awaitable, timeout):
        return await real_wait_for(awaitable, min(timeout, 0.05))

    monkeypatch.setattr(manager_module.asyncio, "wait_for", quick_wait_for)
    monkeypatch.setattr(manager_module.asyncio, "sleep", AsyncMock())
    asyncio.run(manager.async_calibrate_gap())
    assert sent == [b"\x10\xff\x84\x00", b"\x10\xff\x03"]
    assert manager.status == "connected"
    manager._notify_calibrated.assert_called_once()


def test_reads_battery_and_status_flags(session):
    manager, _ = session
    replies = {b"\x10\xff\x50\xf1": b"\x00\x56", b"\x10\xff\x40": b"\x24"}

    async def write(_uuid, data, response=False):
        manager._on_notify(None, bytearray(replies[bytes(data)]))

    manager.client = SimpleNamespace(is_connected=True, write_gatt_char=write)
    asyncio.run(manager._read_printer_state())
    assert manager.battery == 86
    assert manager.charging is True and manager.paper_out is True and manager.cover_open is False


def test_failed_state_read_keeps_previous_values(session):
    manager, _ = session
    manager.battery = 50

    async def write(_uuid, data, response=False):
        raise RuntimeError("link lost")

    manager.client = SimpleNamespace(is_connected=True, write_gatt_char=write)
    asyncio.run(manager._read_printer_state())
    assert manager.battery == 50


# --- A4 printer and model separation -------------------------------------------------

def _advertisement(name, address):
    device = SimpleNamespace(address=address, name=name)
    return SimpleNamespace(device=device, name=name, service_uuids=["000018f0-0000-1000-8000-00805f9b34fb"])


def test_label_printer_ignores_a4_printer_nearby(manager_module, session):
    manager, _ = session
    manager_module.bluetooth.async_ble_device_from_address = Mock(return_value=None)
    manager_module.bluetooth.async_discovered_service_info = Mock(return_value=[
        _advertisement("FICHERO_6181_BLE", "98:52:11:00:39:1A"),
    ])
    assert manager._visible_printer() is None
    manager_module.bluetooth.async_discovered_service_info.return_value.append(
        _advertisement("FICHERO_5836", "11:22:33:44:55:66")
    )
    assert manager._visible_printer().address == "11:22:33:44:55:66"


def test_a4_printer_only_takes_a4_names(manager_module, session):
    manager, _ = session
    manager.entry.data = {"model": "a4"}
    manager_module.bluetooth.async_ble_device_from_address = Mock(return_value=None)
    manager_module.bluetooth.async_discovered_service_info = Mock(return_value=[
        _advertisement("FICHERO_5836", "11:22:33:44:55:66"),
        _advertisement("unnamed", "22:22:33:44:55:66"),
        _advertisement("FICHERO_6181_BLE", "98:52:11:00:39:1A"),
    ])
    assert manager._visible_printer().address == "98:52:11:00:39:1A"


def test_connection_remembers_the_printer_address(manager_module, session):
    manager, target = session
    manager.hass.config_entries.async_update_entry = Mock()
    manager_module.establish_connection = AsyncMock(return_value=client())
    asyncio.run(manager._connect_to_printer(target))
    manager.hass.config_entries.async_update_entry.assert_called_once_with(
        manager.entry, data={"address": "AA:BB:CC:DD:EE:FF"}
    )


def test_unknown_gatt_layout_falls_back_to_a_write_and_notify_pair(manager_module):
    write = SimpleNamespace(uuid="0000ae01-0000-1000-8000-00805f9b34fb", properties=["write-without-response"])
    notify = SimpleNamespace(uuid="0000ae02-0000-1000-8000-00805f9b34fb", properties=["notify"])
    generic = SimpleNamespace(uuid="00001800-0000-1000-8000-00805f9b34fb", characteristics=[notify, write])
    custom = SimpleNamespace(uuid="0000ae30-0000-1000-8000-00805f9b34fb", characteristics=[write, notify])

    class Services(list):
        def get_characteristic(self, _uuid):
            return None

    services = Services([generic, custom])
    assert manager_module.pick_uart(services) == (write, notify)
    assert "ae30[ae01(write-without-response),ae02(notify)]" in manager_module.describe_gatt(services)


def _frames(stream):
    """Split a stream of GS v 0 frames into (bytes per row, body)."""
    frames = []
    while stream:
        assert stream[:4] == b"\x1d\x76\x30\x00"
        width = int.from_bytes(stream[4:6], "little")
        rows = int.from_bytes(stream[6:8], "little")
        assert 0 < rows <= 240
        frames.append((width, stream[8 : 8 + width * rows]))
        stream = stream[8 + width * rows :]
    return frames


def test_a4_print_sends_roll_job_with_page_width(manager_module, session, monkeypatch):
    manager, _ = session
    manager.entry.data = {
        "model": "a4", "density": 3, "margin_mm": 6.0, "font_size": 12, "a4_bands": "jobs", "a4_feed": "rows",
    }
    sent = []

    async def write(_uuid, data, response=False):
        data = bytes(data)
        sent.append(data)
        if data == b"\x10\xff\x40":
            manager._on_notify(None, bytearray(b"\x00"))
        elif data == b"\x10\xff\xfe\x45":
            manager._on_notify(None, bytearray(b"\xaa"))

    manager.client = SimpleNamespace(is_connected=True, write_gatt_char=write)
    manager._write_char = SimpleNamespace(max_write_without_response_size=244)
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    manager._read_printer_state = AsyncMock()
    real_wait_for = asyncio.wait_for

    async def quick_wait_for(awaitable, timeout):
        return await real_wait_for(awaitable, min(timeout, 0.05))

    monkeypatch.setattr(manager_module.asyncio, "wait_for", quick_wait_for)
    monkeypatch.setattr(manager_module.asyncio, "sleep", AsyncMock())
    asyncio.run(manager.async_print("# Einkauf\n- [ ] Milch", 1))
    # The vendor app's roll sequence with 206-byte rows, here with one job per
    # band of at most 240 rows.
    assert sent[:2] == [b"\x10\xff\x40", b"\x10\xff\x10\x00\x03"]
    stop = b"\x10\xff\xfe\x45"
    assert sent[-1] == stop
    jobs, current = [], []
    for packet in sent[2:]:
        if packet == stop:
            jobs.append(current)
            current = []
        else:
            current.append(packet)
    assert len(jobs) > 1
    raster = b""
    for job in jobs:
        assert job[:3] == [b"\x10\xff\xfe\x01", b"\x00" * 12, b"\x10\xff\x10\x03\x01"]
        assert max(len(chunk) for chunk in job[3:]) <= 200
        (frame,) = _frames(b"".join(job[3:]))
        assert frame[0] == 206
        raster += frame[1]
    counts = [len(_frames(b"".join(job[3:]))[0][1]) // 206 for job in jobs]
    assert counts[:-1] == [240] * (len(counts) - 1)
    # The page ends in 20 mm of blank rows for the tear bar.
    assert raster[-160 * 206:] == bytes(160 * 206) and any(raster)
    assert manager.status == "connected"

    # The web tool's sequence, narrower rows, confirmed packets.
    sent.clear()
    manager.entry.data = {
        **manager.entry.data, "a4_protocol": "web", "a4_width": 1632, "write_mode": "safe", "a4_bands": "stream",
    }
    responses = []
    original = manager.client.write_gatt_char

    async def logged(uuid, data, response=False):
        responses.append(response)
        await original(uuid, data, response)

    manager.client.write_gatt_char = logged
    # A fresh event loop needs fresh synchronisation primitives.
    manager._response, manager._operation_lock, manager._wake_lock = asyncio.Event(), asyncio.Lock(), asyncio.Lock()
    asyncio.run(manager.async_print("x", 1))
    assert sent[1:5] == [b"\x10\xff\x10\x00\x03", b"\x10\xff\x84\x02", b"\x00" * 12, b"\x10\xff\xfe\x01"]
    assert sent[5][4:6] == (204).to_bytes(2, "little")
    # Stream: all bands in one job, a single stop at the end.
    assert sent.count(b"\x10\xff\xfe\x45") == 1 and sent[-1] == b"\x10\xff\xfe\x45"
    assert len(_frames(b"".join(sent[5:-1]))) > 1
    assert any(responses) and not responses[0]


def test_a4_print_stops_when_the_printer_discards_data(manager_module, session, monkeypatch):
    manager, _ = session
    manager.entry.data = {"model": "a4"}

    async def write(_uuid, data, response=False):
        data = bytes(data)
        if data == b"\x10\xff\x40":
            manager._on_notify(None, bytearray(b"\x00"))
        elif data.startswith(b"\x1d\x76\x30"):
            manager._on_notify(None, bytearray(b"\xff\x10\x00\x00\x00\x01"))

    manager.client = SimpleNamespace(is_connected=True, write_gatt_char=write)
    manager._write_char = SimpleNamespace(max_write_without_response_size=20)
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    real_wait_for = asyncio.wait_for

    async def quick_wait_for(awaitable, timeout):
        return await real_wait_for(awaitable, min(timeout, 0.05))

    monkeypatch.setattr(manager_module.asyncio, "wait_for", quick_wait_for)
    monkeypatch.setattr(manager_module.asyncio, "sleep", AsyncMock())
    with pytest.raises(manager_module.HomeAssistantError, match="discarded data"):
        asyncio.run(manager.async_print("x", 1))


def test_channel_setting_wins_over_the_default_order(manager_module):
    found = {
        "0000ff02-0000-1000-8000-00805f9b34fb": "ff02", "0000ff01-0000-1000-8000-00805f9b34fb": "ff01",
        "49535343-8841-43f4-a8d4-ecbe34729bb3": "8841", "49535343-1e4d-4bd9-ba61-23c647249616": "1e4d",
    }
    services = SimpleNamespace(get_characteristic=lambda uuid: found.get(uuid))
    assert manager_module.pick_uart(services) == ("ff02", "ff01")
    assert manager_module.pick_uart(services, "issc") == ("8841", "1e4d")


def test_a4_printer_has_no_gap_to_calibrate(manager_module, session):
    manager, _ = session
    manager.entry.data = {"model": "a4"}
    with pytest.raises(manager_module.HomeAssistantError, match="no label gap"):
        asyncio.run(manager.async_calibrate_gap())


def test_learns_real_mtu_from_bluez(session):
    manager, _ = session
    manager._write_char = SimpleNamespace(max_write_without_response_size=20)

    class Backend:
        _mtu_size = None

        async def _acquire_mtu(self):
            self._mtu_size = 247

    asyncio.run(manager._learn_mtu(SimpleNamespace(_backend=Backend())))
    assert manager._write_size() == 200

    # Proxies have no _acquire_mtu; failures keep the reported size.
    asyncio.run(manager._learn_mtu(SimpleNamespace(_backend=object())))
    assert manager._write_size() == 20

    class Broken:
        async def _acquire_mtu(self):
            raise RuntimeError("NotPermitted")

    asyncio.run(manager._learn_mtu(SimpleNamespace(_backend=Broken())))
    assert manager._write_size() == 20


def test_small_packets_keep_the_data_rate(manager_module, session, monkeypatch):
    manager, _ = session
    sent = []
    manager._send = AsyncMock(side_effect=lambda data, **_: sent.append(data))
    sleeps = []

    async def sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(manager_module.asyncio, "sleep", sleep)
    asyncio.run(manager._send_chunked(bytes(1000), 20, 0.02))
    assert len(sent) == 50 and b"".join(sent) == bytes(1000)
    # One 20 ms pause per 200 bytes, as with 200-byte packets.
    assert sleeps.count(0.02) == 5


def test_a4_job_moves_other_printers_off_the_adapter(manager_module, session, monkeypatch):
    manager, _ = session
    manager.entry.data = {"model": "a4", "feed_mm": 0}
    other = manager_module.FicheroManager(Mock(), SimpleNamespace(entry_id="label", data={}))
    link = other.client = SimpleNamespace(is_connected=True, disconnect=AsyncMock())
    manager.hass.config_entries.async_entries = Mock(return_value=[
        SimpleNamespace(entry_id="test", runtime_data=manager),
        SimpleNamespace(entry_id="label", runtime_data=other),
        SimpleNamespace(entry_id="broken", runtime_data=None),
    ])
    paused_during_job = []

    async def job(rasters, copies):
        paused_during_job.append((other.connected, set(other._paused_for)))
        # No feed configured: the raster is the page alone.
        assert rasters[0][0] * (1648 // 8) == len(rasters[0][1])

    manager._run_a4_job = job
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    asyncio.run(manager.async_print("Hallo", 1))
    assert paused_during_job == [(False, {"test"})]
    link.disconnect.assert_awaited_once()
    # Afterwards the monitor may reconnect the label printer again.
    assert other._paused_for == set()


def test_a4_bands_keep_every_row(manager_module):
    raster = bytes(range(256)) * 206  # 256 rows of 206 bytes
    stream = manager_module.a4_raster_bands(raster, 256, 206, band=100)
    frames = _frames(stream)
    assert [len(body) // 206 for _, body in frames] == [100, 100, 56]
    assert b"".join(body for _, body in frames) == raster


def test_a4_bands_end_between_lines(manager_module):
    bpr = 4
    ink, blank = b"\xff" * bpr, bytes(bpr)
    # 300 rows of text with a blank gap at rows 200-209.
    raster = ink * 200 + blank * 10 + ink * 90
    ranges = manager_module.a4_band_ranges(raster, 300, bpr, band=240)
    assert ranges == [(0, 210), (210, 90)]
    # No blank row in the second half: a hard cut at the band size.
    assert manager_module.a4_band_ranges(ink * 300, 300, bpr, band=240) == [(0, 240), (240, 60)]


def test_a4_page_modes(manager_module):
    raster = (b"\xff" * 206) * 600
    ((rows, frames, data),) = manager_module.a4_jobs(raster, 600, 206, "single")
    assert (rows, frames) == (600, 1)
    # One raster with the full 16-bit row count.
    assert data[:8] == b"\x1d\x76\x30\x00" + (206).to_bytes(2, "little") + (600).to_bytes(2, "little")
    assert data[8:] == raster
    ((rows, frames, data),) = manager_module.a4_jobs(raster, 600, 206, "stream")
    assert (rows, frames) == (600, 3)
    assert b"".join(body for _, body in _frames(data)) == raster
    jobs = manager_module.a4_jobs(raster, 600, 206, "jobs")
    assert [(rows, frames) for rows, frames, _ in jobs] == [(240, 1), (240, 1), (120, 1)]
    assert b"".join(_frames(data)[0][1] for _, _, data in jobs) == raster


def _a4_link(manager, sent, on_stop):
    """A connected A4 printer that answers the status query and the stop."""

    async def write(_uuid, data, response=False):
        data = bytes(data)
        sent.append(data)
        if data == b"\x10\xff\x40":
            manager._on_notify(None, bytearray(b"\x00"))
        elif data == b"\x10\xff\xfe\x45":
            on_stop()

    manager.client = SimpleNamespace(is_connected=True, write_gatt_char=write)
    manager._write_char = SimpleNamespace(max_write_without_response_size=244)
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    manager._read_printer_state = AsyncMock()


def test_a4_default_is_the_whole_page_with_the_feed_command(manager_module, session, monkeypatch):
    manager, _ = session
    manager.entry.data = {"model": "a4"}
    sent = []
    _a4_link(manager, sent, lambda: manager._on_notify(None, bytearray(b"\xaa")))
    real_wait_for = asyncio.wait_for

    async def quick_wait_for(awaitable, timeout):
        return await real_wait_for(awaitable, min(timeout, 0.05))

    monkeypatch.setattr(manager_module.asyncio, "wait_for", quick_wait_for)
    monkeypatch.setattr(manager_module.asyncio, "sleep", AsyncMock())
    asyncio.run(manager.async_print("\n".join(f"Zeile {n}" for n in range(12)), 1))
    # One job: the raster, then the feed command and the stop.
    assert sent.count(b"\x10\xff\xfe\x45") == 1
    assert sent[-2:] == [b"\x10\xff\xf0\xa0\x00", b"\x10\xff\xfe\x45"]
    stream = b"".join(sent[5:-2])
    rows = int.from_bytes(stream[6:8], "little")
    assert rows > 255 and len(stream) == 8 + rows * 206
    # No blank feed rows: the page ends with its own margin (6 mm).
    ink = [any(stream[8 + r * 206 : 8 + (r + 1) * 206]) for r in range(rows)]
    assert rows - 1 - max(r for r, dark in enumerate(ink) if dark) < 80


def test_a4_waits_for_the_page_not_for_notices(manager_module, session):
    manager, _ = session

    def notices_then_done():
        manager._on_notify(None, bytearray(b"\xfb\x00"))
        loop = asyncio.get_running_loop()
        loop.call_later(0.12, manager._on_notify, None, bytearray(b"\xfb\x03"))
        loop.call_later(0.24, manager._on_notify, None, bytearray(b"\xaa"))

    _a4_link(manager, [], notices_then_done)

    async def run(timeout):
        manager._response = asyncio.Event()
        return await manager._stop_a4_job(timeout)

    assert asyncio.run(run(2)) == b"\xaa"

    # Only notices: that is not a finished page.
    _a4_link(manager, [], lambda: manager._on_notify(None, bytearray(b"\xfb\x00")))
    with pytest.raises(manager_module.PrinterNoReply):
        asyncio.run(run(0.2))


def _fast(manager_module, monkeypatch):
    real_wait_for = asyncio.wait_for

    async def quick_wait_for(awaitable, timeout):
        return await real_wait_for(awaitable, min(timeout, 0.05))

    monkeypatch.setattr(manager_module.asyncio, "wait_for", quick_wait_for)
    monkeypatch.setattr(manager_module.asyncio, "sleep", AsyncMock())


def _printer(manager, sent, status=b"\x00", stop=b"\xaa"):
    replies = {b"\x10\xff\x40": status, b"\x10\xff\xfe\x45": stop}

    async def write(_uuid, data, response=False):
        sent.append(bytes(data))
        # The D11s confirms density and paper type with OK.
        setup = b"OK" if data[:3] in (b"\x10\xff\x10", b"\x10\xff\x84") else None
        if reply := replies.get(bytes(data), setup):
            manager._on_notify(None, bytearray(reply))

    manager.client = SimpleNamespace(is_connected=True, write_gatt_char=write)
    manager._read_printer_state = AsyncMock()


@pytest.mark.parametrize("stop", [b"\xaa", None])
@pytest.mark.parametrize(
    ("data", "feed"),
    [
        ({}, b"\x1d\x0c"),
        ({"model": "a4", "feed_mm": 30}, b"\x10\xff\xf0\xf0\x00"),
        ({"model": "a4", "feed_mm": 0}, b"\x10\xff\xf0\xa0\x00"),
    ],
)
def test_feed_advances_without_a_raster(manager_module, session, monkeypatch, data, feed, stop):
    manager, _ = session
    manager.entry.data = data
    sent = []
    _printer(manager, sent, stop=stop)
    _fast(manager_module, monkeypatch)
    asyncio.run(manager.async_feed())
    assert sent[-3:] == [b"\x10\xff\xfe\x01", feed, b"\x10\xff\xfe\x45"]
    assert not any(packet.startswith(b"\x1d\x76\x30") for packet in sent)
    # Feeding is not printing.
    assert manager.last_print is None


def test_feed_without_paper_reports_it_and_stays_connected(manager_module, session, monkeypatch):
    manager, _ = session
    sent = []
    _printer(manager, sent, status=b"\x04")
    _fast(manager_module, monkeypatch)
    with pytest.raises(manager_module.HomeAssistantError, match="not ready"):
        asyncio.run(manager.async_feed())
    assert sent == [b"\x10\xff\x40"]
    assert manager.status == "connected"


@pytest.mark.parametrize("data", [{}, {"model": "a4"}])
def test_test_print_records_the_last_print(manager_module, session, monkeypatch, data):
    manager, _ = session
    manager.entry.data = data
    manager.hass.config.language = "de"
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    sent = []
    _printer(manager, sent)
    _fast(manager_module, monkeypatch)
    util, dt_util = ModuleType("homeassistant.util"), ModuleType("homeassistant.util.dt")
    util.dt = dt_util
    dt_util.now = lambda: datetime(2026, 12, 25, 17, 5)
    monkeypatch.setitem(sys.modules, "homeassistant.util", util)
    monkeypatch.setitem(sys.modules, "homeassistant.util.dt", dt_util)
    asyncio.run(manager.async_test_print())
    assert any(packet.startswith(b"\x1d\x76\x30") for packet in sent)
    assert manager.last_print is not None and manager.last_print.tzinfo is not None
    build = manager._store.async_delay_save.call_args.args[0]
    stored = build()

    manager.last_print = None
    manager._store.async_load = AsyncMock(return_value=stored)
    asyncio.run(manager.async_load())
    assert manager.last_print is not None
    assert manager._stored_data() == stored


def test_old_storage_has_no_last_print(session):
    manager, _ = session
    manager._store.async_load = AsyncMock(return_value={"favorites": ["Milch"]})
    asyncio.run(manager.async_load())
    assert manager.favorites == ["Milch"] and manager.last_print is None


def test_failed_print_keeps_the_last_print(manager_module, session, monkeypatch):
    manager, _ = session
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    _printer(manager, [], status=b"\x04")
    _fast(manager_module, monkeypatch)
    with pytest.raises(manager_module.HomeAssistantError, match="not ready"):
        asyncio.run(manager.async_print("Milch", 1))
    assert manager.last_print is None


def test_label_waits_for_the_a4_page(manager_module, session, monkeypatch):
    label, _ = session
    hass = label.hass
    hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    page = manager_module.FicheroManager(hass, SimpleNamespace(entry_id="a4", data={"model": "a4"}))
    label.entry.runtime_data, page.entry.runtime_data = label, page
    hass.config_entries.async_entries = Mock(return_value=[label.entry, page.entry])
    events = []

    async def run():
        started = asyncio.Event()

        async def a4_job(rasters, copies):
            events.append("page starts")
            started.set()
            await asyncio.sleep(0.05)
            events.append("page done")

        async def labels(*args):
            events.append("label")

        page._run_a4_job, label._print_labels = a4_job, labels
        first = asyncio.create_task(page.async_print("Seite", 1))
        await started.wait()
        assert label._paused_for == {"a4"}
        await asyncio.gather(first, label.async_print("Milch", 1))

    asyncio.run(run())
    assert events == ["page starts", "page done", "label"]
    assert not label._paused_for


@pytest.mark.parametrize(
    ("stop", "message"),
    [(b"\xff\x10\x00\x00\x00\x00", "discarded"), (b"\xff\x04", "out of paper")],
)
def test_label_that_did_not_print_is_an_error(manager_module, session, monkeypatch, stop, message):
    manager, _ = session
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    _printer(manager, [], stop=stop)
    _fast(manager_module, monkeypatch)
    with pytest.raises(manager_module.HomeAssistantError, match=message):
        asyncio.run(manager.async_print("Milch", 1))
    assert manager.last_print is None


@pytest.mark.parametrize(("age", "waits"), [(0.4, True), (60, False)])
def test_label_waits_for_a_new_link_to_settle(manager_module, session, monkeypatch, age, waits):
    manager, _ = session
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    sent = []
    _printer(manager, sent)
    _fast(manager_module, monkeypatch)
    sleeps = []

    async def sleep(seconds):
        sleeps.append((seconds, len(sent)))

    monkeypatch.setattr(manager_module.asyncio, "sleep", sleep)

    async def run():
        manager._connected_at = asyncio.get_running_loop().time() - age
        await manager.async_print("Milch", 1)

    asyncio.run(run())
    long = [entry for entry in sleeps if entry[0] > 1]
    if waits:
        ((seconds, already_sent),) = long
        assert 5 < seconds <= 5.6 and already_sent == 0
    else:
        assert not long
    assert manager.last_print is not None


def _auto_off_printer(manager, sent, minutes=b"\x00\x14", stubborn=False):
    state = {"value": minutes}

    async def write(_uuid, data, response=False):
        data = bytes(data)
        sent.append(data)
        if data == b"\x10\xff\x13":
            manager._on_notify(None, bytearray(state["value"]))
        elif data[:3] == b"\x10\xff\x12":
            if not stubborn:
                state["value"] = data[3:]
            manager._on_notify(None, bytearray(b"OK"))

    manager._store.async_save = AsyncMock()
    manager._read_printer_state = AsyncMock()
    return SimpleNamespace(
        is_connected=True, write_gatt_char=write, disconnect=AsyncMock(), start_notify=AsyncMock(),
        clear_cache=AsyncMock(), services=SimpleNamespace(get_characteristic=Mock(return_value=object())),
    ), state


def test_power_off_shortens_the_idle_time_and_the_next_link_restores_it(manager_module, session):
    manager, target = session
    sent = []
    connection, state = _auto_off_printer(manager, sent)
    manager.client = connection
    asyncio.run(manager.async_power_off())
    assert state["value"] == b"\x00\x01"
    connection.disconnect.assert_awaited_once()
    assert not manager.connected and manager._hold and manager._off_since is not None
    # The old value is stored before the printer is changed, and survives a restart.
    assert manager._stored_data()["auto_off"] == "0014"
    stored = manager._stored_data()
    manager._auto_off = None
    manager._store.async_load = AsyncMock(return_value=stored)
    asyncio.run(manager.async_load())

    manager_module.establish_connection = AsyncMock(return_value=connection)
    asyncio.run(manager._connect_to_printer(target))
    assert state["value"] == b"\x00\x14"
    assert manager._off_since is None and "auto_off" not in manager._stored_data()


def test_power_off_failures_change_nothing(manager_module, session):
    manager, _ = session
    manager.client, state = _auto_off_printer(manager, [], stubborn=True)
    with pytest.raises(manager_module.HomeAssistantError, match="did not accept"):
        asyncio.run(manager.async_power_off())
    assert manager.connected and not manager._hold and manager._auto_off is None

    manager.client = None
    manager._visible_printer = Mock(return_value=None)
    with pytest.raises(manager_module.HomeAssistantError, match="already off"):
        asyncio.run(manager.async_power_off())


def test_reconnects_only_after_the_printer_was_off(manager_module, session):
    manager, _ = session
    manager.entry.data = {"address": "AA:BB:CC:DD:EE:FF"}

    async def run():
        now = asyncio.get_running_loop().time()
        advert = SimpleNamespace(time=now)
        manager_module.bluetooth.async_last_service_info = Mock(return_value=advert)
        manager._hold = True
        # Still advertising after 70 s: keep waiting.
        manager._off_since = now - 70
        manager._check_switched_off()
        assert manager._hold
        # Silent for more than a minute: off. The old advertisement does not count.
        advert.time = now - 65
        manager._check_switched_off()
        assert not manager._hold and manager._off_since is None and not manager._seen_again()
        # Switched on by hand.
        advert.time = asyncio.get_running_loop().time() + 1
        assert manager._seen_again()
        # Never went silent (charging): connect again, which restores the idle time.
        manager._hold, manager._off_since = True, now - 300
        manager._check_switched_off()
        assert not manager._hold and manager._seen_again()

    asyncio.run(run())


@pytest.mark.parametrize(
    ("packets", "restored"),
    [([b"\x00\x1e"], "001e"), ([b"\x00", b"\x1e"], "001e"), ([b"\x1e"], "001e"), ([b"30"], "001e"),
     ([b"30\r\n"], "001e"), ([b"\x01\x02\x03"], "0014"), ([], "0014")],
)
def test_power_off_understands_other_idle_time_replies(manager_module, session, monkeypatch, packets, restored):
    manager, _ = session
    sent = []

    async def write(_uuid, data, response=False):
        sent.append(bytes(data))
        if bytes(data) == b"\x10\xff\x13":
            # Once shortened, this printer answers one minute in its own form.
            shortened = b"\x10\xff\x12\x00\x01" in sent
            for packet in ([b"\x01"] if shortened and len(packets) == 1 and packets[0] == b"\x1e" else
                           [] if shortened else packets):
                manager._on_notify(None, bytearray(packet))
        else:
            manager._on_notify(None, bytearray(b"OK"))

    manager._store.async_save = AsyncMock()
    manager.client = SimpleNamespace(is_connected=True, write_gatt_char=write, disconnect=AsyncMock())
    _fast(manager_module, monkeypatch)
    asyncio.run(manager.async_power_off())
    assert manager._stored_data()["auto_off"] == restored
    assert not manager.connected and manager._hold


@pytest.mark.parametrize(
    ("settings", "idle_minutes", "charging", "off"),
    [({}, 31, False, True), ({}, 29, False, False), ({}, 31, True, False),
     ({"idle_off_minutes": 0}, 600, False, False), ({"idle_off_minutes": 5}, 6, False, True)],
)
def test_idle_printer_is_switched_off(manager_module, session, settings, idle_minutes, charging, off):
    manager, _ = session
    manager.entry.data = settings
    connection, state = _auto_off_printer(manager, [])
    manager.client = connection
    manager.charging = charging

    async def run():
        now = asyncio.get_running_loop().time()
        manager._last_used = now - idle_minutes * 60
        manager._last_state_read = now
        manager._monitor_stop.clear()
        task = asyncio.create_task(manager._connection_monitor())
        await asyncio.sleep(0.8)
        manager._monitor_stop.set()
        await task

    asyncio.run(run())
    assert manager.connected is not off
    assert state["value"] == (b"\x00\x01" if off else b"\x00\x14")


def test_jobs_restart_the_idle_time_but_other_printers_do_not(manager_module, session, monkeypatch):
    manager, target = session
    manager.hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))
    _printer(manager, [])
    _fast(manager_module, monkeypatch)

    async def run():
        now = asyncio.get_running_loop().time()
        manager._last_used = now - 5000
        await manager.async_print("Milch", 1)
        assert manager._last_used >= now

        manager._last_used = now - 5000
        manager.client.disconnect = AsyncMock()
        await manager.async_pause_for("a4")
        manager.resume_after("a4")
        manager_module.establish_connection = AsyncMock(return_value=client())
        await manager._connect_to_printer(target)
        assert manager._last_used == now - 5000
        # Switched on by hand later: counts from the connection.
        manager.client = None
        await manager._connect_to_printer(target)
        assert manager._last_used >= now

    asyncio.run(run())


def test_failed_idle_switch_off_keeps_the_connection(manager_module, session):
    manager, _ = session
    connection, _state = _auto_off_printer(manager, [], stubborn=True)
    manager.client = connection

    async def run():
        now = asyncio.get_running_loop().time()
        manager._last_used = now - 5000
        await manager._switch_off_when_idle()
        assert manager.connected and manager._last_used >= now

    asyncio.run(run())


SLOTS = (
    "FICHERO_test - AA:BB:CC:DD:EE:FF: Failed to connect after 10 attempt(s): No backend with an "
    "available connection slot that can reach address AA:BB:CC:DD:EE:FF was found"
)


@pytest.mark.parametrize("age, after_switch_off, connects", [
    (1, False, True), (165, False, False), (30, True, False),
])
def test_connect_ignores_old_advertisements(manager_module, session, monkeypatch, age, after_switch_off, connects):
    manager, target = session
    manager.entry.data = {"address": target.address}
    monkeypatch.setattr(manager_module, "MANUAL_POWER_TIMEOUT", 0.01)
    manager_module.establish_connection = AsyncMock(return_value=client())
    manager_module.bluetooth.async_discovered_service_info = Mock(return_value=[])
    manager_module.bluetooth.async_scanner_count = Mock(return_value=1)

    async def run():
        now = asyncio.get_running_loop().time()
        manager_module.bluetooth.async_last_service_info = Mock(
            return_value=SimpleNamespace(time=now - age)
        )
        if after_switch_off:
            manager._stale_before = now - age + 1
        await manager.async_connect()

    if connects:
        asyncio.run(run())
        assert manager.connected
    else:
        with pytest.raises(manager_module.HomeAssistantError, match="is it switched on"):
            asyncio.run(run())
        manager_module.establish_connection.assert_not_awaited()


@pytest.mark.parametrize("message, shown", [
    (SLOTS, "Could not connect to the printer: Printer not found - is it switched on?"),
    ("something else", "Could not connect to the printer: something else"),
])
def test_unreachable_printer_is_reported_in_plain_words(manager_module, session, message, shown):
    manager, target = session
    manager.entry.data = {"address": target.address}
    manager_module.bluetooth.async_last_service_info = Mock(return_value=None)
    manager_module.establish_connection = AsyncMock(side_effect=manager_module.BleakError(message))
    with pytest.raises(manager_module.HomeAssistantError) as raised:
        asyncio.run(manager.async_connect())
    assert str(raised.value) == shown
    assert "10 attempt" not in manager.last_error
