"""Platform for Senec sensors."""
import logging
from dataclasses import replace

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TYPE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.core import State
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import slugify

from . import SenecDataUpdateCoordinator, SenecEntity, InverterLocal
from .const import (
    DOMAIN,
    MAIN_SENSOR_TYPES,
    INVERTER_SENSOR_TYPES,
    WEB_SENSOR_TYPES,
    OPENAPI_SENSOR_TYPES,
    SENECCONNECT_SENSOR_TYPES,
    SENECCONNECT_SENSOR_WALLBOX_TYPES,

    CONF_SUPPORT_BDC,
    CONF_SYSTYPE_INVERTER,
    CONF_SYSTYPE_WEB,
    CONF_SYSTYPE_SENECCONNECT,
    CONF_SYSTYPE_OPENAPI,

    ExtSensorEntityDescription,
    StaticFuncs,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    """Initialize sensor platform from config entry."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    _LOGGER.info(f"{coordinator.LOGPREFIX}SENSOR async_setup_entry")
    entities = []
    if CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_INVERTER:
        is_bdc_inverter = config_entry.data[CONF_SUPPORT_BDC]
        if not is_bdc_inverter and isinstance(coordinator.senec, InverterLocal) and hasattr(coordinator.senec, "_has_bdc"):
            is_bdc_inverter = coordinator.senec._has_bdc

        for description in INVERTER_SENSOR_TYPES:
            add_entity = description.controls is None
            if not add_entity:
                if 'bdc_only' in description.controls:
                    if is_bdc_inverter:
                        add_entity = True
                else:
                    add_entity = True

            if add_entity:
                entity = SenecSensor(coordinator, description)
                entities.append(entity)

    elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_WEB:
        for description in WEB_SENSOR_TYPES:
            # when we have wallbox data, we want to enable the entity by default...
            if description.key.startswith("wallbox") and description.key != "wallbox_consumption_total":
                possible_idx_str = description.key.lower().split('_')[1]
                try:
                    idx = int(possible_idx_str) - 1
                    a_wallbox_obj = StaticFuncs.app_get_wallbox_obj(coordinator.data, idx)
                    if a_wallbox_obj is not None:
                        # PLEASE NOTE, we do not pass the wallbox_id to the description here, since we have a maximum
                        # of 4 known wallboxes here - and we have already the descripion.keys with the index in it!
                        description = replace(description, entity_registry_enabled_default=True)
                except ValueError:
                    _LOGGER.debug(f"{coordinator.LOGPREFIX}No valid wallbox index found in key: {description.key} - {possible_idx_str}")

            entity = SenecSensor(coordinator, description)
            entities.append(entity)

    elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_OPENAPI:
        has_wallbox = bool(coordinator.data.get("evse", {}).get("devices", []))
        for description in OPENAPI_SENSOR_TYPES:
            if description.key.startswith("wallbox") and has_wallbox:
                description = replace(description, entity_registry_enabled_default=True)
            entities.append(SenecSensor(coordinator, description))

    elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_SENECCONNECT:
        for a_id in coordinator._senec_connect_systems.keys():
            a_system = coordinator._senec_connect_systems[a_id]
            slugified_a_serial = slugify(a_system.get("serial_number", "UNKNOWN").replace("-", "")).lower()

            for description in SENECCONNECT_SENSOR_TYPES:
                entity = SenecSensor(coordinator, replace(description, serial=slugified_a_serial, system_id=a_id))
                entities.append(entity)

            # for all systems there could be multiple wallboxes... [I guess also max 4 - but who knows]
            a_evse_obj_list = a_system.get("evse", None)
            if a_evse_obj_list is not None and len(a_evse_obj_list) > 0:
                for slugified_evse_id in a_evse_obj_list:
                    for description in SENECCONNECT_SENSOR_WALLBOX_TYPES:
                        entity = SenecSensor(coordinator, replace(description,
                                                                  serial=slugified_a_serial,
                                                                  wallbox_id=slugified_evse_id,
                                                                  system_id=a_id))
                        entities.append(entity)

    else:
        for description in MAIN_SENSOR_TYPES:
            add_entity = description.controls is None
            if not add_entity:
                if 'require_stats_fields' in description.controls:
                    if coordinator._statistics_available:
                        add_entity = True
                else:
                    add_entity = True

            if add_entity:
                entity = SenecSensor(coordinator, description)
                entities.append(entity)

    async_add_entities(entities)


# class SenecSensor(SenecEntity, RestoreSensor, SensorEntity):
class SenecSensor(SenecEntity, SensorEntity, RestoreEntity):
    """Sensor for the single values (e.g. pv power, ac power)."""

    def __init__(self, a_coordinator: SenecDataUpdateCoordinator, a_description: SensorEntityDescription):
        """Initialize a singular value sensor."""
        super().__init__(entity_type=Platform.SENSOR, coordinator=a_coordinator, description=a_description)
        if (hasattr(self.entity_description, 'entity_registry_enabled_default')):
            self._attr_entity_registry_enabled_default = self.entity_description.entity_registry_enabled_default
        else:
            self._attr_entity_registry_enabled_default = True

        title = self.coordinator._config_entry.title
        key = self.entity_description.key.lower()
        name = self.entity_description.name

        # serial is already slugified in the description
        self.serial = self.entity_description.serial
        # wallbox_id is already slugified in the description
        self.wallbox_id = self.entity_description.wallbox_id
        self.system_id = self.entity_description.system_id
        if self.serial is not None:
            if self.wallbox_id is not None:
                self.entity_id = f"sensor.{slugify(title)}_{self.serial}_{self.wallbox_id}_{key}".lower()
            else:
                self.entity_id = f"sensor.{slugify(title)}_{self.serial}_{key}".lower()
        else:
            self.entity_id = f"sensor.{slugify(title)}_{key}".lower()

        # we use the "key" also as our internal translation-key - and EXTREMELY important we have
        self._attr_translation_key = key
        self._previous_float_value: float | None = None
        can_check_controls = (a_description is not None and
                              isinstance(a_description, ExtSensorEntityDescription) and
                              hasattr(a_description, "controls") and
                              a_description.controls is not None)
        self._is_total_increasing: bool = can_check_controls and "only_increasing" in a_description.controls
        self._check_plausibility: bool = can_check_controls and "check_plausibility" in a_description.controls

        if self._is_total_increasing:
            a_coordinator.add_total_increasing_sensor(self)

    @property
    def extra_state_attributes(self):
        if self.coordinator.data is None:
            return None

        # even if this is currently implemented generically, only the new WebAPI WALLBOX Sensor
        # 'wallbox_status' is implementing attrs
        if self.entity_description.key in ["wallbox_1_state", "wallbox_2_state", "wallbox_3_state", "wallbox_4_state"]:
            attr_func_name = f"{self.entity_description.key}_attr"
            if hasattr(self.coordinator.senec, attr_func_name):
                return getattr(self.coordinator.senec, attr_func_name)
        return None

    @property
    def native_value(self):
        """Return the current state."""
        if self.system_id is not None:
            value = getattr(self.coordinator.senec, self.entity_description.key)(self.system_id, self.wallbox_id)
        elif self.entity_description.array_key is not None:
            data = getattr(self.coordinator.senec, self.entity_description.array_key)
            if data is not None and len(data) > self.entity_description.array_pos:
                value = data[self.entity_description.array_pos]
            else:
                value = None
        else:
            value = getattr(self.coordinator.senec, self.entity_description.key)

        # _LOGGER.debug( str(sensor)+' '+ str(type(value).__name__) +' '+str(value))
        if value is None:
            return None
        elif isinstance(value, bool):
            return value
        else:
            if isinstance(value, int):
                return int(value)
            else:
                # always try to parse sensor value as float
                try:
                    value = float(value)
                except (ValueError, TypeError):
                    return value

                # 1: SENEC API returns 1e-05 for some values, which is not a valid value
                # -----------------
                # _check_plausibility only implemented for web-api 'acculevel_now'
                # and if the value is not 'plausible'
                if self._check_plausibility:
                    # sometimes the gentle SENEC API return 1e-05, when the actual value
                    # should be way larger than 1e-05
                    if str(value).lower() == "1e-05":
                        # we ignore, the 1e-05 in any case - even if the '_previous_float_value' is None, we will
                        # return this _previous_float_value
                        _LOGGER.info(f"{self.coordinator.LOGPREFIX}Thanks for nothing Senec! - API provided '{value}' for key {self._attr_translation_key} - but last known value before was: {self._previous_float_value}")
                        return self._previous_float_value
                    elif int(value) == 0:
                        if (self._previous_float_value is not None) and (self._previous_float_value > 5):
                            # if the previous value was larger than 5, we return the previous value
                            _LOGGER.info(f"{self.coordinator.LOGPREFIX}Thanks for nothing Senec! - API provided '{value}' for key {self._attr_translation_key} - but last known value before was: {self._previous_float_value}")
                            return self._previous_float_value
                    else:
                        self._previous_float_value = value
                        return value

                # 2: SENEC API returns sometimes smaller values, even if the values should ONLY increase
                # -----------------
                # do not update if the value is lower than the current state
                # this is only an issue for _total sensors
                # since the API may return false values in this case
                if self._is_total_increasing:
                    if (self._previous_float_value is not None) and (value < self._previous_float_value):
                        delta = self._previous_float_value - value
                        if delta > 0.01:
                            _LOGGER.info(f"{self.coordinator.LOGPREFIX}Thanks for nothing Senec! previous stored value is larger than the new value | for key '{self._attr_translation_key}' - delta: {delta} - previous: '{self._previous_float_value}' new: '{value}'")
                        else:
                            # Format as a string with 6 decimal places
                            d1 = f"{delta:.5f}"  # Returns "0.00000"
                            # Or use scientific notation with 6 significant digits
                            d2 = f"{delta:.4e}"
                            _LOGGER.debug(f"{self.coordinator.LOGPREFIX}Just a rounding issue | for key '{self._attr_translation_key}' - delta: {d1} [{d2}] - previous: '{self._previous_float_value}' new: '{value}'")
                        return self._previous_float_value
                    else:
                        self._previous_float_value = value
                        return value

                return value


    async def async_added_to_hass(self) -> None:
        """Call when entity about to be added to Home Assistant."""
        await super().async_added_to_hass()
        if self._is_total_increasing or self._check_plausibility:
            # get the last known value
            last_sensor_data = await self.async_get_last_state()
            if last_sensor_data is not None and isinstance(last_sensor_data, State) and last_sensor_data.state is not None:
                try:
                    a_float_value = float(last_sensor_data.state)
                    self._previous_float_value = a_float_value
                    _LOGGER.debug(f"{self.coordinator.LOGPREFIX}async_added_to_hass(): restored prev value for key {self._attr_translation_key}: {a_float_value}")
                except:
                    _LOGGER.debug(f"{self.coordinator.LOGPREFIX}async_added_to_hass(): ignoring prev value for key {self._attr_translation_key}: cause value is: {last_sensor_data.state}")
                    self._previous_float_value = None
