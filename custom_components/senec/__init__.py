"""The senec integration."""
import asyncio
import logging
from datetime import timedelta
from pathlib import Path
from typing import Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_SCAN_INTERVAL, CONF_TYPE, CONF_NAME, CONF_USERNAME, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant, Event
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import entity_registry, config_validation as config_val, device_registry as device_reg
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntry, async_entries_for_config_entry
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.storage import STORAGE_DIR
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.loader import async_get_integration
from homeassistant.util import slugify

try:
    from homeassistant.helpers.typing import Undefined as HA_UNDEFINED  # type: ignore[attr-defined]
except ImportError:
    from homeassistant.helpers.typing import UNDEFINED as HA_UNDEFINED

from custom_components.senec.pysenec_ha.senec_lala import SenecLocal
from custom_components.senec.pysenec_ha.senec_web import SenecOnline
from custom_components.senec.pysenec_ha.senec_inverter import InverterLocal
from custom_components.senec.pysenec_ha.senec_openapi import SenecLocalOpenApi
from custom_components.senec.pysenec_ha.senec_connect import SenecConnect

from custom_components.senec.pysenec_ha import util, ReConfigurationRequired

from custom_components.senec.pysenec_ha.constants import (
    SENEC_SECTION_BMS,
    SENEC_SECTION_BMS_CELLS,
    SENEC_SECTION_ENERGY,
    SENEC_SECTION_FAN_SPEED,
    SENEC_SECTION_STATISTIC,
    SENEC_SECTION_PV1,
    SENEC_SECTION_PM1OBJ1,
    SENEC_SECTION_PM1OBJ2,
    SENEC_SECTION_PWR_UNIT,
    SENEC_SECTION_SOCKETS,
    SENEC_SECTION_TEMPMEASURE,
    SENEC_SECTION_WALLBOX
)
from . import service as SenecService
from .const import (
    StaticFuncs,
    DOMAIN,
    UUID_PREFIX,
    MANUFACTURE,
    DEFAULT_HOST,
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL_SENECV2,

    SYSTYPE_NAME_SENEC,
    SYSTYPE_NAME_INVERTER,
    SYSTYPE_NAME_WEBAPI,
    SYSTYPE_NAME_OPENAPI,

    CONF_TOTP_SECRET,
    CONF_TOTP_URL,
    CONF_USE_HTTPS,
    CONF_DEV_TYPE,
    CONF_DEV_MODEL,
    CONF_DEV_SERIAL,
    CONF_DEV_VERSION,
    CONF_SYSTYPE_SENEC,
    CONF_SYSTYPE_SENEC_V2,
    CONF_SYSTYPE_INVERTER,
    CONF_SYSTYPE_WEB,
    CONF_SYSTYPE_OPENAPI,
    CONF_OPENAPI_TOKEN,
    CONF_IGNORE_SYSTEM_STATE,
    CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION,
    CONF_TOTP_ALREADY_USED,
    CONF_MUST_START_POST_MIGRATION_PROCESS,
    CONF_SYSTYPE_SENECCONNECT,
    CONF_SENECCONENCT_KEY,
    CONF_SENECCONENCT_SYSTEMS,

    MAIN_SENSOR_TYPES,
    MAIN_BUTTON_TYPES,
    MAIN_BIN_SENSOR_TYPES,
    MAIN_SWITCH_TYPES,
    MAIN_NUMBER_TYPES,
    MAIN_SELECT_TYPES,
    QUERY_BMS_KEY,
    QUERY_BMS_CELLS_KEY,
    QUERY_PV1_KEY,
    QUERY_PM1OBJ1_KEY,
    QUERY_PM1OBJ2_KEY,
    QUERY_FANDATA_KEY,
    QUERY_WALLBOX_KEY,
    QUERY_SOCKETS_KEY,
    QUERY_SPARE_CAPACITY_KEY,
    QUERY_PEAK_SHAVING_KEY,
    QUERY_TOTALS_KEY,
    QUERY_SYSTEM_DETAILS_KEY,
    QUERY_SGREADY_KEY,
    IGNORE_SYSTEM_STATE_KEY,
    SERVICE_SET_PEAKSHAVING,
    CONFIG_VERSION,
    CONFIG_MINOR_VERSION,
    STARTUP_MESSAGE
)
from .entity import CustomFriendlyNameEntity

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["binary_sensor", "button", "number", "select", "sensor", "switch"]
DEVICE_REG_CLEANUP_RUNNING = False


def get_log_prefix(config_entry: ConfigEntry):
    if CONF_TYPE in config_entry.data:
        a_type = config_entry.data[CONF_TYPE]
        if a_type == CONF_SYSTYPE_INVERTER:
            return "[INV] "
        elif a_type == CONF_SYSTYPE_WEB:
            return "[WEB] "
        elif a_type == CONF_SYSTYPE_OPENAPI:
            return "[OPENAPI] "
        elif a_type == CONF_SYSTYPE_SENECCONNECT:
            return "[SENECCONNECT] "
        else:
            return "[LAN] "
    return "UNKNOWN"


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry):
    logprefix: Final = get_log_prefix(config_entry)
    if config_entry.version == 1:
        if config_entry.data is not None and len(config_entry.data) > 0:
            _LOGGER.debug(f"{logprefix}async_migrate_entry(): Migrating configuration from version {config_entry.version}.{config_entry.minor_version}")
            if config_entry.options is not None and len(config_entry.options):
                new_data = {**config_entry.data, **config_entry.options}
            else:
                new_data = config_entry.data
            hass.config_entries.async_update_entry(config_entry, data=new_data, options={}, version=2, minor_version=0)
            _LOGGER.debug(f"{logprefix}async_migrate_entry(): Migration to configuration version {config_entry.version}.{config_entry.minor_version} successful")

    # update from 2.0 [completed wallbox implementation - and fixed total statistics stuff]
    if config_entry.version == 2:
        # update from 2.0 to 2.1
        if config_entry.minor_version == 0:
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration from v{config_entry.version}.{config_entry.minor_version} to v2.1")
            if CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_WEB:
                await _migration_to_2_1_senecweb(hass, config_entry, logprefix)
            hass.config_entries.async_update_entry(config_entry, version=2, minor_version=1)
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration to configuration version {config_entry.version}.{config_entry.minor_version} successful")

        # update from 2.1 to 2.2 [mark config entry to purge data]
        if config_entry.minor_version == 1:
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration from v{config_entry.version}.{config_entry.minor_version} to v2.2")
            if CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_WEB:
                _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration for WebAPI we must mark for clearing ONCE")
                # we must purge the 'last_stored_value' - but we can do that only during the loading phase of the config_entry
                new_config_entry_data = {**config_entry.data, **{CONF_MUST_START_POST_MIGRATION_PROCESS: True}}
                hass.config_entries.async_update_entry(config_entry, data=new_config_entry_data, version=2, minor_version=2)
                _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration cache file marked for clearing for WebAPI - migrated to version 2.2")
            else:
                # do nothing for other system-types (inverter or local, just update the version info...
                hass.config_entries.async_update_entry(config_entry, version=2, minor_version=2)
                _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration to configuration version {config_entry.version}.{config_entry.minor_version} successful")

        # update from 2.2 to 2.3 [ensure that all unique_id's are lower case!]
        if config_entry.minor_version == 2:
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration from v{config_entry.version}.{config_entry.minor_version} to v2.3")
            _migration_to_2_3_alltypes(hass, config_entry, logprefix)
            hass.config_entries.async_update_entry(config_entry, version=2, minor_version=3)
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration to configuration version {config_entry.version}.{config_entry.minor_version} successful")

        # update from 2.3 to 2.4 [need to purge all entities of SENEC.Connect]
        if config_entry.minor_version == 3:
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration from v{config_entry.version}.{config_entry.minor_version} to v2.4")
            if config_entry.data is not None and config_entry.data.get(CONF_TYPE, None) == CONF_SYSTYPE_SENECCONNECT:
                _migration_to_2_4_senecconnect(hass, config_entry, logprefix)
            hass.config_entries.async_update_entry(config_entry, version=2, minor_version=4)
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration to configuration version {config_entry.version}.{config_entry.minor_version} successful")

        # update from 2.4 to 2.5 [CLEAN all unique_id's]
        if config_entry.minor_version == 4:
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration from v{config_entry.version}.{config_entry.minor_version} to v2.5")
            _migration_to_2_5_alltypes(hass, config_entry, logprefix)
            hass.config_entries.async_update_entry(config_entry, version=2, minor_version=5)
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration to configuration version {config_entry.version}.{config_entry.minor_version} successful")

        # update to 2.6 [SENEC.Connect: the wallbox_id is now used without the hyphens]
        if config_entry.minor_version == 5:
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration from v{config_entry.version}.{config_entry.minor_version} to v2.6")
            if config_entry.data is not None and config_entry.data.get(CONF_TYPE, None) == CONF_SYSTYPE_SENECCONNECT:
                _migration_to_2_6_senecconnect(hass, config_entry, logprefix)
            hass.config_entries.async_update_entry(config_entry, version=2, minor_version=6)
            _LOGGER.info(f"{logprefix}async_migrate_entry(): Migration to configuration version {config_entry.version}.{config_entry.minor_version} successful")

    return True

async def _migration_to_2_1_senecweb(hass, config_entry, logprefix):
    _LOGGER.info(f"{logprefix}_migration_to_2_1_senecweb(): Migration for WebAPI we must clean the cache file ONCE")
    # we need to remove the cache file so that the next time we will
    # access the webAPI, we will get a fresh copy of the data
    user = config_entry.data.get(CONF_USERNAME, None)
    pwd = config_entry.data.get(CONF_PASSWORD, None)
    if user is not None:
        # we just need the SenecOnline object to DELETE the access_token file...
        web_api = SenecOnline(user=user, pwd=pwd, totp=None, web_session=None,
                              storage_path=Path(hass.config.config_dir).joinpath(STORAGE_DIR),
                              integ_version=f"MIGRATION_v{config_entry.version}.{config_entry.minor_version}_to_v2.1")

        # this will remove the cache file...
        await web_api._write_token_to_storage(token_dict=None)
        _LOGGER.info(f"{logprefix}_migration_to_2_1_senecweb(): Migration cache file cleared for WebAPI")

def _migration_to_2_3_alltypes(hass, config_entry, logprefix):
    registry = entity_registry.async_get(hass)

    # 1'st run - ensure that all 'unique_id' are lower case...
    entities = entity_registry.async_entries_for_config_entry(registry, config_entry.entry_id)
    for a_entity in entities:
        if a_entity.unique_id != a_entity.unique_id.lower():
            new_unique_id = a_entity.unique_id.lower()
            _LOGGER.info(f"{logprefix}_migration_to_2_3_alltypes(): Entity ID: {a_entity.entity_id}, Unique ID: {a_entity.unique_id} updated!")
            for already_existing_entity in entities:
                if already_existing_entity.unique_id == new_unique_id:
                    _LOGGER.info(f"{logprefix}_migration_to_2_3_alltypes(): Entity ID: {a_entity.entity_id}, Unique ID: {new_unique_id} already exists! - Will PURGE previous {already_existing_entity.entity_id}")
                    registry.async_remove(already_existing_entity.entity_id)

            registry.async_update_entity(a_entity.entity_id, new_unique_id=new_unique_id)

    # 2'nd run - add the DOMAIN...
    entities = entity_registry.async_entries_for_config_entry(registry, config_entry.entry_id)
    prefix = f"{DOMAIN.lower()}.".lower()
    for a_entity in entities:
        if not a_entity.unique_id.startswith(prefix):
            new_unique_id = f"{DOMAIN}.{a_entity.unique_id}".lower()
            _LOGGER.debug(f"{logprefix}_migration_to_2_3_alltypes(): Entity ID: {a_entity.entity_id}, Unique ID: {a_entity.unique_id} will be updated!")
            registry.async_update_entity(a_entity.entity_id, new_unique_id=new_unique_id)

def _migration_to_2_4_senecconnect(hass: HomeAssistant, config_entry: ConfigEntry, logprefix: str) -> None:
    _LOGGER.info(f"{logprefix}_migration_to_2_4_senecconnect(): start")
    registry = entity_registry.async_get(hass)
    entities = entity_registry.async_entries_for_config_entry(registry, config_entry.entry_id)
    for a_entity in entities:
        _LOGGER.info(f"{logprefix}_migration_to_2_4_senecconnect(): Entity ID: {a_entity.entity_id}, Unique ID: {a_entity.unique_id} does not contain serial - Will PURGE previous {a_entity.entity_id}")
        registry.async_remove(a_entity.entity_id)

    _LOGGER.info(f"{logprefix}_migration_to_2_4_senecconnect(): done")

def _migration_to_2_5_alltypes(hass, config_entry, logprefix):
    registry = entity_registry.async_get(hass)

    # 1'st run - ensure that all 'unique_id' are lower case...
    entities = entity_registry.async_entries_for_config_entry(registry, config_entry.entry_id)
    slug_title_lc = slugify(config_entry.title).lower()
    title_lc = config_entry.title.lower()
    for a_entity in entities:
        a_platform = a_entity.entity_id.split('.')[0].lower()
        org_a_uuid_base = a_entity.unique_id[len(DOMAIN)+1:]
        updated_unique_id = f"{UUID_PREFIX}{a_platform}.{org_a_uuid_base.replace(title_lc, slug_title_lc)}".lower()
        _LOGGER.info(f"{logprefix}_migration_to_2_5_alltypes(): Entity ID: {a_entity.entity_id}, Unique ID: {a_entity.unique_id} -> {updated_unique_id}")
        registry.async_update_entity(a_entity.entity_id, new_unique_id=updated_unique_id)

def _migration_to_2_6_senecconnect(hass: HomeAssistant, config_entry: ConfigEntry, logprefix: str) -> None:
    """Remove the hyphens from the wallbox_id in the registries and in the stored systems (the entity_id's will not change)."""
    _LOGGER.info(f"{logprefix}_migration_to_2_6_senecconnect(): start")
    def gen_new_id(a_wallbox_id: str) -> str:
        # must be the same as in SenecConnect._handle_json_response
        return slugify(a_wallbox_id.replace("-", "")).lower()

    def own_entities(a_device_id: str) -> list:
        # other integrations can add their entities to our device (e.g. helpers) - we must not touch them
        return [a_entity for a_entity in entity_registry.async_entries_for_device(a_entity_reg, a_device_id, include_disabled_entities=True)
                if a_entity.config_entry_id == config_entry.entry_id]

    a_entity_reg = entity_registry.async_get(hass)
    a_device_reg = device_reg.async_get(hass)

    # only the identifiers of the wallbox devices have three parts: (DOMAIN, system_id, wallbox_id)
    wallbox_devices = {an_id: a_device.id
                       for a_device in async_entries_for_config_entry(a_device_reg, config_entry.entry_id)
                       for an_id in a_device.identifiers if len(an_id) == 3 and an_id[0] == DOMAIN}

    for (_, a_system_id, old_wallbox_id), a_device_id in wallbox_devices.items():
        new_wallbox_id = gen_new_id(old_wallbox_id)
        if new_wallbox_id == old_wallbox_id:
            continue

        # when the device already exists with the new id (created by a development version), then we keep the older one,
        # since this is the one with the history and with all the user settings
        new_identifier = (DOMAIN, a_system_id, new_wallbox_id)
        if new_identifier in wallbox_devices:
            _LOGGER.info(f"{logprefix}_migration_to_2_6_senecconnect(): Device {new_identifier} already exists! - Will PURGE it")
            for a_entity in own_entities(wallbox_devices[new_identifier]):
                a_entity_reg.async_remove(a_entity.entity_id)
            a_device_reg.async_remove_device(wallbox_devices[new_identifier])

        for a_entity in own_entities(a_device_id):
            new_unique_id = a_entity.unique_id.replace(old_wallbox_id, new_wallbox_id)
            _LOGGER.info(f"{logprefix}_migration_to_2_6_senecconnect(): Entity ID: {a_entity.entity_id}, Unique ID: {a_entity.unique_id} -> {new_unique_id}")
            a_entity_reg.async_update_entity(a_entity.entity_id, new_unique_id=new_unique_id)

        a_device_reg.async_update_device(a_device_id, new_identifiers={new_identifier})

    # the stored systems are used, when the API is not available during the startup
    new_systems = {}
    for a_system_id, a_system in (config_entry.data.get(CONF_SENECCONENCT_SYSTEMS, None) or {}).items():
        new_systems[a_system_id] = {**a_system}
        if a_system.get("evse", None):
            new_systems[a_system_id]["evse"] = [gen_new_id(a_wallbox_id) for a_wallbox_id in a_system["evse"]]

    if len(new_systems) > 0:
        hass.config_entries.async_update_entry(config_entry, data={**config_entry.data, CONF_SENECCONENCT_SYSTEMS: new_systems})

    _LOGGER.info(f"{logprefix}_migration_to_2_6_senecconnect(): Migration to configuration version {config_entry.version}.{config_entry.minor_version} successful")


async def async_setup(hass: HomeAssistant, config: dict):
    """Set up the senec component."""
    return True


async def _wait_for_serial(coord) -> bool:
    """Wait up to 100 seconds (20 x 5s) for the device serial to be set."""
    for count in range(20):
        if coord._device_serial is not None:
            return True
        _LOGGER.debug(f"{coord.LOGPREFIX}Waiting for _device_serial to be set [count: {count}]")
        await asyncio.sleep(5)
    return coord._device_serial is not None


async def _check_and_set_senec_sibling(hass: HomeAssistant, coordinator: SenecDataUpdateCoordinator, is_online: bool):
    expected_type = SenecOnline if is_online else SenecLocal
    other_type = SenecLocal if is_online else SenecOnline

    _LOGGER.debug(f"{coordinator.LOGPREFIX}_check_and_set_senec_sibling(): called")
    if not isinstance(coordinator.senec, expected_type):
        _LOGGER.warning(f"{coordinator.LOGPREFIX}_check_and_set_senec_sibling(): called for a NON-{expected_type.__name__} instance")
        return

    for a_other_coord in hass.data[DOMAIN].values():
        if isinstance(a_other_coord, SenecDataUpdateCoordinator) and isinstance(a_other_coord.senec, other_type):
            # Ensure that the found sibling has completed its initialization-phase (we need to compare
            # the serials)
            if not await _wait_for_serial(a_other_coord):
                continue

            if coordinator._device_serial == a_other_coord._device_serial:
                masked_serial = util.mask_string(coordinator._device_serial)
                _LOGGER.info(
                    f"{coordinator.LOGPREFIX}_check_and_set_senec_sibling(): SIBLING: {other_type} Sibling found "
                    f"for this {expected_type.__name__}[{masked_serial}]: {a_other_coord.senec}"
                )

                # Connect both instances symmetrically
                online_inst = coordinator.senec if is_online else a_other_coord.senec
                local_inst = a_other_coord.senec if is_online else coordinator.senec

                online_inst.set_senec_local_instance(local_inst)
                local_inst.set_senec_online_instance(online_inst)
                break


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry):
    """Set up senec from a config entry."""
    the_integration = await async_get_integration(hass, DOMAIN)
    intg_version = the_integration.version if the_integration is not None else "UNKNOWN"
    if DOMAIN not in hass.data:
        _LOGGER.info(STARTUP_MESSAGE % intg_version)
        hass.data.setdefault(DOMAIN, {"manifest_version": intg_version})

    # purge possible devices-check
    asyncio.create_task(check_device_registry(hass, config_entry.entry_id))

    LOGPREFIX: Final = get_log_prefix(config_entry)
    log_scan_interval = timedelta(seconds=config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SENECV2))
    _LOGGER.info(f"{LOGPREFIX}Starting SENEC.Home Integration '{config_entry.data.get(CONF_NAME)}' with interval:{log_scan_interval} - ConfigEntry: {util.mask_map(dict(config_entry.as_dict()))}")

    # check if we have a valid manifest_version
    coordinator = SenecDataUpdateCoordinator(hass, config_entry, intg_version)

    if CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_WEB:
        # we must check, if there is a legacy-token file (that does not contain the _app_master_plant_number in the filename)
        #await coordinator.senec._rename_token_file_if_needed(user=config_entry.data[CONF_USERNAME])
        await coordinator.senec._purge_old_token_files()

        # we need to log in into the SenecApp and authenticate the user via the web-portal
        try:
            await coordinator.senec.authenticate_all()
            _LOGGER.info(f"{LOGPREFIX}authenticate_all() completed -> main data: {util.mask_map(coordinator.senec.get_debug_login_data())}")
        except ReConfigurationRequired:
            _LOGGER.warning(f"{LOGPREFIX}ReConfigurationRequired - we need to re-authenticate the user")
            # we will not do this here, but let the HomeAssistant handle this for us
            # by calling the async_start_reauth() method on the config_entry
            hass.add_job(config_entry.async_start_reauth, hass)

    # for the webAPI integration we want to search ALWAYS for possible existing wallboxes during the
    # initial start of the integration [to automatically enable the Wallbox DEVICE if there is some data]
    if hasattr(coordinator.senec, 'is_integration_startup_phase'):
        coordinator.senec.is_integration_startup_phase = True
    await coordinator.async_refresh()
    if hasattr(coordinator.senec, 'is_integration_startup_phase'):
        coordinator.senec.is_integration_startup_phase = False

    if not coordinator.last_update_success:
        raise ConfigEntryNotReady

    hass.data[DOMAIN][config_entry.entry_id] = coordinator

    config_type_val = config_entry.data.get(CONF_TYPE, CONF_SYSTYPE_SENEC)
    if config_type_val in [CONF_SYSTYPE_SENEC, CONF_SYSTYPE_SENEC_V2]:
        # after the refresh, we should know if the lala.cgi return STATISTIC data
        # or not...
        coordinator._statistics_available = coordinator.senec.grid_total_export is not None
        await coordinator.senec.update_version()

        coordinator._device_type = SYSTYPE_NAME_SENEC
        temp_device_type = coordinator.senec.device_type
        if temp_device_type is None or temp_device_type == "UNKNOWN":
            temp_device_type = SYSTYPE_NAME_SENEC
        coordinator._device_model = f"{temp_device_type} | {coordinator.senec.batt_type}"
        coordinator._device_serial = f"S{coordinator.senec.device_id}"
        coordinator._device_version = coordinator.senec.versions

        # Search the (optional) sibling SenecOnline for this SenecLocal via serialnumber and connect them
        hass.async_create_task(_check_and_set_senec_sibling(hass, coordinator, is_online=False))


    elif config_type_val == CONF_SYSTYPE_INVERTER:
        await coordinator.senec.update_version()
        coordinator._device_type = SYSTYPE_NAME_INVERTER
        coordinator._device_model = f"{coordinator.senec.device_name} Netbios: {coordinator.senec.device_netbiosname}"
        coordinator._device_serial = coordinator.senec.device_serial
        coordinator._device_version = coordinator.senec.device_versions

    elif config_type_val == CONF_SYSTYPE_WEB:
        if coordinator.senec.product_name is None or coordinator.senec.product_name == "UNKNOWN_PROD_NAME":
            await coordinator.app_get_system_details()

        coordinator._device_type = SYSTYPE_NAME_WEBAPI
        coordinator._device_model = f"{coordinator.senec.product_name} | SENEC.Case: {coordinator.senec.senec_num}"
        coordinator._device_serial = coordinator.senec.serial_number
        coordinator._device_version = coordinator.senec.versions

        # we launch the check_for_migration_tasks worker...
        hass.async_create_task(coordinator.check_for_post_migration_tasks(hass))

        # Search the (optional) sibling SenecLocal for this SenecOnline via serial-number and connect them
        hass.async_create_task(_check_and_set_senec_sibling(hass, coordinator, is_online=True))

        # Register Services
        senec_services = SenecService.SenecService(hass, config_entry, coordinator)
        hass.services.async_register(DOMAIN, SERVICE_SET_PEAKSHAVING, senec_services.set_peakshaving)

    elif config_type_val == CONF_SYSTYPE_SENECCONNECT:

        def has_any_evse_data(systems: dict):
            if systems is not None and isinstance(systems, dict):
                for a_system_obj in systems.values():
                    if "evse" in a_system_obj:
                        return True
                return False

        # we can have multiple systems that are still active with the same API-KEY...
        # make sure that the coordinator knows the "live" systems...
        connect_systems = await coordinator.senec.get_all_live_systems()
        if connect_systems and len(connect_systems) > 0:
            has_evse_data = has_any_evse_data(connect_systems)
            coordinator._senec_connect_systems = connect_systems

            # need to check if we should update the config_entry!
            backup_systems = config_entry.data.get(CONF_SENECCONENCT_SYSTEMS, {})
            backup_has_evse_data = has_any_evse_data(backup_systems)

            # we check if the backuped systems are either less - or does not contain all the required
            # data (like the new wallbox info - evse)
            if len(backup_systems) < len(connect_systems) or (has_evse_data != backup_has_evse_data):
                # updating the config_entry!
                _LOGGER.debug(f"{LOGPREFIX}Updating config_entry for {coordinator.senec._logger_key} with new systems: {connect_systems}")
                hass.config_entries.async_update_entry(config_entry,data={**config_entry.data, **{CONF_SENECCONENCT_SYSTEMS: connect_systems}})

        elif CONF_SENECCONENCT_SYSTEMS in config_entry.data and config_entry.data[CONF_SENECCONENCT_SYSTEMS] is not None:
            backuped_systems = config_entry.data[CONF_SENECCONENCT_SYSTEMS]
            if len(backuped_systems) > 0:
                coordinator._senec_connect_systems = backuped_systems
            else:
                raise ConfigEntryNotReady(f"{LOGPREFIX}NO SENEC SYSTEMS FOUND EVEN in BACKUP for {coordinator.senec._logger_key}")
        else:
            raise ConfigEntryNotReady(f"{LOGPREFIX}NO SENEC SYSTEMS FOUND for {coordinator.senec._logger_key}")

    elif config_type_val == CONF_SYSTYPE_OPENAPI:
        coordinator._device_type = SYSTYPE_NAME_OPENAPI
        coordinator._device_model = SYSTYPE_NAME_OPENAPI
        coordinator._device_serial = config_entry.data.get(CONF_HOST, "UNKNOWN_HOST")
        coordinator._device_version = "v1"

    await hass.config_entries.async_forward_entry_setups(config_entry, PLATFORMS)

    _LOGGER.info(f"{LOGPREFIX}async_setup_entry(): integration setup complete for {config_entry.entry_id}")
    return True


@staticmethod
async def check_device_registry(hass: HomeAssistant, config_entry_id:str = None) -> None:
    global DEVICE_REG_CLEANUP_RUNNING
    if not DEVICE_REG_CLEANUP_RUNNING:
        DEVICE_REG_CLEANUP_RUNNING = True
        _LOGGER.debug(f"check_device_registry(): check device registry for outdated {DOMAIN} devices...")
        if hass is not None:
            a_device_reg = device_reg.async_get(hass)
            if a_device_reg is not None:
                key_list_to_be_deleted = []
                all_domain_devices = []
                for a_config_entry in hass.config_entries.async_entries(DOMAIN):
                    all_domain_devices.extend(async_entries_for_config_entry(a_device_reg, a_config_entry.entry_id))
                for a_device_entry in all_domain_devices:
                    #if a_device_entry.config_entries is not None and config_entry_id in a_device_entry.config_entries:
                    #_LOGGER.warning(f"{a_device_entry}")
                    # ok this is an old 'device' entry (that does not include the
                    # serial_number)... This will be deleted in
                    # any case...
                    if not hasattr(a_device_entry, "serial_number") or a_device_entry.serial_number is None:
                        key_list_to_be_deleted.append(a_device_entry.id)

                if len(key_list_to_be_deleted) > 0:
                    key_list_to_be_deleted = list(dict.fromkeys(key_list_to_be_deleted))
                    _LOGGER.info(f"check_device_registry(): NEED TO DELETE old {DOMAIN} DeviceEntries: {key_list_to_be_deleted}")
                    for a_device_entry_id in key_list_to_be_deleted:
                        a_device_reg.async_remove_device(device_id=a_device_entry_id)

        DEVICE_REG_CLEANUP_RUNNING = False


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry):
    """Unload Senec config entry."""
    LOGPREFIX: Final = get_log_prefix(config_entry)
    _LOGGER.debug(f"{LOGPREFIX}async_unload_entry() called for entry: {config_entry.entry_id}")
    unload_ok = await hass.config_entries.async_unload_platforms(config_entry, PLATFORMS)

    if unload_ok:
        if DOMAIN in hass.data and config_entry.entry_id in hass.data[DOMAIN]:
            try:
                the_unload_coordinator = hass.data[DOMAIN][config_entry.entry_id]

                # we must find all other (still present) coordinator's where this
                # SenecLocal (or SenecOnline) is referred as 'self._bridge_to_senec_...'
                is_local = isinstance(the_unload_coordinator.senec, SenecLocal)
                is_online  = isinstance(the_unload_coordinator.senec, SenecOnline)
                if is_local or is_online:
                    for a_other_coord in hass.data[DOMAIN].values():
                        if isinstance(a_other_coord, SenecDataUpdateCoordinator):
                            if is_local and isinstance(a_other_coord.senec, SenecOnline):
                                if the_unload_coordinator._device_serial == a_other_coord._device_serial:
                                    a_other_coord.senec.set_senec_local_instance(None)

                            elif is_online and isinstance(a_other_coord.senec, SenecLocal):
                                if the_unload_coordinator._device_serial == a_other_coord._device_serial:
                                    a_other_coord.senec.set_senec_online_instance(None)

            except BaseException as exception:
                _LOGGER.warning(f"{LOGPREFIX}async_unload_entry() Exception (fatal): {exception}")

            hass.data[DOMAIN].pop(config_entry.entry_id)

        if CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_WEB:
            hass.services.async_remove(DOMAIN, SERVICE_SET_PEAKSHAVING)  # Remove Service on unload

    return unload_ok


async def async_remove_config_entry_device(hass: HomeAssistant, config_entry: ConfigEntry, device_entry: DeviceEntry) -> bool:
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    # Only handle devices belonging to this integration/config entry
    if hasattr(device_entry, "config_entry_id") and config_entry.entry_id != device_entry.config_entry_id:
        return False

    if not any(identifier[0] == DOMAIN for identifier in device_entry.identifiers):
        return False

    # Allow removing dynamic child devices like vehicles/loadpoints.
    return coordinator is not None


# Map platforms to their corresponding search lists
LOCAL_PLATFORM_MAPPING: Final = {
    "binary_sensor": MAIN_BIN_SENSOR_TYPES,
    "button": MAIN_BUTTON_TYPES,
    "number": MAIN_NUMBER_TYPES,
    "select": MAIN_SELECT_TYPES,
    "sensor": MAIN_SENSOR_TYPES,
    "switch": MAIN_SWITCH_TYPES,
}
LOCAL_SECTION_MAPPING: Final = {
    SENEC_SECTION_PV1:      (QUERY_PV1_KEY,     "***** QUERY_PV1-DATA ********"),
    SENEC_SECTION_PM1OBJ1:  (QUERY_PM1OBJ1_KEY, "***** QUERY_PM1OBJ1-DATA ********"),
    SENEC_SECTION_PM1OBJ2:  (QUERY_PM1OBJ2_KEY, "***** QUERY_PM1OBJ2-DATA ********"),
    SENEC_SECTION_WALLBOX:  (QUERY_WALLBOX_KEY, "***** QUERY_WALLBOX-DATA ********"),
    SENEC_SECTION_BMS:      (QUERY_BMS_KEY,     "***** QUERY_BMS-DATA ********"),
    SENEC_SECTION_BMS_CELLS:(QUERY_BMS_CELLS_KEY,"***** QUERY_BMS-CELLS-DATA ********"),
    SENEC_SECTION_FAN_SPEED:(QUERY_FANDATA_KEY, "***** QUERY_FAN-DATA ********"),
    SENEC_SECTION_SOCKETS:  (QUERY_SOCKETS_KEY, "***** QUERY_SOCKET-DATA ********")
}

class SenecDataUpdateCoordinator(DataUpdateCoordinator):
    """Define an object to hold Senec data."""

    def __init__(self, hass: HomeAssistant, config_entry, intg_version: str):
        UPDATE_INTERVAL_IN_SECONDS = config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SENECV2)
        self.LOGPREFIX : Final = get_log_prefix(config_entry)
        self._config_entry_id = config_entry.entry_id
        self._integration_version = intg_version
        self._total_increasing_sensors = []
        self._opt = None

        """Initialize."""
        # Build-In INVERTER
        if CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_INVERTER:
            # host can be changed in the options...
            self._host = config_entry.data[CONF_HOST]
            self.senec = InverterLocal(host=self._host, inv_session=async_get_clientsession(hass), integ_version=self._integration_version)

        # SENEC.Connect-API Version...
        elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_SENECCONNECT:

            # user & pwd can be changed via the options...
            api_key = config_entry.data[CONF_SENECCONENCT_KEY]

            try:
                self.senec = SenecConnect(subscription_key=api_key, web_session=async_get_clientsession(hass))
            except ReConfigurationRequired as exc:
                _LOGGER.warning(f"{self.LOGPREFIX} could not be created: {type(exc).__name__} - {exc}")
                hass.add_job(config_entry.async_start_reauth, hass)

            self._warning_counter = 0
            UPDATE_INTERVAL_IN_SECONDS = max(20, UPDATE_INTERVAL_IN_SECONDS)

        # Local OpenAPI Version...
        elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_OPENAPI:
            self._host = config_entry.data[CONF_HOST]
            self.senec = SenecLocalOpenApi(
                host=self._host,
                web_session=async_get_clientsession(hass, verify_ssl=False),
                token=config_entry.data[CONF_OPENAPI_TOKEN],
            )

        # WEB-API Version...
        elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_WEB:
            self._host = "mein-senec.de"
            config_entry_serial_number = config_entry.data.get(CONF_DEV_SERIAL, None)
            include_wallbox_in_house_consumption = config_entry.data.get(CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION, True)

            # user & pwd can be changed via the options...
            user = config_entry.data[CONF_USERNAME]
            pwd = config_entry.data[CONF_PASSWORD]

            totp = config_entry.data.get(CONF_TOTP_SECRET, None)
            is_totp_already_used = config_entry.data.get(CONF_TOTP_ALREADY_USED, False)

            must_purge_access_token = False
            if totp is not None and not is_totp_already_used:
                # looks like that the TOTP secret is present in the config, but this is the first
                # time that it was detected...
                new_data = {**config_entry.data, CONF_TOTP_ALREADY_USED: True}
                hass.config_entries.async_update_entry(config_entry, data=new_data)
                # BUT TO NO RELOAD HERE IN THIS CASE!!!
                _LOGGER.info(f"{self.LOGPREFIX}TOTP secret configured for the first time - we must purge any existing auth-tokens")
                must_purge_access_token = True

            # defining the default query options for APP & WEB...
            self._opt = {
                # by default, we do not query the Wallbox data for WEB/API -> the SenecLOCAL will turn this on/off
                QUERY_WALLBOX_KEY: False,
                QUERY_SPARE_CAPACITY_KEY: False,
                QUERY_PEAK_SHAVING_KEY: False,
                QUERY_TOTALS_KEY: False,
                QUERY_SYSTEM_DETAILS_KEY: False,
                QUERY_SGREADY_KEY: False,
                CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION: include_wallbox_in_house_consumption
            }

            if hass is not None and config_entry.entry_id is not None and config_entry.title is not None:
                # we do not need to listen to changed to the entity - since the integration will be automatically
                # restarted when an Entity of the integration will be disabled/enabled via the GUI (cool!) - but for
                # now I keep this for debugging why during initial setup of the integration the control 'spare_capacity'
                # will not be added [only 13 Entities - after restart there are 14!]
                # event.async_track_entity_registry_updated_event(hass=hass, entity_ids=sce_id, action=self)

                # this is enough to check the current enabled/disabled status of the 'spare_capacity' control
                registry = entity_registry.async_get(hass)

                if registry is not None:
                    all_webapi_entities = entity_registry.async_entries_for_config_entry(registry, config_entry.entry_id)
                    _LOGGER.debug(f"{self.LOGPREFIX}all entities for config_entry {config_entry.entry_id} [{config_entry.title}] fetched - total number is: {len(all_webapi_entities)}")
                    for a_entity in all_webapi_entities:
                        if a_entity.disabled_by is None:
                            a_uuid = a_entity.unique_id.lower()
                            a_platform = a_uuid.split(".")[0][len(UUID_PREFIX):]
                            _LOGGER.debug(f"{self.LOGPREFIX}`{a_platform}` Entity uuid:'{a_uuid}' is enabled")

                            # check if the entity is a sensor, binary_sensor, switch, number or select
                            if a_platform == "sensor":
                                if not self._opt[QUERY_SYSTEM_DETAILS_KEY]:
                                    if a_uuid.endswith("_system_state") or a_uuid.endswith("_case_temp"):
                                        _LOGGER.info(f"{self.LOGPREFIX}***** QUERY_SYSTEM_DETAILS! ********")
                                        self._opt[QUERY_SYSTEM_DETAILS_KEY] = True

                                # total statistic values [in the web-portal, each total statistic value
                                # would require a separate request]
                                if not self._opt[QUERY_TOTALS_KEY]:
                                    #if a_id.endswith("_total"):
                                    if any(a_uuid.endswith(suffix) for suffix in (
                                            "_consumption_total", "_powergenerated_total",
                                            "_accuimport_total", "_accuexport_total",
                                            "_gridimport_total", "gridexport_total",
                                            "_wallbox_consumption_total")):
                                        _LOGGER.info(f"{self.LOGPREFIX}***** QUERY_TOTALS! ********")
                                        self._opt[QUERY_TOTALS_KEY] = True

                                # Peak Shaving
                                if not self._opt[QUERY_PEAK_SHAVING_KEY]:
                                    if any(a_uuid.endswith(suffix) for suffix in (
                                            "_gridexport_limit", "_peakshaving_mode",
                                            "_peakshaving_capacitylimit", "_peakshaving_enddate")):
                                        _LOGGER.info(f"{self.LOGPREFIX}***** QUERY_PEAK_SHAVING! ********")
                                        self._opt[QUERY_PEAK_SHAVING_KEY] = True

                            elif a_platform == "number":
                                # Spare Capacity
                                if not self._opt[QUERY_SPARE_CAPACITY_KEY]:
                                    if a_uuid.endswith("_spare_capacity"):
                                        _LOGGER.info(f"{self.LOGPREFIX}***** QUERY_SPARE_CAPACITY! ********")
                                        self._opt[QUERY_SPARE_CAPACITY_KEY] = True

                            # brute force for our wallbox stuff
                            if not self._opt[QUERY_WALLBOX_KEY]:
                                if "_wallbox_" in a_uuid:
                                    _LOGGER.info(f"{self.LOGPREFIX}***** QUERY_WALLBOX-DATA ********")
                                    self._opt[QUERY_WALLBOX_KEY] = True

                            # brute force for our sgready stuff
                            if not self._opt[QUERY_SGREADY_KEY]:
                                if "sgready" in a_uuid:
                                    _LOGGER.info(f"{self.LOGPREFIX}***** QUERY_SGREADY_DATA! ********")
                                    self._opt[QUERY_SGREADY_KEY] = True

                            # when we have ALL, we can break the loop
                            if (self._opt[QUERY_PEAK_SHAVING_KEY] and
                                    self._opt[QUERY_SPARE_CAPACITY_KEY] and
                                    self._opt[QUERY_TOTALS_KEY] and
                                    self._opt[QUERY_SYSTEM_DETAILS_KEY] and
                                    self._opt[QUERY_WALLBOX_KEY] and
                                    self._opt[QUERY_SGREADY_KEY]
                            ):
                                _LOGGER.debug(f"{self.LOGPREFIX}All required options are set: {self._opt} - can cancel the checking loop")
                                break

                    # we need to check, if there are any Wallbox entities...
                    # opt[QUERY_WALLBOX_KEY] = True

            # we will not set the master_plant number any longer - we will always use "autodetect" option, since the
            # SenecApp use a master_plant_id while the MeinSenec.de web is using a master_plant_number (and to make
            # things worse, the App just can have one master_plant, while the web can have multiple...
            # once more: "Thanks for Nothing!")
            # SO to get out of this mess, we will store the serial_number in our config entry and use this as our
            # general key - then when we access the web-portal, we will use assigned serial_number to the master_plant_id
            # and then query the web-portal anlagenNummer 0,1,2 ... till we find the one with the matching serial_number
            try:
                self.senec = SenecOnline(user=user, pwd=pwd, totp=totp, web_session=async_get_clientsession(hass),
                                         config_entry_serial_number=config_entry_serial_number,
                                         lang=hass.config.language.lower(),
                                         options=self._opt,
                                         storage_path=Path(hass.config.config_dir).joinpath(STORAGE_DIR),
                                         integ_version=self._integration_version)
            except ReConfigurationRequired as exc:
                _LOGGER.warning(f"{self.LOGPREFIX} could not be created: {type(exc).__name__} - {exc}")
                hass.add_job(config_entry.async_start_reauth, hass)

            if must_purge_access_token:
                _LOGGER.info(f"{self.LOGPREFIX}init(): must_purge_access_token...")
                hass.async_create_task(self.senec._write_token_to_storage(token_dict=None))

            self._warning_counter = 0
            UPDATE_INTERVAL_IN_SECONDS = max(20, UPDATE_INTERVAL_IN_SECONDS)

        # lala.cgi Version...
        else:
            # host can be changed in the options...
            self._host = config_entry.data[CONF_HOST]
            if CONF_USE_HTTPS in config_entry.data:
                self._use_https = config_entry.data[CONF_USE_HTTPS]
            else:
                self._use_https = False

            self._opt = {
                IGNORE_SYSTEM_STATE_KEY: config_entry.data.get(CONF_IGNORE_SYSTEM_STATE, False),
                QUERY_PV1_KEY: False,
                QUERY_PM1OBJ1_KEY: False,
                QUERY_PM1OBJ2_KEY: False,
                QUERY_BMS_KEY: False,
                QUERY_BMS_CELLS_KEY: False,
                QUERY_WALLBOX_KEY: False,
                QUERY_FANDATA_KEY: False,
                QUERY_SOCKETS_KEY: False
            }

            # check if any of the wallbox-sensors is enabled... and only THEN
            # we will include the 'WALLBOX' in our POST to the lala.cgi
            use_defaults = True
            if hass is not None and config_entry.entry_id is not None and config_entry.title is not None:
                registry = entity_registry.async_get(hass)
                if registry is not None:
                    all_local_entities = entity_registry.async_entries_for_config_entry(registry, config_entry.entry_id)
                    if len(all_local_entities) > 0:
                        use_defaults = False
                        _LOGGER.debug(f"{self.LOGPREFIX}all entities for config_entry {config_entry.entry_id} [{config_entry.title}] fetched - total number is: {len(all_local_entities)}")
                        for a_entity in all_local_entities:
                            if a_entity.disabled_by is None:
                                a_uuid = a_entity.unique_id.lower()
                                a_platform = a_uuid.split(".")[0][len(UUID_PREFIX):]
                                _LOGGER.debug(f"{self.LOGPREFIX}`{a_platform}` Entity uuid:'{a_uuid}' is enabled")

                                # check if the entity is a sensor, binary_sensor, switch, number or select
                                if a_platform in LOCAL_PLATFORM_MAPPING:
                                    for a_entity_desc in LOCAL_PLATFORM_MAPPING[a_platform]:
                                        # truncating the stupid possible existing _2, _3 ... _10
                                        # simplest solution, first right trim all digits, then trim the _
                                        if not a_uuid.endswith(("_p1", "_p2", "_p3")):
                                            a_uuid = a_uuid.rstrip("0123456789").rstrip("_")
                                        if a_uuid.endswith(a_entity_desc.key.lower()):
                                            if hasattr(a_entity_desc, "senec_lala_section"):
                                                a_lala_section  = a_entity_desc.senec_lala_section
                                                if a_lala_section in LOCAL_SECTION_MAPPING:
                                                    query_option_key, a_log_msg = LOCAL_SECTION_MAPPING[a_lala_section]
                                                    if not self._opt[query_option_key]:
                                                        self._opt[query_option_key] = True
                                                        _LOGGER.info(f"{self.LOGPREFIX}{a_log_msg}")

                                            _LOGGER.debug(f"{self.LOGPREFIX}-> found a EntityDescription with key: {a_entity_desc.key}")
                                            break

            if use_defaults:
                # if there are no entities yet... we slightly adjust our defaults!
                _LOGGER.info(f"{self.LOGPREFIX}NO entities for config_entry fetched! Using default options")
                self._opt[QUERY_PV1_KEY] = True
                self._opt[QUERY_PM1OBJ1_KEY] = True
                self._opt[QUERY_BMS_KEY] = True

            self.senec = SenecLocal(host=self._host, use_https=self._use_https, lala_session=async_get_clientsession(hass, verify_ssl=False),
                                    lang=hass.config.language.lower(), options=self._opt,
                                    integ_version=self._integration_version)

        self.name = config_entry.title
        self._config_entry = config_entry

        self._device_type = None
        self._device_model = None
        self._device_serial = None
        self._device_version = None
        self._statistics_available = False

        # introduced by SENEC.Connect (but we need to have this available for all Connector types)...
        self._senec_connect_systems = {}

        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=UPDATE_INTERVAL_IN_SECONDS))

    # Callable[[Event], Any]
    def __call__(self, evt: Event) -> bool:
        # just as testing the 'event.async_track_entity_registry_updated_event'
        _LOGGER.info(f"{self.LOGPREFIX}{str(evt)}")
        return True

    async def check_for_post_migration_tasks(self, hass: HomeAssistant):
        _LOGGER.debug(f"{self.LOGPREFIX}check_for_post_migration_tasks() called")
        if CONF_MUST_START_POST_MIGRATION_PROCESS in self._config_entry.data:
            data_reload_required = False
            _LOGGER.info(f"{self.LOGPREFIX}check_for_post_migration_tasks(): 'CONF_MUST_START_POST_MIGRATION_PROCESS' is present WE will perform the actual task in 45sec")
            await asyncio.sleep(45)
            _LOGGER.info(f"{self.LOGPREFIX}check_for_post_migration_tasks(): starting 'post_migration_process' now!")
            if self._config_entry.data[CONF_MUST_START_POST_MIGRATION_PROCESS] is True:
                if self._config_entry.data.get(CONF_TYPE, None) == CONF_SYSTYPE_WEB:
                    _LOGGER.info(f"{self.LOGPREFIX}check_for_post_migration_tasks(): we must: 1) reset the access_token 2) reset all our 'total_increasing_values' sensors")
                    await self._async_trigger_button(trigger_key="delete_cache", payload="true")
                    self.reset_total_increasing_values()
                    data_reload_required = True

            # when the 'CONF_MUST_START_POST_MIGRATION_PROCESS' value is in the config_entry.data, then we must
            # remove it...
            new_data = {**self._config_entry.data}
            new_data.pop(CONF_MUST_START_POST_MIGRATION_PROCESS)
            hass.config_entries.async_update_entry(self._config_entry, data=new_data)
            # BUT TO NO RELOAD HERE IN THIS CASE!!!

            if data_reload_required:
                await asyncio.sleep(5)
                await self.async_refresh()

    async def _async_is2408_or_later(self) -> bool:
        return await self.senec._is_2408_or_higher_async()

    async def _async_update_data(self) -> dict:
        _LOGGER.debug(f"{self.LOGPREFIX}_async_update_data called")
        try:
            await self.senec.update()
            data = self.senec.dict_data();
            _LOGGER.debug(f"{self.LOGPREFIX}_async_update_data(): read: {util.mask_map(data)}")
            return data
        except UpdateFailed as exception:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_update_data(): UpdateFailed: {exception}")
            raise UpdateFailed() from exception
        except BaseException as fatal:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_update_data(): Exception (fatal): {type(fatal).__name__} {fatal}")
            raise UpdateFailed() from fatal

    async def _async_switch_to_state(self, switch_key, state):
        try:
            await self.senec.switch(switch_key, state)
            return self.senec.dict_data()
        except UpdateFailed as exception:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_switch_to_state(): UpdateFailed: {exception}")
            raise UpdateFailed() from exception
        except BaseException as fatal:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_switch_to_state(): Exception (fatal): {type(fatal).__name__} {fatal}")
            raise UpdateFailed() from fatal

    async def _async_switch_array_to_state(self, switch_array_key, array_pos, state):
        try:
            await self.senec.switch_array(switch_array_key, array_pos, state)
            return self.senec.dict_data()
        except UpdateFailed as exception:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_switch_array_to_state(): UpdateFailed: {exception}")
            raise UpdateFailed() from exception
        except BaseException as fatal:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_switch_array_to_state(): Exception (fatal): {type(fatal).__name__} {fatal}")
            raise UpdateFailed() from fatal

    async def _async_set_string_value(self, set_str_key, value: str):
        try:
            await self.senec.set_string_value(set_str_key, value)
            return self.senec.dict_data()
        except UpdateFailed as exception:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_set_string_value(): UpdateFailed: {exception}")
            raise UpdateFailed() from exception
        except BaseException as fatal:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_set_string_value(): Exception (fatal): {type(fatal).__name__} {fatal}")
            raise UpdateFailed() from fatal

    async def _async_trigger_button(self, trigger_key:str, payload: str):
        try:
            await self.senec._trigger_button(trigger_key, payload)
            return self.senec.dict_data()
        except UpdateFailed as exception:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_trigger_button(): UpdateFailed: {exception}")
            raise UpdateFailed() from exception
        except BaseException as fatal:
            _LOGGER.warning(f"{self.LOGPREFIX}_async_trigger_button(): Exception (fatal): {type(fatal).__name__} {fatal}")
            raise UpdateFailed() from fatal

    def add_total_increasing_sensor(self, sensor):
        self._total_increasing_sensors.append(sensor)
        _LOGGER.debug(f"{self.LOGPREFIX}add_total_increasing_sensor(): Added total increasing sensor: {sensor.entity_description.key} to coordinator")

    def reset_total_increasing_values(self):
        for sensor in self._total_increasing_sensors:
            if hasattr(sensor, "_previous_float_value") and sensor._previous_float_value is not None:
                _LOGGER.debug(f"{self.LOGPREFIX}reset_total_increasing_values(): Resetting total increasing value for sensor: {sensor.entity_description.key}")
                sensor._previous_float_value = None
            else:
                _LOGGER.debug(f"{self.LOGPREFIX}reset_total_increasing_values(): No previous float value to reset for sensor: {sensor.entity_description.key}")

class SenecEntity(CustomFriendlyNameEntity):
    """Defines a base Senec entity."""

    _attr_has_entity_name = True

    def __init__(self, entity_type: Platform, coordinator: SenecDataUpdateCoordinator, description: EntityDescription) -> None:
        super().__init__(coordinator)
        self.coordinator = coordinator
        self.entity_description = description
        self._name = coordinator._config_entry.title

        # only used for the entity uuid
        self._uuid_prefix = f"{UUID_PREFIX}{entity_type.value}.{slugify(self._name)}_".lower()

    @property
    def unique_id(self):
        """Return a unique ID to use for this entity."""
        if hasattr(self, "serial") and self.serial is not None:
            if hasattr(self, "wallbox_id") and self.wallbox_id is not None:
                return f"{self._uuid_prefix}{self.serial}_{self.wallbox_id}_{self.entity_description.key}".lower()
            else:
                return f"{self._uuid_prefix}{self.serial}_{self.entity_description.key}".lower()
        else:
            return f"{self._uuid_prefix}{self.entity_description.key}".lower()

    @property
    def device_info(self) -> dict:
        """Return info for device registry."""
        # for Senec.Connect we have multiple senec systems!
        if len(self.coordinator._senec_connect_systems) > 0:
            if hasattr(self, "system_id"):
                system_obj = self.coordinator._senec_connect_systems.get(self.system_id, {})
                if system_obj is not None and len(system_obj) > 0:
                    if hasattr(self, "wallbox_id") and self.wallbox_id is not None:
                        return {
                            "identifiers": {(DOMAIN, self.system_id, self.wallbox_id)},
                            "name": f"Wallbox {self.wallbox_id} @ {system_obj.get("serial_number", "UnknownSerial")}",
                            "manufacturer": MANUFACTURE,
                            "serial_number": f"{self.wallbox_id}"
                        }
                    else:
                        return {
                            "identifiers": {(DOMAIN, self.system_id)},
                            "model": f"{system_obj.get("model", "UnknownModel")}",
                            "manufacturer": f"{system_obj.get("manufacturer", MANUFACTURE)}",
                            "serial_number": f"{system_obj.get("serial_number", "UnknownSerial")}"
                        }

        # Setup Device
        dtype = self.coordinator._device_type
        if dtype is None:
            dtype = self.coordinator._config_entry.data.get(CONF_DEV_TYPE, "UNKNOWN_TYPE")

        dmodel = self.coordinator._device_model
        if dmodel is None:
            dmodel = self.coordinator._config_entry.data.get(CONF_DEV_MODEL, "UNKNOWN_MODEL")

        dserial = self.coordinator._device_serial
        if dserial is None:
            dserial = self.coordinator._config_entry.data.get(CONF_DEV_SERIAL, "UNKNOWN_SERIAL")

        dversion = self.coordinator._device_version
        if dversion is None:
            dversion = self.coordinator._config_entry.data.get(CONF_DEV_VERSION, "UNKNOWN_VERSION")

        device = self._name

        a_wallbox_obj = None
        if self.entity_description is not None:
            lc_key = self.entity_description.key.lower()
            # the entity 'wallbox_allow_intercharge' will for sure cause a ValueError - so we ignore that one for sure!
            if lc_key.startswith("wallbox") and lc_key != "wallbox_allow_intercharge":
                possible_idx_str = self.entity_description.key.lower().split('_')[1]
                try:
                    idx = int(possible_idx_str) - 1
                    a_wallbox_obj = StaticFuncs.app_get_wallbox_obj(self.coordinator.data, idx)
                except ValueError:
                    _LOGGER.debug(f"{self.coordinator.LOGPREFIX}device_info(): No valid wallbox index found for entity with the key: {self.entity_description.key} [had tried to parse '{possible_idx_str}' as wallbox index] - so this is probably not entity that belong to a wallbox device!")

        if a_wallbox_obj is not None:
            #         "id": "1",
            #         "productFamily": None,
            #         "controllerId": "Sxxxxxxxxxxxxxxxxxxxxxxxxxx",
            #         "name": "Wallbox 1",
            #         "prohibitUsage": False,
            #         "isInterchargeAvailable": True,
            #         "isSolarChargingAvailable": True,
            #         "type": "V123",
            return {
                "identifiers": {(DOMAIN, self.coordinator._host, device, a_wallbox_obj.get("id"))},
                "name": f"{a_wallbox_obj.get('name')} @ {dtype}: {device}",
                "model": f"{a_wallbox_obj.get('name')} @ {dmodel}",
                "sw_version": f"{dversion}",
                "manufacturer": MANUFACTURE,
                "serial_number": f"{a_wallbox_obj.get('controllerId')}"
            }
        else:
            # "hw_version": self.coordinator._config_entry.data.get(CONF_DEV_NAME, "UNKNOWN_HW_VERSION"),
            return {
                "identifiers": {(DOMAIN, self.coordinator._host, device)},
                "name": f"{dtype}: {device}",
                "model": f"{dmodel}",
                "sw_version": f"{dversion}",
                "manufacturer": MANUFACTURE,
                "serial_number": f"{dserial}"
            }

    @property
    def available(self):
        """Return True if entity is available."""
        return self.coordinator.last_update_success

    def _friendly_name_internal(self) -> str | None:
        """Return the friendly name.

        If has_entity_name is False, this returns self.name
        If has_entity_name is True, this returns device.name + self.name
        """
        name = self.name
        if name is HA_UNDEFINED:
            name = None

        if not self.has_entity_name or not (device_entry := self.device_entry):
            return name

        device_name = device_entry.name_by_user or device_entry.name
        if name is None and self.use_device_name:
            return device_name

        # check if there is a user specified entity name (overwritten)
        if registry_entry := self.registry_entry:
            if registry_entry.has_entity_name and registry_entry.name is not None:
                name = registry_entry.name

        return name