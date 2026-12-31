"""Test the config entry migration to 2.6 (SENEC.Connect: wallbox_id without hyphens).

All ids and serial numbers in this file are made up.

Run with: pytest tests/test_migration.py -o asyncio_mode=auto
"""
import copy
import logging
from types import SimpleNamespace

import pytest
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMockResponse

from custom_components.senec import async_migrate_entry

URL = "https://apim-eds-gwc-prod.azure-api.net/senec-connect/v1/systems/device-data/general"

# (system_id, serial_number, wallbox_id) - the 2nd one is a replaced wallbox, the user has disabled the device
ACTIVE = ("p4h1-test-0000-01", "V4-00000001", "11111111-2222-3333-4444-555555555555")
REPLACED = ("v4h1-test-0000-02", "V4-00000002", "99999999-8888-7777-6666-555555555555")

WALLBOX_ENTITIES = {
    "wallbox_ev_connected": ("binary_sensor", "on"),
    "wallbox_ev_charging": ("binary_sensor", "on"),
    "wallbox_charging_power": ("sensor", "6900.0"),
}


def api_data():
    """Return the API response, the wallbox ids are UUIDs with hyphens."""
    return [{
        "battery": {"state": 0, "state_of_charge": 55, "power": 100.0, "voltage": 234.0, "current": 4.6},
        "bessNameplate": {"manufacturer": "SENEC GmbH", "model": "SENEC.Home P4", "serial_number": serial,
                          "system_id": system_id.upper(), "design_capacity": 7100},
        "meter": {"grid_power": 14.6, "consumption": 410.1, "production": 1523.4},
        "evse": [{"id": wallbox_id, "ev_connected": True, "ev_charging": True, "charging_power": 6900.0}],
    } for system_id, serial, wallbox_id in (ACTIVE, REPLACED)]


def entity_id(system, key):
    """Return the entity_id in the registry, Home Assistant has replaced the hyphens with underscores."""
    _, serial, wallbox_id = system
    return f"{WALLBOX_ENTITIES[key][0]}.senec_connect_{serial.lower().replace('-', '')}_{wallbox_id.replace('-', '_')}_{key}"


def unique_id(system, key, wallbox_id, minor_version=6):
    """Return the unique_id, as it was created by the given config entry version."""
    serial = system[1].lower().replace("-", "")
    if minor_version == 4:
        return f"senec.senec.connect_{serial}_{wallbox_id}_{key}"
    return f"snci_uid_{WALLBOX_ENTITIES[key][0]}.senec_connect_{serial}_{wallbox_id}_{key}"


@pytest.fixture(autouse=True)
def custom_integration(enable_custom_integrations, monkeypatch):
    """Enable the integration, it also reads the request_info, which is missing in the mocked response."""
    monkeypatch.setattr(AiohttpClientMockResponse, "request_info", SimpleNamespace(real_url=URL, headers={}), raising=False)


def create_installation(hass, minor_version):
    """Create the entry and the registries, as the released versions have left them behind."""
    stored_systems = {a_system["bessNameplate"]["system_id"].lower(): {**a_system["bessNameplate"], "evse": [a_system["evse"][0]["id"]]}
                      for a_system in api_data()}
    entry = MockConfigEntry(domain="senec", title="SENEC.Connect", version=2, minor_version=minor_version, data={
        "type": "senec_connect", "name": "SENEC.Connect", "senec_connect_key": "dummy", "scan_interval": 60,
        "senec_connect_systems": stored_systems})
    entry.add_to_hass(hass)

    devices, entities = dr.async_get(hass), er.async_get(hass)
    device_ids = []
    for system in (ACTIVE, REPLACED):
        device = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("senec", system[0], system[2])},
                                             serial_number=system[2])  # devices without a serial_number would be purged
        device_ids.append(device.id)
        for key, (domain, _) in WALLBOX_ENTITIES.items():
            entities.async_get_or_create(domain, "senec", unique_id(system, key, system[2], minor_version), config_entry=entry,
                                         device_id=device.id, suggested_object_id=entity_id(system, key).split(".")[1])

    # some adjustments by the user
    devices.async_update_device(device_ids[0], name_by_user="My wallbox")
    devices.async_update_device(device_ids[1], disabled_by=dr.DeviceEntryDisabler.USER)
    entities.async_update_entity(entity_id(ACTIVE, "wallbox_charging_power"), name="My power")

    # another integration has added an entity to our device
    helper = MockConfigEntry(domain="integration")
    helper.add_to_hass(hass)
    entities.async_get_or_create("sensor", "integration", "a-helper", config_entry=helper, device_id=device_ids[0],
                                 suggested_object_id="wallbox_energy")
    return entry, device_ids


def assert_migrated(hass, entry, device_ids):
    """Same entities and devices as before, only the ids have changed - and nothing exists twice."""
    assert (entry.version, entry.minor_version) == (2, 6)

    entities = er.async_get(hass)
    assert {an_entity.entity_id: an_entity.unique_id
            for an_entity in er.async_entries_for_config_entry(entities, entry.entry_id) if "_wallbox_" in an_entity.unique_id
            } == {entity_id(system, key): unique_id(system, key, system[2].replace("-", ""))
                  for system in (ACTIVE, REPLACED) for key in WALLBOX_ENTITIES}
    assert entities.async_get(entity_id(ACTIVE, "wallbox_charging_power")).name == "My power"

    a_helper = entities.async_get("sensor.wallbox_energy")
    assert (a_helper.unique_id, a_helper.device_id) == ("a-helper", device_ids[0])

    wallboxes = {an_id[2]: a_device for a_device in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
                 for an_id in a_device.identifiers if len(an_id) == 3}
    active, replaced = (system[2].replace("-", "") for system in (ACTIVE, REPLACED))
    assert {an_id: a_device.id for an_id, a_device in wallboxes.items()} == {active: device_ids[0], replaced: device_ids[1]}
    assert wallboxes[active].name_by_user == "My wallbox"
    assert wallboxes[replaced].disabled_by is dr.DeviceEntryDisabler.USER

    stored_systems = entry.data["senec_connect_systems"]
    assert stored_systems[ACTIVE[0]]["evse"] == [active]
    assert stored_systems[REPLACED[0]]["evse"] == [replaced]


@pytest.mark.parametrize("minor_version", [4, 5])
async def test_wallbox_ids(hass, aioclient_mock, caplog, minor_version):
    """2.4 is used up to 2026.12.0, 2.5 by 2026.12.1 and 2026.12.2."""
    aioclient_mock.get(URL, json=api_data())
    entry, device_ids = create_installation(hass, minor_version)

    for _ in range(2):  # the second start must not change anything
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert_migrated(hass, entry, device_ids)

    for key, (_, state) in WALLBOX_ENTITIES.items():
        assert hass.states.get(entity_id(ACTIVE, key)).state == state
    assert not [a_record for a_record in caplog.records
                if a_record.levelno >= logging.WARNING and "invalid entity ID" in a_record.getMessage()]


async def test_api_not_available_during_start(hass, aioclient_mock):
    """The entities are created from the stored systems, this must not add the wallbox a second time."""
    aioclient_mock.get(URL, status=503)
    entry, device_ids = create_installation(hass, 5)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert_migrated(hass, entry, device_ids)


async def test_wallbox_was_already_created_with_the_new_id(hass, aioclient_mock):
    """Somebody has used the main branch before this migration was added."""
    aioclient_mock.get(URL, json=api_data())
    entry, device_ids = create_installation(hass, 5)
    new_wallbox_id = ACTIVE[2].replace("-", "")
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("senec", ACTIVE[0], new_wallbox_id)},
                                                    serial_number=new_wallbox_id)
    for key, (domain, _) in WALLBOX_ENTITIES.items():
        er.async_get(hass).async_get_or_create(domain, "senec", unique_id(ACTIVE, key, new_wallbox_id), config_entry=entry, device_id=device.id)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert_migrated(hass, entry, device_ids)


async def test_system_without_wallbox(hass, aioclient_mock):
    """No wallbox at all, neither in the API response nor in the stored systems."""
    data = copy.deepcopy(api_data()[:1])
    data[0]["evse"] = []
    aioclient_mock.get(URL, json=data)
    entry = MockConfigEntry(domain="senec", title="SENEC.Connect", version=2, minor_version=5, data={
        "type": "senec_connect", "name": "SENEC.Connect", "senec_connect_key": "dummy", "scan_interval": 60,
        "senec_connect_systems": {ACTIVE[0]: data[0]["bessNameplate"]}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.minor_version == 6
    assert hass.states.get("sensor.senec_connect_v400000001_grid_state_power") is not None


@pytest.mark.parametrize("system_type", ["web", "senec"])
async def test_other_system_types_keep_their_ids(hass, system_type):
    """The WebAPI wallbox devices also contain a wallbox id with hyphens, they are not affected."""
    entry = MockConfigEntry(domain="senec", title="other", version=2, minor_version=5, data={"type": system_type, "host": "a_host"})
    entry.add_to_hass(hass)
    identifiers = {("senec", "a_host", "a_device", ACTIVE[2])}
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers=identifiers)
    an_entity = er.async_get(hass).async_get_or_create("sensor", "senec", "snci_uid_sensor.other_a-key", config_entry=entry, device_id=device.id)

    assert await async_migrate_entry(hass, entry)
    assert entry.minor_version == 6
    assert dr.async_get(hass).async_get(device.id).identifiers == identifiers
    assert er.async_get(hass).async_get(an_entity.entity_id).unique_id == "snci_uid_sensor.other_a-key"
