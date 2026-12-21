"""Synthetic behavioral cases only: no household names or captured user packets."""

import asyncio
import importlib
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from _luma_under_test.parser import parse_inventory, parse_sub_admin
from _luma_under_test.registry import SubdeviceRegistry
from conftest import PACKAGE


def packet(kind=2, alarm=0, index=42, name="Detector A", firmware=0x27):
    """Construct an artificial individual report using the established layout."""
    header = bytes(
        (3, 7, index, kind, 255, 255, alarm, 0, 0, 0, 85, 255, 255, 22, 50, 1, firmware)
    )
    encoded = name.encode("utf-16-le")
    return header + len(encoded).to_bytes(2, "little") + encoded


def inventory(kind=2, online=1):
    body = bytearray(packet(kind=kind)[2:-1])
    body[13] = online
    return bytes((2, 7, 1, len(body))) + body


@pytest.mark.parametrize("kind,field", [(2, "smoke"), (0x17, "smoke"), (18, "heat")])
@pytest.mark.parametrize("state,expected", [(0, False), (1, True), (255, None)])
def test_alarm_states(kind, field, state, expected):
    device = parse_sub_admin(packet(kind=kind, alarm=state))
    assert getattr(device, field) is expected
    assert device.name == "Detector A"
    assert (device.battery, device.rssi, device.tamper) == (85, 50, False)


@pytest.mark.parametrize("name", ["A", "Detector B", "Example ø", "Demo 🔥"])
def test_name_framing(name):
    raw = packet(name=name)
    assert parse_sub_admin(raw).name == name
    if raw[-1] == 0:
        assert parse_sub_admin(raw[:-1]).name == name
    else:
        assert parse_sub_admin(raw[:-1]) is None
    assert parse_sub_admin(raw[:-2]) is None


@pytest.mark.parametrize("kind", [2, 0x17, 18, 10, 0x15])
def test_inventory_online_transitions(kind):
    registry = SubdeviceRegistry("example-gateway")
    for online in (1, 0, 1):
        raw = inventory(kind, online)
        assert len(parse_inventory(raw)) == 1
        registry.update_many(raw, received_at=datetime.now(UTC))
        assert registry.devices[42].online is bool(online)
        assert registry.inventory_counts == {
            "devices": 1,
            "online_devices": online,
            "offline_devices": 1 - online,
        }


@pytest.mark.parametrize("kind,field", [(2, "smoke"), (0x17, "smoke"), (18, "heat")])
def test_remote_inventory_and_text_do_not_clear_alarm(kind, field):
    registry = SubdeviceRegistry("example-gateway")
    registry.update(packet(kind=kind, alarm=1))
    registry.update(packet(kind=10, index=43, name="Remote A"))
    registry.update_many(inventory(kind))
    registry.update("Detector A Alarm Restored SN:ABCDEF12".encode("utf-16-be"))
    assert getattr(registry.devices[42], field) is True
    registry.update(packet(kind=kind, alarm=0))
    assert getattr(registry.devices[42], field) is False


def gateway(ha):
    module = importlib.import_module(f"{PACKAGE}.coordinator")
    entry = SimpleNamespace(
        entry_id="example",
        data={"tuya_entry_id": "example-tuya"},
        async_on_unload=lambda listener: None,
    )
    manager = SimpleNamespace(
        device_map={"example": SimpleNamespace(status={}, online=True)}
    )
    gw = module.LumaGateway(
        SimpleNamespace(add_job=ha.add_job, async_add_executor_job=ha.executor),
        entry,
        manager,
        "example",
    )
    entry.runtime_data = gw
    return gw, entry


@pytest.mark.parametrize(
    "kind,model",
    [
        (2, "Luma Smoke Alarm"),
        (0x17, "Luma Smoke Alarm"),
        (18, "Luma Heat Alarm"),
        (10, "Luma RC350"),
        (0x15, "Luma Siren"),
    ],
)
@pytest.mark.parametrize("firmware", [0x27, 0x39, 0xFF])
def test_generic_model_survives_firmware_changes(ha, kind, model, firmware):
    gw, _ = gateway(ha)
    gw._publish_devices(gw.registry.update_many(packet(kind=kind, firmware=firmware)))
    assert ha.devices[("housegard_luma", "example_42")]["model"] == model


@pytest.mark.parametrize(
    "button_class",
    ["LumaRefreshButton", "LumaNetworkTestButton", "LumaSoundTestButton"],
)
def test_gateway_metadata_does_not_rename_device(ha, button_class):
    gw, _ = gateway(ha)
    button = getattr(importlib.import_module(f"{PACKAGE}.button"), button_class)(gw)
    assert button._attr_device_info == {
        "identifiers": {("tuya", "example")},
        "manufacturer": "Housegard",
        "model": "Luma GW650",
    }


@pytest.mark.parametrize("kind,field", [(2, "smoke"), (0x17, "smoke"), (18, "heat")])
def test_same_entity_updates_without_recreation(ha, kind, field):
    gw, entry = gateway(ha)
    platform = importlib.import_module(f"{PACKAGE}.binary_sensor")
    entities = []
    asyncio.run(platform.async_setup_entry(gw.hass, entry, entities.extend))
    alarm = None
    for state in (0, 1, 0):
        gw._publish_devices(gw.registry.update_many(packet(kind=kind, alarm=state)))
        ha.send(gw.hass, gw.signal)
        matches = [e for e in entities if e._attr_translation_key == field]
        assert len(matches) == 1
        if alarm is None:
            alarm = matches[0]
        assert matches[0] is alarm and alarm.is_on is bool(state)


def test_store_round_trip_and_gateway_isolation(ha):
    storage = importlib.import_module(f"{PACKAGE}.storage")
    registry = SubdeviceRegistry("example-gateway")
    registry.update(packet(kind=18, alarm=1))
    data = storage.serialize(registry)
    assert storage.deserialize(data, "example-gateway")[42].heat is True
    with pytest.raises(ValueError):
        storage.deserialize(data, "another-example")


def test_command_constants_unchanged():
    from _luma_under_test.const import (
        INVENTORY_QUERY,
        NETWORK_TEST_COMMAND,
        SOUND_TEST_COMMAND,
    )

    assert INVENTORY_QUERY == "Agc="
    assert NETWORK_TEST_COMMAND == "Bwf/Azw="
    assert SOUND_TEST_COMMAND == "Bwf/Ag=="


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Remote A Test Device SN:ABCDEF12", "test"),
        ("Remote A Silence Device SN:ABCDEF12", "hush"),
        ("Remote A Locate Device SN:ABCDEF12", "locate"),
        ("Remote A Locate Device No:ABCDEF12345", "locate"),
        ("Remote B SilHncH DHvice SN:12345678", "hush"),
        ("Remote A Locate Device SN:invalid", None),
        ("Remote A Unknown Device SN:ABCDEF12", None),
    ],
)
def test_operation_diagnostic_vocabulary(text, expected):
    from _luma_under_test.operation_log import classify_operation_log

    assert classify_operation_log(text.encode("utf-16-be")) == expected


def test_remote_reports_and_logs_never_send_commands(ha):
    gw, _ = gateway(ha)
    sent = []
    gw.manager.send_commands = lambda *args: sent.append(args)
    gw.registry.update(packet(alarm=1))
    gw._handle_live_packet(
        SimpleNamespace(
            value=packet(kind=10, index=43, name="Remote A"),
            code="sub_admin",
            received_at=datetime.now(UTC).isoformat(),
        )
    )
    gw._handle_operation_packet(
        SimpleNamespace(
            value="Remote A Locate Device SN:ABCDEF12".encode("utf-16-be"),
            origin="live_report",
            truncated=False,
            received_at=datetime.now(UTC).isoformat(),
        )
    )
    assert sent == []
    assert gw.registry.devices[42].smoke is True
    assert gw.registry.devices[43].device_type == 10


@pytest.mark.parametrize(
    "method,args,payload",
    [
        ("async_locate", (42,), "BwcqBA=="),
        ("async_network_test", (), "Bwf/Azw="),
        ("async_sound_test", (), "Bwf/Ag=="),
        ("async_request_inventory", (), "Agc="),
    ],
)
def test_explicit_commands_use_existing_tuya_manager(ha, method, args, payload):
    gw, _ = gateway(ha)
    gw.registry.update(packet())
    gw.manager.mq = SimpleNamespace(add_message_listener=lambda listener: None)
    sent = []
    gw.manager.send_commands = lambda *args: sent.append(args)
    asyncio.run(getattr(gw, method)(*args))
    assert sent == [("example", [{"code": "sub_admin", "value": payload}])]


@pytest.mark.parametrize("result", [False, {"success": False}, OSError("private")])
@pytest.mark.parametrize("method", ["async_network_test", "async_sound_test"])
def test_command_failures_are_reported_without_transport_details(ha, method, result):
    gw, _ = gateway(ha)
    gw.manager.mq = object()

    def send(*args):
        if isinstance(result, Exception):
            raise result
        return result

    gw.manager.send_commands = send
    with pytest.raises(RuntimeError) as error:
        asyncio.run(getattr(gw, method)())
    assert "private" not in str(error.value)
    assert gw.registry.devices == {}


@pytest.mark.parametrize("kind", [2, 0x17])
def test_smoke_type_persistence_entities_locate_and_online(ha, kind):
    gw, entry = gateway(ha)
    gw.registry.update(packet(kind=kind, alarm=1))
    storage = importlib.import_module(f"{PACKAGE}.storage")
    gw.registry.devices = storage.deserialize(storage.serialize(gw.registry), "example")
    restored = gw.registry.devices[42]
    assert restored.device_type == kind
    assert restored.smoke is True and restored.tamper is False
    assert (restored.battery, restored.rssi) == (85, 50)
    assert restored.online is None
    gw.registry.update(packet(kind=kind, alarm=255))
    assert gw.registry.devices[42].smoke is True
    gw.registry.update(packet(kind=kind, alarm=0))
    assert gw.registry.devices[42].smoke is False

    entities = []
    for platform in ("binary_sensor", "sensor", "button"):
        module = importlib.import_module(f"{PACKAGE}.{platform}")
        asyncio.run(module.async_setup_entry(gw.hass, entry, entities.extend))
    device_entities = [e for e in entities if getattr(e, "index", None) == 42]
    assert {e._attr_unique_id for e in device_entities} == {
        f"example_42_{key}"
        for key in (
            "smoke",
            "tamper",
            "online",
            "battery",
            "rssi",
            "last_seen",
            "locate",
        )
    }
    gw.manager.mq = object()
    sent = []
    gw.manager.send_commands = lambda *args: sent.append(args)
    asyncio.run(gw.async_locate(42))
    assert sent == [("example", [{"code": "sub_admin", "value": "BwcqBA=="}])]
    assert gw.registry.apply_online_event(
        "Detector A Smoke Online SN:ABCDEF12".encode("utf-16-be"), datetime.now(UTC)
    )
    assert gw.registry.devices[42].online is True
    assert not gw.registry.apply_online_event(
        "Detector A Heat Online SN:ABCDEF12".encode("utf-16-be"), datetime.now(UTC)
    )
    gw.capture.record(packet(kind=kind, alarm=1), "live_report")
    assert gw.capture.diagnostics()["packets"][-1]["smoke_raw"] == 1


def test_siren_read_only(ha):
    gw, entry = gateway(ha)
    now = datetime.now(UTC)
    raw = packet(kind=0x15, alarm=1, name="Siren A", firmware=0x10)
    (cached,) = gw.registry.update_many(raw, cached=True, received_at=now)
    assert cached.last_seen is cached.online is None
    (fresh,) = gw.registry.update_many(raw, received_at=now)
    assert fresh.last_seen == now
    assert (fresh.name, fresh.firmware, fresh.battery, fresh.rssi) == (
        "Siren A",
        "1.0",
        85,
        50,
    )
    assert fresh.smoke is fresh.heat is fresh.tamper is None
    storage = importlib.import_module(f"{PACKAGE}.storage")
    data = storage.serialize(gw.registry)
    data["devices"][0].update(smoke=True, heat=True, tamper=True)
    gw.registry.devices = storage.deserialize(data, "example")
    restored = gw.registry.devices[42]
    assert restored.device_type == 0x15 and restored.last_seen == now
    assert restored.smoke is restored.heat is restored.tamper is restored.online is None
    entities = []
    for platform in ("binary_sensor", "sensor", "button"):
        module = importlib.import_module(f"{PACKAGE}.{platform}")
        asyncio.run(module.async_setup_entry(gw.hass, entry, entities.extend))
    assert {e._attr_unique_id for e in entities if getattr(e, "index", None) == 42} == {
        f"example_42_{key}" for key in ("online", "battery", "rssi", "last_seen")
    }
    gw.manager.mq = object()
    gw.manager.send_commands = lambda *args: pytest.fail("unexpected command")
    assert not gw.can_locate(42)


def test_siren_inventory_and_index_reuse():
    registry = SubdeviceRegistry("example")
    registry.update(packet(alarm=1))
    mixed = (
        bytes((2, 7, 2))
        + inventory(0x15)[3:]
        + bytes((len(packet()) - 3,))
        + packet(index=43)[2:-1]
    )
    siren, detector = registry.update_many(mixed)
    assert detector.index == 43
    assert siren.online is True and siren.last_seen is None
    assert (siren.battery, siren.rssi) == (85, 50)
    assert siren.smoke is siren.heat is siren.tamper is None
    raw = bytearray(packet(kind=0x15))
    raw[10], raw[14] = 101, 255
    device = parse_sub_admin(raw)
    assert device.battery is device.rssi is None
    assert parse_sub_admin(raw[:-2]) is None


@pytest.mark.parametrize("initial", [0x02, 0x17, 0x12, 0x15])
@pytest.mark.parametrize("source", ["individual", "inventory"])
def test_live_type_changes_reconcile_entities_without_changing_ids(ha, initial, source):
    gw, entry = gateway(ha)
    gw.manager.mq = object()
    gw.manager.send_commands = lambda *args: pytest.fail("unexpected command")
    entities = []
    for platform in ("binary_sensor", "sensor", "button"):
        module = importlib.import_module(f"{PACKAGE}.{platform}")
        asyncio.run(module.async_setup_entry(gw.hass, entry, entities.extend))

    original = {}
    common = {"online", "battery", "rssi", "last_seen"}
    for kind in (initial, 0x15, 0x02, 0x12, 0x17, 0x15, initial):
        raw = packet(kind=kind) if source == "individual" else inventory(kind)
        gw.registry.update_many(raw, received_at=datetime.now(UTC))
        ha.send(gw.hass, gw.signal)
        ha.send(gw.hass, gw.signal)
        current = [e for e in entities if getattr(e, "index", None) == 42]
        ids = [e._attr_unique_id for e in current]
        assert len(ids) == len(set(ids))
        expected = (
            common
            if kind == 0x15
            else common | {"tamper", "locate", "heat" if kind == 0x12 else "smoke"}
        )
        assert {f"example_42_{key}" for key in expected} <= set(ids)
        for entity in current:
            uid = entity._attr_unique_id
            if uid in original:
                assert entity is original[uid]
            original[uid] = entity
            key = uid.removeprefix("example_42_")
            if key not in expected:
                assert entity.available is False, (kind, key)
        if kind == 0x15:
            assert not gw.can_locate(42)
            locate = original.get("example_42_locate")
            if locate is not None:
                with pytest.raises(RuntimeError):
                    asyncio.run(locate.async_press())
        else:
            # Inventory does not establish alarm state; a report enables it.
            gw.registry.update(packet(kind=kind))
            ha.send(gw.hass, gw.signal)
            active = "heat" if kind == 0x12 else "smoke"
            assert original[f"example_42_{active}"].available
            assert original["example_42_tamper"].available
            assert original["example_42_locate"].available


def test_type_changes_keep_other_indexes_and_entity_subscriptions(ha):
    gw, entry = gateway(ha)
    gw.manager.send_commands = lambda *args: pytest.fail("unexpected command")
    gw.registry.update(packet(index=42))
    gw.registry.update(packet(index=43, kind=0x12))
    entities = []
    module = importlib.import_module(f"{PACKAGE}.binary_sensor")
    asyncio.run(module.async_setup_entry(gw.hass, entry, entities.extend))
    for entity in entities:
        entity.hass = gw.hass
        asyncio.run(entity.async_added_to_hass())
    originals = {entity._attr_unique_id: entity for entity in entities}
    tamper = originals["example_42_tamper"]
    other = originals["example_43_heat"]
    for kind, expected in ((0x15, False), (0xFE, False), (0x17, True)):
        gw.registry.update(packet(kind=kind))
        ha.send(gw.hass, gw.signal)
        assert tamper.available is expected
        assert other.available
        assert tamper.writes == other.writes
    assert tamper.writes == 3
    assert {entity._attr_unique_id: entity for entity in entities} == originals
