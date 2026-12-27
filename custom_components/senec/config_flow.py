"""Config flow for senec integration."""
import asyncio
import logging
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlparse, unquote, parse_qs

import pyotp
import probatio
from aiohttp import ClientError
from homeassistant import config_entries, data_entry_flow
from homeassistant.config_entries import ConfigFlowResult, SOURCE_RECONFIGURE, SOURCE_REAUTH
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_SCAN_INTERVAL, CONF_TYPE, CONF_USERNAME, CONF_PASSWORD, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.storage import STORAGE_DIR
from homeassistant.util import slugify
from requests.exceptions import HTTPError, Timeout

from custom_components.senec.pysenec_ha import util, ServiceUnavailableException
from custom_components.senec.pysenec_ha.senec_lala import SenecLocal
from custom_components.senec.pysenec_ha.senec_web import SenecOnline
from custom_components.senec.pysenec_ha.senec_inverter import InverterLocal
from custom_components.senec.pysenec_ha.senec_openapi import SenecLocalOpenApi
from custom_components.senec.pysenec_ha.senec_connect import SenecConnect

from .const import (
    DOMAIN,
    DEFAULT_SYSTEM,
    DEFAULT_HOST,
    DEFAULT_HOST_INVERTER,
    DEFAULT_NAME,
    DEFAULT_NAME_INVERTER,
    DEFAULT_NAME_WEB,
    DEFAULT_NAME_OPENAPI,
    DEFAULT_OPENAPI_DEVICE_NAME,
    DEFAULT_USERNAME,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_SENECV2,
    DEFAULT_SCAN_INTERVAL_SENECV1,
    DEFAULT_SCAN_INTERVAL_WEB,
    DEFAULT_SCAN_INTERVAL_WEB_SENECV4,
    DEFAULT_MIN_SCAN_INTERVAL,
    DEFAULT_MIN_SCAN_INTERVAL_WEB,

    SYSTEM_TYPES,
    SYSTYPE_SENECV1,
    SYSTYPE_SENECV2,
    SYSTYPE_SENECV3,
    SYSTYPE_SENECV4,
    SYSTYPE_LALACGI,
    SYSTYPE_WEBAPI,
    SYSTYPE_INVERTV3,
    SYSTYPE_OPENAPI,

    SYSTYPE_NAME_SENEC,
    SYSTYPE_NAME_INVERTER,
    SYSTYPE_NAME_WEBAPI,
    SYSTYPE_NAME_OPENAPI,

    SETUP_SYS_TYPE,
    SETUP_WEBAPI_TYPE,
    CONF_SENECCONENCT_KEY,
    CONF_SENECCONENCT_SYSTEMS,
    CONF_TOTP_SECRET,
    CONF_TOTP_URL,
    CONF_DEV_TYPE,
    CONF_DEV_TYPE_INT,
    CONF_USE_HTTPS,
    CONF_SUPPORT_BDC,
    CONF_DEV_MODEL,
    CONF_DEV_SERIAL,
    CONF_DEV_VERSION,
    CONF_SYSTYPE_SENEC,
    CONF_SYSTYPE_INVERTER,
    CONF_SYSTYPE_WEB,
    CONF_SYSTYPE_SENECCONNECT,
    CONF_SYSTYPE_OPENAPI,
    CONF_OPENAPI_TOKEN,
    CONF_IGNORE_SYSTEM_STATE,
    CONFIG_VERSION,
    CONFIG_MINOR_VERSION,
    CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION,
    CONF_OPENAPI_DEVICE_NAME,
    V4_WEBAPI_TYPES,
    V3_INGRATION_TYPES,
    V2_INGRATION_TYPES,
    WEBAPI_PUBLIC,
    WEBAPI_PRIVATE,
    DEFAULT_WEBTYPE
)

_LOGGER = logging.getLogger(__name__)


@callback
def senec_host_entries(hass: HomeAssistant):
    """Return the hosts already configured."""
    conf_hosts = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        a_type = entry.data.get(CONF_TYPE, None)
        if CONF_SYSTYPE_WEB == a_type:
            conf_hosts.append(f"{entry.data.get(CONF_USERNAME, "UNKNOWN-USER")}_{entry.data.get(CONF_DEV_SERIAL, "UNKNOWN-SERIAL")}".lower())
        elif CONF_SYSTYPE_OPENAPI == a_type:
            continue
        else:
            conf_hosts.append(entry.data.get(CONF_HOST, "UNKNOWN-HOST").lower())
    return conf_hosts


@staticmethod
def get_configured_web_system_serials(hass: HomeAssistant):
    lc_serials = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        a_type = entry.data.get(CONF_TYPE, None)
        if CONF_SYSTYPE_WEB == a_type:
            lc_serials.append(entry.data.get(CONF_DEV_SERIAL, "UNKNOWN-SERIAL").lower())

    if len(lc_serials) > 0:
        return lc_serials
    else:
        return None


@staticmethod
def host_in_configuration_exists(hass: HomeAssistant, host: str) -> bool:
    """Return True if host exists in configuration."""
    if host.lower() in senec_host_entries(hass):
        return True
    return False


@callback
def senec_title_entries(hass: HomeAssistant):
    """Return the hosts already configured."""
    conf_titles = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        conf_titles.append(slugify(entry.title))
    return conf_titles


@staticmethod
def title_in_configuration_exists(hass: HomeAssistant, a_title: str) -> bool:
    """Return True if name exists in configuration."""
    if slugify(a_title) in senec_title_entries(hass):
        return True
    return False


class SenecConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for senec."""
    VERSION = CONFIG_VERSION
    MINOR_VERSION = CONFIG_MINOR_VERSION

    def __init__(self):
        self._default_name = None
        self._default_interval = None
        # local/inverter defaults
        self._default_host = None
        self._default_ignore_system_state = False
        self._default_openapi_token = None
        self._default_openapi_device_name = None
        # web-api defaults
        self._default_user = None
        self._default_pwd = None
        self._default_totp = None
        self._default_include_wallbox_in_house_consumption = True
        self._default_serial = None
        # SENEC.connect
        self._default_senecconnectkey = ""

        """Initialize."""
        self._errors = {}
        self._selected_system = None
        self._selected_webapi_type = None

        self._use_https = False
        self._device_type_internal = ""
        self._support_bdc = False

        self._device_type = ""
        self._device_model = ""
        self._device_serial = ""
        self._device_version = ""
        self._stats_available = False
        self._openapi_token = None
        self._openapi_status = None
        self._openapi_entry_data = None

        # just a container to transport the user-input data to the next step...
        self._xdata = None
        self._xname = None

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry_data = self._get_reconfigure_entry().data
        self._selected_system = entry_data.get(CONF_TYPE, None)
        if self._selected_system is None:
            _LOGGER.error(f"Reconfigure called without system type, this should not happen!")
            return self.async_abort(reason="reconfigure_error")

        if self._selected_system in [CONF_SYSTYPE_INVERTER, CONF_SYSTYPE_SENEC]:
            self._default_name      = entry_data[CONF_NAME]
            self._default_interval  = entry_data[CONF_SCAN_INTERVAL]
            self._default_host      = entry_data[CONF_HOST]
            self._default_ignore_system_state = entry_data.get(CONF_IGNORE_SYSTEM_STATE, False)
            return await self.async_step_localsystem()

        elif self._selected_system == CONF_SYSTYPE_OPENAPI:
            self._default_name = entry_data[CONF_NAME]
            self._default_interval = entry_data[CONF_SCAN_INTERVAL]
            self._default_host = entry_data[CONF_HOST]
            self._default_openapi_token = entry_data.get(CONF_OPENAPI_TOKEN, None)
            self._default_openapi_device_name = entry_data.get(CONF_OPENAPI_DEVICE_NAME, None)
            return await self.async_step_openapisetup()

        elif self._selected_system == CONF_SYSTYPE_WEB:
            self._default_name      = entry_data[CONF_NAME]
            self._default_interval  = entry_data[CONF_SCAN_INTERVAL]
            self._default_user      = entry_data[CONF_USERNAME]
            self._default_pwd       = entry_data[CONF_PASSWORD]
            self._default_totp      = entry_data.get(CONF_TOTP_URL, entry_data.get(CONF_TOTP_SECRET, "")) # TOTP can be empty!!!
            self._default_include_wallbox_in_house_consumption = entry_data.get(CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION, True)
            if CONF_DEV_SERIAL in entry_data:
                self._default_serial= entry_data[CONF_DEV_SERIAL]
            else:
                _LOGGER.warning(f"Your entry_data does not contain a serial number - reinstall the integration {entry_data}")
                self._default_serial = None

            # fallback init, if 'CONF_TOTP_URL' or 'CONF_TOTP_SECRET' might be contained in 'entry_data'
            # but have assigned 'None'
            if self._default_totp is None:
                self._default_totp = ""

            return await self.async_step_webprivatesetup()

        elif self._selected_system == CONF_SYSTYPE_SENECCONNECT:
            self._default_name      = entry_data[CONF_NAME]
            self._default_interval  = entry_data[CONF_SCAN_INTERVAL]
            self._default_senecconnectkey = entry_data[CONF_SENECCONENCT_KEY]

            return await self.async_step_webpublicsetup()

        return self.async_abort(reason="reconfigure_error")

    async def _test_connection_senec_local(self, host, use_https):
        """Check if we can connect to the Senec device."""
        self._errors = {}
        try:
            senec_client = SenecLocal(host=host, use_https=use_https,
                                      lala_session=async_create_clientsession(self.hass, verify_ssl=False),
                                      do_rethow_aiohttp_client_errors=True)
            await senec_client.update_version()
            await senec_client.update()
            self._use_https = use_https
            self._device_type_internal = senec_client.device_type_internal

            # these values will also read with every restart...
            self._device_type = SYSTYPE_NAME_SENEC
            self._device_model = f"{senec_client.device_type} | {senec_client.batt_type}"
            self._device_serial = f"S{senec_client.device_id}"
            self._device_version = senec_client.versions
            self._stats_available = senec_client.grid_total_export is not None

            _LOGGER.info(f"Successfully connect to SENEC.Home (using https? {use_https}) at {host}")
            return True
        except (OSError, HTTPError, Timeout, ClientError, ServiceUnavailableException):
            # _LOGGER.exception(f"Please Report @ https://github.com/marq24/ha-senec-v3/issues:")
            self._errors[CONF_HOST] = "cannot_connect"
            _LOGGER.warning(f"Could not connect to SENEC.Home (using https? {use_https}) at {host}, check host ip address")
        return False

    async def _test_connection_inverter(self, host):
        """Check if we can connect to the Senec device."""
        self._errors = {}
        try:
            inverter_client = InverterLocal(host=host, inv_session=async_create_clientsession(self.hass))
            await inverter_client.update_version()
            self._support_bdc = inverter_client.has_bdc

            # these values will also read with every restart...
            self._device_type = SYSTYPE_NAME_INVERTER
            self._device_model = f"{inverter_client.device_name} Netbios: {inverter_client.device_netbiosname}"
            self._device_serial = inverter_client.device_serial
            self._device_version = inverter_client.device_versions

            _LOGGER.info(f"Successfully connect to build-in Inverter device at {host}")
            return True
        except (OSError, HTTPError, Timeout, ClientError, ServiceUnavailableException):
            self._errors[CONF_HOST] = "cannot_connect"
            _LOGGER.warning(f"Could not connect to build-in Inverter device at {host}, check host ip address")
        return False

    async def _test_connection_senec_online(self, user: str, pwd: str, totp_secret: str, serial_number: str, already_configured_lc_serials: list = None):
        """Check if we can connect to the Senec WEB."""
        self._errors = {}
        web_session = async_create_clientsession(self.hass, auto_cleanup=False)
        try:
            senec_online = SenecOnline(user=user, pwd=pwd, totp=totp_secret, web_session=web_session,
                                       config_entry_serial_number=serial_number,
                                       storage_path=Path(self.hass.config.config_dir).joinpath(STORAGE_DIR))

            if serial_number is None or str(serial_number).lower() == "none":
                systems, already_in_use_systems = await senec_online.get_all_systems(already_configured_lc_serials)
                if len(systems) == 0:
                    if senec_online._app_is_authenticated:
                        if len(already_in_use_systems) > 0:
                            self._errors[CONF_SYSTYPE_WEB] = "no_new_systems_found"
                            _LOGGER.warning(f"We could not find ANY NEW SENEC.System - already configured: {already_in_use_systems}")
                        else:
                            self._errors[CONF_SYSTYPE_WEB] = "no_systems_found"
                            _LOGGER.warning(f"We could not find ANY SENEC.System (is there one available in the SENC.App?")
                    else:
                        self._errors[CONF_USERNAME] = "login_failed"
                        _LOGGER.warning(f"Could not connect to mein-senec.de with '{user}', check credentials")
                    return False

                elif len(systems) == 1:
                    # cool looks like the user have just a single system available in the SenecApp, so we use
                    # this serial_number...
                    serial_number = next(iter(systems))
                    senec_online.init_config_entry_serial_number(serial_number)
                    _LOGGER.info(f"We found a single SENEC.System with the serial number: '{util.mask_string(serial_number)}'")
                else:
                    # the user must select the system we want/should use...
                    _LOGGER.debug(f"We found a multiple SENEC.Systems - User must select one...")
                    return systems

            # we check, if the serial is already configured... [when 'len(systems) == 1']
            if self.source != SOURCE_RECONFIGURE:
                if host_in_configuration_exists(self.hass, f"{user}_{serial_number}"):
                    _LOGGER.warning(f"The SENEC.System with the serial number: '{util.mask_string(serial_number)}' is already configured")
                    raise data_entry_flow.AbortFlow("already_configured")

            await senec_online.app_authenticate()
            if senec_online._app_is_authenticated:

                # well - we need the system details... *sigh*
                await senec_online.app_get_system_details()

                # collecting other properties...
                if senec_online.product_name is None:
                    prod_name = "UNKNOWN_PROD_NAME"
                else:
                    prod_name = senec_online.product_name

                if senec_online.senec_num is None:
                    senec_num = "UNKNOWN_SENEC_NUM"
                else:
                    senec_num = senec_online.senec_num

                if senec_online.serial_number is None:
                    serial_num = "UNKNOWN_SERIAL_NUM"
                else:
                    serial_num = senec_online.serial_number

                # these values will also read with every restart...
                self._device_type = SYSTYPE_NAME_WEBAPI
                self._device_model = f"{prod_name} | SENEC.Num: {senec_num}"
                self._device_serial = serial_num
                self._device_version = senec_online.versions

                loc_device_info = {
                    "device_type": self._device_type,
                    "device_model": self._device_model,
                    "device_serial": self._device_serial,
                    "device_version": self._device_version
                }
                _LOGGER.info(f"Successfully connect to mein-senec.de and APP-API with '{user}' -> {loc_device_info}")
                return True
            else:
                self._errors[CONF_USERNAME] = "login_failed"
                _LOGGER.warning(f"Could not connect to mein-senec.de with '{user}', check credentials (! _is_authenticated)")
        except (OSError, HTTPError, Timeout, ClientError, ServiceUnavailableException):
            self._errors[CONF_USERNAME] = "login_failed"
            _LOGGER.warning(f"Could not connect to mein-senec.de with '{user}', check credentials (exception)")
        finally:
            web_session.detach()
        return False

    async def _test_connection_senec_connect(self, sub_key:str):
        """Check if we can connect to the Senec WEB."""
        self._errors = {}
        web_session = async_create_clientsession(self.hass, auto_cleanup=False)
        try:
            senec_connect = SenecConnect(subscription_key=sub_key, web_session=web_session)
            system_dict = await senec_connect.get_all_live_systems()
            if system_dict is None or len(system_dict) == 0:
                return False, None
            else:
                return True, system_dict

        except (OSError, HTTPError, Timeout, ClientError, ServiceUnavailableException):
            self._errors[CONF_SENECCONENCT_KEY] = "key_failed"
            _LOGGER.warning(f"Could not connect to SENEC.Connect API with provided key: '{senec_connect._logger_key}', check credentials (exception)")
        finally:
            web_session.detach()
        return False, None

    async def _test_connection_senec_openapi(self, host: str, token: str) -> bool:
        """Check whether an OpenAPI token has been approved."""
        client = SenecLocalOpenApi(
            host=host,
            web_session=async_create_clientsession(self.hass, verify_ssl=False),
            token=token,
        )
        try:
            await client.battery()
            self._openapi_status = client.last_status
            return True
        except ServiceUnavailableException:
            self._openapi_status = client.last_status
            if client.last_status == 511:
                self._errors["base"] = "openapi_approval_pending"
            elif client.last_status == 401:
                self._errors["base"] = "invalid_auth"
            else:
                self._errors["base"] = "cannot_connect"
            return False

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        self._errors = {}
        if user_input is not None:
            self._selected_system = user_input[SETUP_SYS_TYPE]

            # the V4/P4/E4 systems support local: NONE | web: SENEC.Connect API, none-public API
            if self._selected_system == SYSTYPE_SENECV4:
                return await self.async_step_senecv4()

            # the V1/V2 systems support local: lala.cgi | web: none-public API
            elif self._selected_system == SYSTYPE_SENECV1 or self._selected_system == SYSTYPE_SENECV2:
                return await self.async_step_senecv2()

            # the V3 systems support local: lala.cgi, openAPI, inverter | web: none-public API
            else: # self._selected_system == SYSTYPE_SENECV3:
                return await self.async_step_senecv3()

        else:
            user_input = {
                SETUP_SYS_TYPE: DEFAULT_SYSTEM
            }

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema({
                    probatio.Required(SETUP_SYS_TYPE):
                        selector.SelectSelector(selector.SelectSelectorConfig(
                            options=SYSTEM_TYPES,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                            translation_key=SETUP_SYS_TYPE))
                }),
                {SETUP_SYS_TYPE: user_input[SETUP_SYS_TYPE]},
            ),
            description_placeholders={
                "repo": "https://github.com/marq24/ha-senec-v3",
            },
            last_step=False,
            errors=self._errors,
        )
    # V1/V2 options
    async def async_step_senecv2(self, user_input=None):
        self._errors = {}
        if user_input is not None:
            selected_type = user_input[SETUP_SYS_TYPE]

            if selected_type == SYSTYPE_WEBAPI:
                return await self.async_step_webprivatesetup()
            else: #if selected_type == SYSTYPE_LALACGI:
                return await self.async_step_localsystem()
        else:
            user_input = {
                SETUP_SYS_TYPE: SYSTYPE_LALACGI
            }

        return self.async_show_form(
            step_id="senecv2",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema({
                    probatio.Required(SETUP_SYS_TYPE):
                        selector.SelectSelector(selector.SelectSelectorConfig(
                            options=V2_INGRATION_TYPES,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                            translation_key=SETUP_SYS_TYPE))
                }),
                {SETUP_SYS_TYPE: user_input[SETUP_SYS_TYPE]},
            ),
            description_placeholders={
                "repo": "https://github.com/marq24/ha-senec-v3",
            },
            last_step=False,
            errors=self._errors,
        )

    # V3 options
    async def async_step_senecv3(self, user_input=None):
        self._errors = {}
        if user_input is not None:
            self._selected_system = user_input[SETUP_SYS_TYPE]

            if self._selected_system == SYSTYPE_WEBAPI:
                return await self.async_step_webprivatesetup()

            elif self._selected_system == SYSTYPE_OPENAPI:
                return await self.async_step_openapisetup()

            else: #if self._selected_system in [SYSTYPE_LALACGI, SYSTYPE_INVERTV3]:
                return await self.async_step_localsystem()

        else:
            user_input = {
                SETUP_SYS_TYPE: SYSTYPE_LALACGI
            }

        return self.async_show_form(
            step_id="senecv3",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema({
                    probatio.Required(SETUP_SYS_TYPE):
                        selector.SelectSelector(selector.SelectSelectorConfig(
                            options=V3_INGRATION_TYPES,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                            translation_key=SETUP_SYS_TYPE))
                }),
                {SETUP_SYS_TYPE: user_input[SETUP_SYS_TYPE]},
            ),
            description_placeholders={
                "repo": "https://github.com/marq24/ha-senec-v3",
            },
            last_step=False,
            errors=self._errors,
        )

    # V3/P4/E4 HANDLING (support for different WEB-API types...)
    async def async_step_senecv4(self, user_input=None):
        self._errors = {}
        if user_input is not None:
            self._selected_webapi_type = user_input[SETUP_WEBAPI_TYPE]

            # SenecV4 - WebONLY Option...
            if self._selected_webapi_type == WEBAPI_PUBLIC:
                return await self.async_step_webpublicsetup()
            # Inverter option...
            elif self._selected_webapi_type == WEBAPI_PRIVATE:
                return await self.async_step_webprivatesetup()
        else:
            user_input = {
                SETUP_WEBAPI_TYPE: DEFAULT_WEBTYPE
            }

        return self.async_show_form(
            step_id="senecv4",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema({
                    probatio.Required(SETUP_WEBAPI_TYPE):
                        selector.SelectSelector(selector.SelectSelectorConfig(
                            options=V4_WEBAPI_TYPES,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                            translation_key=SETUP_WEBAPI_TYPE))
                }),
                {SETUP_WEBAPI_TYPE: user_input[SETUP_WEBAPI_TYPE]},
            ),
            description_placeholders={
                "repo": "https://github.com/marq24/ha-senec-v3",
            },
            last_step=False,
            errors=self._errors,
        )

    async def async_step_localsystem(self, user_input=None):
        """Step when user initializes a integration."""
        self._errors = {}
        if user_input is not None:
            # set some defaults in case we need to return to the form
            name_entry = user_input[CONF_NAME]
            host_entry = user_input[CONF_HOST].lower()
            # make sure we just handle host/ip's - removing http/https
            if host_entry.startswith("http://"):
                host_entry = host_entry.replace("http://", "")
            if host_entry.startswith('https://'):
                host_entry = host_entry.replace("https://", "")

            # removing for the morons also any trailing /...
            while host_entry.endswith("/"):
                host_entry = host_entry[:-1]

            # check if the input is some sort of valid...
            if self.source == SOURCE_RECONFIGURE:
                self._abort_if_unique_id_configured()
            else:
                if host_in_configuration_exists(self.hass, host_entry):
                    self._errors[CONF_HOST] = "already_configured"
                    raise data_entry_flow.AbortFlow("already_configured")

                if title_in_configuration_exists(self.hass, name_entry):
                    self._errors[CONF_NAME] = "already_configured"
                    raise data_entry_flow.AbortFlow("already_configured")

            # Build-In Inverter stuff
            if self._selected_system in [SYSTYPE_INVERTV3, CONF_SYSTYPE_INVERTER]:
                if await self._test_connection_inverter(host_entry):
                    inv_data = {
                        CONF_TYPE: CONF_SYSTYPE_INVERTER,
                        CONF_NAME: name_entry,
                        CONF_HOST: host_entry,
                        CONF_USE_HTTPS: False,
                        CONF_SCAN_INTERVAL: max(user_input[CONF_SCAN_INTERVAL], DEFAULT_MIN_SCAN_INTERVAL),
                        CONF_DEV_TYPE: self._device_type,
                        CONF_SUPPORT_BDC: self._support_bdc,
                        CONF_DEV_MODEL: self._device_model,
                        CONF_DEV_SERIAL: self._device_serial,
                        CONF_DEV_VERSION: self._device_version
                    }
                    if self.source == SOURCE_RECONFIGURE:
                        return self.async_update_reload_and_abort(entry=self._get_reconfigure_entry(), data=inv_data, reason="reconfigure_successful")
                    elif self.source == SOURCE_REAUTH:
                        return self.async_update_reload_and_abort(entry=self._get_reconfigure_entry(), data=inv_data, reason="reauth_successful")
                    else:
                        # initial setup...
                        return self.async_create_entry(title=name_entry, data=inv_data)
                else:
                    _LOGGER.warning(f"Could not connect to build-in Inverter device at {host_entry}, check host ip address")

            # SENEC.Home stuff
            else:
                start_check_with_https = True
                if self._selected_system == SYSTYPE_SENECV1:
                    start_check_with_https = False

                if (await self._test_connection_senec_local(host_entry, start_check_with_https) or
                        await self._test_connection_senec_local(host_entry, not start_check_with_https)):
                    local_data = {
                        CONF_TYPE: CONF_SYSTYPE_SENEC,
                        CONF_NAME: name_entry,
                        CONF_HOST: host_entry,
                        CONF_SCAN_INTERVAL: max(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_MIN_SCAN_INTERVAL), DEFAULT_MIN_SCAN_INTERVAL),
                        CONF_IGNORE_SYSTEM_STATE: user_input.get(CONF_IGNORE_SYSTEM_STATE, False),
                        CONF_USE_HTTPS: self._use_https,
                        CONF_DEV_TYPE_INT: self._device_type_internal,
                        CONF_DEV_TYPE: self._device_type,
                        CONF_DEV_MODEL: self._device_model,
                        CONF_DEV_SERIAL: self._device_serial,
                        CONF_DEV_VERSION: self._device_version
                    }
                    if self.source == SOURCE_RECONFIGURE:
                        return self.async_update_reload_and_abort(entry=self._get_reconfigure_entry(), data=local_data, reason="reconfigure_successful")
                    elif self.source == SOURCE_REAUTH:
                        return self.async_update_reload_and_abort(entry=self._get_reconfigure_entry(), data=local_data, reason="reauth_successful")
                    else:
                        # show a warning, when 'start_check_with_https' was True, but now the
                        # url-check just found 'self._use_https' = False
                        show_http_only_warning = start_check_with_https and not self._use_https

                        if show_http_only_warning or not self._stats_available:
                            self._xdata = local_data
                            self._xname = name_entry

                            if not self._use_https:
                                _LOGGER.warning(f"Still using HTTP - make sure update interval is set to at least 5 minutes or higher!")
                                self._xdata[CONF_SCAN_INTERVAL] = max(self._xdata[CONF_SCAN_INTERVAL], 5 * DEFAULT_SCAN_INTERVAL_SENECV2)
                                return self.async_show_form(
                                    step_id="optional_http_info",
                                    last_step=False,
                                    errors=self._errors
                                )
                            else:
                                # we have to show the user, that he should add also WEB-API
                                _LOGGER.warning(f"Need WEB-API for full data...")
                                return self.async_show_form(
                                    step_id="optional_websetup_required_info",
                                    description_placeholders={
                                        "repo": "https://github.com/marq24/ha-senec-v3",
                                    },
                                    last_step=False,
                                    errors=self._errors
                                )
                        else:
                            return self.async_create_entry(title=name_entry, data=local_data)

                else:
                    _LOGGER.warning(f"Could not connect to via http or https to SENEC.Home at {host_entry}, check host ip address")

        else:
            user_input = {
                CONF_IGNORE_SYSTEM_STATE: self._default_ignore_system_state
            }

            if all(x is not None for x in [self._default_name, self._default_host]):
                user_input[CONF_NAME] = self._default_name
                user_input[CONF_HOST] = self._default_host
            else:
                if self._selected_system == SYSTYPE_INVERTV3:
                    user_input[CONF_NAME] = DEFAULT_NAME_INVERTER
                    user_input[CONF_HOST] = DEFAULT_HOST_INVERTER
                else:
                    user_input[CONF_NAME] = DEFAULT_NAME
                    user_input[CONF_HOST] = DEFAULT_HOST

            if self._default_interval is not None:
                user_input[CONF_SCAN_INTERVAL] = self._default_interval
            else:
                if self._selected_system == SYSTYPE_SENECV1:
                    user_input[CONF_SCAN_INTERVAL] = DEFAULT_SCAN_INTERVAL_SENECV1
                elif self._selected_system == SYSTYPE_SENECV2:
                    user_input[CONF_SCAN_INTERVAL] = DEFAULT_SCAN_INTERVAL_SENECV2
                else:
                    user_input[CONF_SCAN_INTERVAL] = DEFAULT_SCAN_INTERVAL

            if self._selected_system in [SYSTYPE_LALACGI, SYSTYPE_SENECV3, SYSTYPE_SENECV2, SYSTYPE_SENECV1, CONF_SYSTYPE_SENEC]:
                a_schema = probatio.Schema({
                    probatio.Required(CONF_NAME):
                        selector.TextSelector(),
                    probatio.Required(CONF_HOST):
                        selector.TextSelector(),
                    probatio.Required(CONF_SCAN_INTERVAL):
                        selector.NumberSelector(selector.NumberSelectorConfig(
                            step=1,
                            min=DEFAULT_MIN_SCAN_INTERVAL,
                            unit_of_measurement=UnitOfTime.SECONDS,
                            mode=selector.NumberSelectorMode.BOX)),
                    probatio.Required(CONF_IGNORE_SYSTEM_STATE):
                        selector.BooleanSelector(),
                })
            else:
                a_schema = probatio.Schema({
                    probatio.Required(CONF_NAME):
                        selector.TextSelector(),
                    probatio.Required(CONF_HOST):
                        selector.TextSelector(),
                    probatio.Required(CONF_SCAN_INTERVAL):
                        selector.NumberSelector(selector.NumberSelectorConfig(
                            step=1,
                            min=DEFAULT_MIN_SCAN_INTERVAL,
                            unit_of_measurement=UnitOfTime.SECONDS,
                            mode=selector.NumberSelectorMode.BOX)),
                })

            a_schema = self.add_suggested_values_to_schema(a_schema, user_input)
            return self.async_show_form(step_id="localsystem", data_schema=a_schema, description_placeholders={"repo": "https://github.com/marq24/ha-senec-v3"}, last_step=True, errors=self._errors)

    async def async_step_webpublicsetup(self, user_input=None):
        self._errors = {}
        if user_input is not None:
            name_entry = user_input[CONF_NAME]
            success, system_dict = await self._test_connection_senec_connect(user_input[CONF_SENECCONENCT_KEY].strip())
            if not success:
                self._errors["base"] = "no_systems_found"
                # we will show the form again...
            else:
                local_data = {
                    CONF_TYPE: CONF_SYSTYPE_SENECCONNECT,
                    CONF_NAME: name_entry,
                    CONF_SENECCONENCT_KEY: user_input[CONF_SENECCONENCT_KEY],
                    CONF_SCAN_INTERVAL: max(user_input[CONF_SCAN_INTERVAL], 20),
                    CONF_SENECCONENCT_SYSTEMS: system_dict,
                }

                # finally storing/updating the config entry...
                if self.source == SOURCE_RECONFIGURE:
                    return self.async_update_reload_and_abort(entry=self._get_reconfigure_entry(), data=local_data, reason="reconfigure_successful")
                else:
                    return self.async_create_entry(title=name_entry, data=local_data)

        else:
            user_input = {
                CONF_NAME: self._default_name,
                CONF_SENECCONENCT_KEY: self._default_senecconnectkey
            }

            if self._default_name is not None:
                user_input[CONF_NAME] = self._default_name
            else:
                user_input[CONF_NAME] = "SENEC.Connect"

            if self._default_interval is not None:
                user_input[CONF_SCAN_INTERVAL] = self._default_interval
            else:
                # A SENEC.Data 45000 subscription means you have an access limit of 45000 requests per month.
                # For this reason, your interval should be longer than 60 seconds (since: 60 requests per hour = 1440
                # requests per day = 43200 requests over 30 days).
                user_input[CONF_SCAN_INTERVAL] = DEFAULT_SCAN_INTERVAL_WEB_SENECV4

        # we just need the api-key from the user...
        a_schema = self.add_suggested_values_to_schema(
            probatio.Schema({
                probatio.Required(CONF_NAME):
                    selector.TextSelector(),
                probatio.Required(CONF_SENECCONENCT_KEY):
                    selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
                probatio.Required(CONF_SCAN_INTERVAL):
                    selector.NumberSelector(selector.NumberSelectorConfig(
                        step=1,
                        min=20,
                        unit_of_measurement=UnitOfTime.SECONDS,
                        mode=selector.NumberSelectorMode.BOX)),
            }),
            user_input,
        )
        return self.async_show_form(step_id="webpublicsetup",
                                    data_schema=a_schema,
                                    description_placeholders={"repo": "https://github.com/marq24/ha-senec-v3"},
                                    last_step=True,
                                    errors=self._errors)

    async def async_step_webprivatesetup(self, user_input=None):
        key_creden = "credentials"
        key_expert = "expert"

        self._errors = {}
        if user_input is not None:
            name_entry = user_input[CONF_NAME]
            scan_entry = max(user_input[CONF_SCAN_INTERVAL], DEFAULT_MIN_SCAN_INTERVAL_WEB)
            credentials = user_input.get(key_creden) or {}
            expert = user_input.get(key_expert) or {}
            user_entry = credentials.get(CONF_USERNAME, self._default_user or DEFAULT_USERNAME)
            pwd_entry = credentials.get(CONF_PASSWORD, self._default_pwd or "")
            totp_entry = credentials.get(CONF_TOTP_SECRET, self._default_totp or "")
            totp_url_entry = None
            include_wallbox_in_house_consumption = expert.get(
                CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION,
                self._default_include_wallbox_in_house_consumption,
            )

            if totp_entry is not None:
                if len(totp_entry) == 0:
                    totp_entry = None
                else:
                    # check, if the user has pasted a TOTP-Secret URL
                    if totp_entry.startswith("otpauth://"):
                        totp_url_entry = totp_entry
                        parsed_uri = urlparse(unquote(totp_entry))
                        pq = parse_qs(parsed_uri.query)
                        issuer = pq.get('issuer', [""])[0]
                        if issuer.lower() == "senec":
                            totp_entry = pq.get('secret', [None])[0]
                        else:
                            totp_entry = None
                            self._errors[CONF_TOTP_SECRET] = "invalid_totp_secret"

                #validate, if the 'totp_entry' can be processed by the lib
                if totp_entry is not None:
                    # make sure that the provided secret will not contain any spaces...
                    totp_entry = totp_entry.replace(' ', '')
                    try:
                        totp_test = pyotp.TOTP(totp_entry)
                        check_otp = totp_test.now()
                        if len(check_otp) == 6:
                            _LOGGER.debug(f"async_step_webprivatesetup(): current TOTP code: {check_otp}")
                        else:
                            self._errors[CONF_TOTP_SECRET] = "invalid_totp_secret"
                    except ValueError as e:
                        _LOGGER.warning(f"async_step_webprivatesetup(): Invalid TOTP secret: {type(e).__name__} - {e}")
                        self._errors[CONF_TOTP_SECRET] = "invalid_totp_secret"

                    if user_entry is not None and totp_url_entry is None and CONF_TOTP_SECRET not in self._errors:
                        totp_url_entry = f"otpauth://totp/SENEC:{user_entry.strip().replace('@', '%40')}?secret={totp_entry}&digits=6&algorithm=SHA1&issuer=SENEC&period=30"

            if CONF_TOTP_SECRET not in self._errors:
                already_configured_lc_serials = []
                if self.source == SOURCE_RECONFIGURE:
                    self._abort_if_unique_id_configured()
                else:
                    already_configured_lc_serials = get_configured_web_system_serials(self.hass)

                resp = await self._test_connection_senec_online(user_entry, pwd_entry, totp_entry, self._default_serial, already_configured_lc_serials)
                if isinstance(resp, dict):
                   # the '_test_connection_senec_online' returned multiple senec systems, so the user must select
                   # one first...
                   self.system_select_obj = resp
                   self.cached_login_input = {
                       CONF_TYPE: CONF_SYSTYPE_WEB,
                       CONF_NAME: name_entry,
                       CONF_USERNAME: user_entry,
                       CONF_PASSWORD: pwd_entry,
                       CONF_TOTP_SECRET: totp_entry,
                       CONF_TOTP_URL: totp_url_entry,
                       CONF_SCAN_INTERVAL: scan_entry,
                       CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION: include_wallbox_in_house_consumption
                   }
                   return await self.async_step_selectserial()
                else:
                    if resp:
                        web_data = {
                            CONF_TYPE: CONF_SYSTYPE_WEB,
                            CONF_NAME: name_entry,
                            CONF_HOST: user_entry,
                            CONF_USERNAME: user_entry,
                            CONF_PASSWORD: pwd_entry,
                            CONF_TOTP_SECRET: totp_entry,
                            CONF_TOTP_URL: totp_url_entry,
                            CONF_SCAN_INTERVAL: scan_entry,
                            CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION: include_wallbox_in_house_consumption,
                            CONF_DEV_TYPE_INT: self._device_type_internal, # must check what function this has for 'online' systems
                            CONF_DEV_TYPE: self._device_type,
                            CONF_DEV_MODEL: self._device_model,
                            CONF_DEV_SERIAL: self._device_serial,
                            CONF_DEV_VERSION: self._device_version
                        }
                        if self.source == SOURCE_RECONFIGURE:
                            return self.async_update_reload_and_abort(entry=self._get_reconfigure_entry(), data=web_data, reason="reconfigure_successful")
                        elif self.source == SOURCE_REAUTH:
                            return self.async_update_reload_and_abort(entry=self._get_reconfigure_entry(), data=web_data, reason="reauth_successful")
                        else:
                            return self.async_create_entry(title=name_entry, data=web_data)
                    else:
                        self.handle_web_test_errors(user_entry)
            else:
                _LOGGER.warning(f"Could not connect to mein-senec.de with User '{user_entry}', check credentials")
                self._errors["base"] = "invalid_totp_secret"
        else:
            user_input = {}
            if all(x is not None for x in
                   [self._default_name, self._default_user, self._default_pwd, self._default_totp,
                    self._default_interval, self._default_include_wallbox_in_house_consumption]):
                user_input = {
                    CONF_NAME: self._default_name,
                    CONF_SCAN_INTERVAL: self._default_interval,
                    key_creden: {
                        CONF_USERNAME: self._default_user,
                        CONF_PASSWORD: self._default_pwd,
                        CONF_TOTP_SECRET: self._default_totp
                    },
                    key_expert: {
                        CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION: self._default_include_wallbox_in_house_consumption
                    }
                }
            else:
                user_input = {
                    CONF_NAME: DEFAULT_NAME_WEB,
                    CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL_WEB_SENECV4 if self._selected_system == SYSTYPE_SENECV4 else DEFAULT_SCAN_INTERVAL_WEB,
                    key_creden: {
                        CONF_USERNAME: DEFAULT_USERNAME,
                        CONF_PASSWORD: "",
                        CONF_TOTP_SECRET: ""
                    },
                    key_expert: {
                        CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION: True
                    }
                }

        has_fs_write_access = await asyncio.get_running_loop().run_in_executor(None,
                                                                               SenecOnline.check_general_fs_access,
                                                                               Path(self.hass.config.config_dir).joinpath(STORAGE_DIR))
        if not has_fs_write_access:
            return self.async_abort(reason="no_filesystem_access")
        else:
            return self.async_show_form(
                step_id="webprivatesetup",
                data_schema=self.add_suggested_values_to_schema(
                    probatio.Schema({
                        probatio.Required(CONF_NAME):
                            selector.TextSelector(),
                        probatio.Required(CONF_SCAN_INTERVAL):
                            selector.NumberSelector(selector.NumberSelectorConfig(
                                step=1,
                                min=DEFAULT_MIN_SCAN_INTERVAL_WEB,
                                unit_of_measurement=UnitOfTime.SECONDS,
                                mode=selector.NumberSelectorMode.BOX,
                            )),
                        probatio.Optional(key_creden):
                            section(probatio.Schema({
                                probatio.Required(CONF_USERNAME):
                                    selector.TextSelector(),
                                probatio.Required(CONF_PASSWORD):
                                    selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
                                probatio.Optional(CONF_TOTP_SECRET):
                                    selector.TextSelector()
                            }),
                            {"collapsed": False},
                        ),
                        probatio.Optional(key_expert):
                            section(probatio.Schema({
                                probatio.Required(CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION):
                                    selector.BooleanSelector(),
                            }),
                            {"collapsed": True},
                        ),
                    }),
                    user_input,
                ),
                description_placeholders={"repo": "https://github.com/marq24/ha-senec-v3"},
                last_step=self.source == SOURCE_RECONFIGURE,
                errors=self._errors,
            )

    async def async_step_selectserial(self, user_input=None):
        if user_input is not None:
            _LOGGER.debug(f"async_step_selectserial(): finalize SETUP")
            a_title = str(self.cached_login_input[CONF_NAME])
            # we must verify again the login - but this time with a valid SERIAL
            if await self._test_connection_senec_online(str(self.cached_login_input[CONF_USERNAME]),
                                                        str(self.cached_login_input[CONF_PASSWORD]),
                                                        str(self.cached_login_input[CONF_TOTP_SECRET]),
                                                        user_input[CONF_DEV_SERIAL]):

                # updating the other properties of the config entry...
                self.cached_login_input[CONF_DEV_TYPE_INT] = self._device_type_internal
                self.cached_login_input[CONF_DEV_TYPE] = self._device_type
                self.cached_login_input[CONF_DEV_MODEL] = self._device_model
                self.cached_login_input[CONF_DEV_SERIAL] = self._device_serial
                self.cached_login_input[CONF_DEV_VERSION] = self._device_version
                if self.source == SOURCE_RECONFIGURE:
                    return self.async_update_reload_and_abort(entry=self._get_reconfigure_entry(), data=self.cached_login_input, reason="reconfigure_successful")
                else:
                    return self.async_create_entry(title=a_title, data=self.cached_login_input)
            else:
                self.handle_web_test_errors(self.cached_login_input[CONF_USERNAME])
        else:
            _LOGGER.debug(f"async_step_selectserial(): with data: {len(self.system_select_obj)}")

            available_serials = {}
            for a_serial in self.system_select_obj:
                _LOGGER.debug(f"a SENEC.System with Serial: {util.mask_string(a_serial)}")
                a_serial_obj = self.system_select_obj[a_serial]
                available_serials[a_serial] = f'{a_serial_obj["name"]} - {a_serial_obj["case"]} [Serial: {a_serial}] {a_serial_obj["addr"]}'

            if len(available_serials) == 0:
                _LOGGER.debug(f"No SENEC.System serials?")
                return self.async_abort(reason="no_systems_found")

            return self.async_show_form(
                step_id="selectserial",
                data_schema=probatio.Schema({
                    probatio.Required(CONF_DEV_SERIAL):
                        selector.SelectSelector(selector.SelectSelectorConfig(
                            options=[selector.SelectOptionDict(value=a_value, label=a_label) for a_value, a_label in available_serials.items()],
                            mode=selector.SelectSelectorMode.DROPDOWN))
                }),
                errors={}
            )

    def _finish_openapi_flow(self):
        openapi_data = {
            **self._openapi_entry_data,
            CONF_OPENAPI_TOKEN: self._openapi_token,
        }
        if self.source == SOURCE_RECONFIGURE:
            return self.async_update_reload_and_abort(
                entry=self._get_reconfigure_entry(),
                data=openapi_data,
                reason="reconfigure_successful",
            )
        return self.async_create_entry(
            title=self._openapi_entry_data[CONF_NAME],
            data=openapi_data,
        )

    async def async_step_openapisetup(self, user_input=None):
        """Register Home Assistant with the inverter's local OpenAPI."""
        self._errors = {}
        if user_input is not None:
            name_entry = user_input[CONF_NAME]
            host_entry = user_input[CONF_HOST].lower()
            if host_entry.startswith("http://"):
                host_entry = host_entry.replace("http://", "", 1)
            if host_entry.startswith("https://"):
                host_entry = host_entry.replace("https://", "", 1)
            host_entry = host_entry.rstrip("/")

            if self.source == SOURCE_RECONFIGURE:
                self._abort_if_unique_id_configured()
            else:
                openapi_hosts = [
                    entry.data.get(CONF_HOST, "").lower()
                    for entry in self.hass.config_entries.async_entries(DOMAIN)
                    if entry.data.get(CONF_TYPE, None) == CONF_SYSTYPE_OPENAPI
                ]
                if host_entry in openapi_hosts:
                    raise data_entry_flow.AbortFlow("already_configured")
                if title_in_configuration_exists(self.hass, name_entry):
                    raise data_entry_flow.AbortFlow("already_configured")

            self._openapi_entry_data = {
                CONF_TYPE: CONF_SYSTYPE_OPENAPI,
                CONF_NAME: name_entry,
                CONF_HOST: host_entry,
                CONF_OPENAPI_DEVICE_NAME: user_input[CONF_OPENAPI_DEVICE_NAME] if user_input[CONF_OPENAPI_DEVICE_NAME] else "Your Home Assistant",
                CONF_SCAN_INTERVAL: max(user_input[CONF_SCAN_INTERVAL], DEFAULT_MIN_SCAN_INTERVAL),
                CONF_DEV_TYPE: SYSTYPE_NAME_OPENAPI,
                CONF_DEV_MODEL: SYSTYPE_NAME_OPENAPI,
                CONF_DEV_SERIAL: host_entry,
                CONF_DEV_VERSION: "v1",
            }

            if self._default_openapi_token is not None:
                self._openapi_token = self._default_openapi_token
                if await self._test_connection_senec_openapi(host_entry, self._openapi_token):
                    return self._finish_openapi_flow()
                if self._openapi_status == 511:
                    return await self.async_step_openapiapproval()
                self._errors = {}

            client = SenecLocalOpenApi(
                host=host_entry,
                web_session=async_create_clientsession(self.hass, verify_ssl=False),
            )
            try:
                self._openapi_token = await client.register(
                    device_name=str(self._openapi_entry_data[CONF_OPENAPI_DEVICE_NAME]),
                    manufacturer_name = "SENEC.Home V2.x/V3/V4|P4 Integration for Home Assistant (https://github.com/marq24/ha-senec-v3)",
                )
                return await self.async_step_openapiapproval()
            except ServiceUnavailableException:
                self._errors["base"] = "cannot_connect"
        else:
            user_input = {
                CONF_NAME: self._default_name or DEFAULT_NAME_OPENAPI,
                CONF_HOST: self._default_host or DEFAULT_HOST,
                CONF_OPENAPI_DEVICE_NAME: self._default_openapi_device_name or DEFAULT_OPENAPI_DEVICE_NAME,
                CONF_SCAN_INTERVAL: self._default_interval or DEFAULT_SCAN_INTERVAL,
            }

        return self.async_show_form(
            step_id="openapisetup",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema({
                    probatio.Required(CONF_NAME): selector.TextSelector(),
                    probatio.Required(CONF_HOST): selector.TextSelector(),
                    probatio.Required(CONF_OPENAPI_DEVICE_NAME): selector.TextSelector(),
                    probatio.Required(CONF_SCAN_INTERVAL):
                        selector.NumberSelector(selector.NumberSelectorConfig(
                            step=1,
                            min=DEFAULT_MIN_SCAN_INTERVAL,
                            unit_of_measurement=UnitOfTime.SECONDS,
                            mode=selector.NumberSelectorMode.BOX)),
                }),
                user_input,
            ),
            description_placeholders={"repo": "https://github.com/marq24/ha-senec-v3"},
            last_step=False,
            errors=self._errors,
        )

    async def async_step_openapiapproval(self, user_input=None):
        """Wait for the user to approve the pending OpenAPI registration."""
        self._errors = {}
        if user_input is not None:
            if await self._test_connection_senec_openapi(
                    self._openapi_entry_data[CONF_HOST], self._openapi_token):
                return self._finish_openapi_flow()

        return self.async_show_form(
            step_id="openapiapproval",
            data_schema=probatio.Schema({}),
            description_placeholders={
                "mein_senec_1": "https://mein-senec.de/endkunde/#/0/senec-open-api",
                "mein_senec_2": "https://mein-senec.de/endkunde/#/1/senec-open-api",
                "openapi_device_name": str(self._openapi_entry_data[CONF_OPENAPI_DEVICE_NAME])},
            last_step=True,
            errors=self._errors,
        )

    # show the user the info, that statistics data is no longer available...
    async def async_step_optional_websetup_required_info(self, user_input=None):
        return self.async_create_entry(title=self._xname, data=self._xdata)

    # show the user the info, that his system is still running on on HTTP (and not HTTPS)
    async def async_step_optional_http_info(self, user_input=None):
        return self.async_create_entry(title=self._xname, data=self._xdata)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]):
        """Handle re-authentication"""
        self.reauth_entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None):
        """Dialog that informs the user that reauth is required."""
        if user_input is None:
            return self.async_show_form(
                step_id="reauth_confirm",
                data_schema=probatio.Schema({}),
            )

        if self.reauth_entry is not None and self.reauth_entry.data is not None:
            self._default_name      = self.reauth_entry.data[CONF_NAME]
            self._default_interval  = self.reauth_entry.data[CONF_SCAN_INTERVAL]
            self._default_user      = self.reauth_entry.data[CONF_USERNAME]
            self._default_pwd       = self.reauth_entry.data[CONF_PASSWORD]
            self._default_totp      = self.reauth_entry.data.get(CONF_TOTP_URL, self.reauth_entry.data.get(CONF_TOTP_SECRET, "")) # TOTP can be empty!!!
            self._default_include_wallbox_in_house_consumption = self.reauth_entry.data.get(CONF_INCLUDE_WALLBOX_IN_HOUSE_CONSUMPTION, True)
            if CONF_DEV_SERIAL in self.reauth_entry.data:
                self._default_serial = self.reauth_entry.data[CONF_DEV_SERIAL]
            else:
                self._default_serial = None

            # fallback init, if 'CONF_TOTP_URL' or 'CONF_TOTP_SECRET' might be contained in 'entry_data'
            # but have assigned 'None'
            if self._default_totp is None:
                self._default_totp = ""

        return await self.async_step_webprivatesetup()

    def handle_web_test_errors(self, user_entry):
        _LOGGER.warning(f"Could not connect to mein-senec.de with User '{user_entry}', check credentials or no SENEC.Systems found")
        _LOGGER.debug(f"ErrorObject: {self._errors}")

        self._errors["base"] = "cannot_connect"

        if CONF_USERNAME in self._errors:
            self._errors["base"] = self._errors[CONF_USERNAME]

        if CONF_SYSTYPE_WEB in self._errors:
            self._errors["base"] = self._errors[CONF_SYSTYPE_WEB]

        if CONF_TOTP_SECRET in self._errors:
            self._errors["base"] = "invalid_totp_secret"
