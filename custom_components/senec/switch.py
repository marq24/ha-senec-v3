"""Platform for Senec Switches."""
import asyncio
import logging
from dataclasses import replace
from typing import Literal

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_OFF, CONF_TYPE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from . import SenecDataUpdateCoordinator, SenecEntity
from .const import (
    DOMAIN,
    MAIN_SWITCH_TYPES,
    WEB_SWITCH_TYPES,
    CONF_SYSTYPE_INVERTER,
    CONF_SYSTYPE_WEB,
    ExtSwitchEntityDescription, StaticFuncs, CONF_SYSTYPE_SENECCONNECT, CONF_SYSTYPE_OPENAPI
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    """Initialize switch platform from config entry."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    _LOGGER.info(f"{coordinator.LOGPREFIX}SWITCH async_setup_entry")
    entities = []
    if CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] in [CONF_SYSTYPE_INVERTER, CONF_SYSTYPE_OPENAPI]:
        _LOGGER.info(f"{coordinator.LOGPREFIX}No switches for Inverters or OpenAPI...")

    elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_SENECCONNECT:
        _LOGGER.info(f"{coordinator.LOGPREFIX}No switches for SENEC.Connect...")

    elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_WEB:
        for description in WEB_SWITCH_TYPES:
            # when we have wallbox data, we want to enable the entity by default...
            if description.key.startswith("wallbox") and description.key != "wallbox_allow_intercharge":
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

            entity = SenecSwitch(coordinator, description)
            entities.append(entity)
    else:
        for description in MAIN_SWITCH_TYPES:
            entity = SenecSwitch(coordinator, description)
            entities.append(entity)
    async_add_entities(entities)


class SenecSwitch(SenecEntity, SwitchEntity):
    def __init__(self, coordinator: SenecDataUpdateCoordinator, description: ExtSwitchEntityDescription):
        """Initialize a singular value sensor."""
        super().__init__(entity_type=Platform.SWITCH, coordinator=coordinator, description=description)
        if (hasattr(self.entity_description, 'entity_registry_enabled_default')):
            self._attr_entity_registry_enabled_default = self.entity_description.entity_registry_enabled_default
        else:
            self._attr_entity_registry_enabled_default = True

        title = self.coordinator._config_entry.title
        key = self.entity_description.key.lower()
        name = self.entity_description.name
        self.entity_id = f"switch.{slugify(title)}_{key}".lower()
        self._attr_icon = self.entity_description.icon
        self._attr_icon_off = self.entity_description.icon_off

        # we use the "key" also as our internal translation-key - and EXTREMELY important we have
        self._attr_translation_key = key


    async def async_turn_on(self, **kwargs):  # pylint: disable=unused-argument
        """Turn on the switch."""
        try:
            if self.entity_description.array_key is not None:
                await self.coordinator._async_switch_array_to_state(self.entity_description.array_key,
                                                                    self.entity_description.array_pos,
                                                                    False if self.entity_description.inverted else True)
            else:
                await self.coordinator._async_switch_to_state(self.entity_description.key,
                                                              False if self.entity_description.inverted else True)
            self.async_schedule_update_ha_state(force_refresh=True)
            if hasattr(self.entity_description, 'update_after_switch_delay_in_sec') and self.entity_description.update_after_switch_delay_in_sec > 0:
                await asyncio.sleep(self.entity_description.update_after_switch_delay_in_sec)
                self.async_schedule_update_ha_state(force_refresh=True)


        except ValueError:
            return "unavailable"

    async def async_turn_off(self, **kwargs):  # pylint: disable=unused-argument
        """Turn off the switch."""
        try:
            if self.entity_description.array_key is not None:
                await self.coordinator._async_switch_array_to_state(self.entity_description.array_key,
                                                                    self.entity_description.array_pos,
                                                                    True if self.entity_description.inverted else False)
            else:
                await self.coordinator._async_switch_to_state(self.entity_description.key,
                                                              True if self.entity_description.inverted else False)
            self.async_schedule_update_ha_state(force_refresh=True)
            if hasattr(self.entity_description, 'update_after_switch_delay_in_sec') and self.entity_description.update_after_switch_delay_in_sec > 0:
                await asyncio.sleep(self.entity_description.update_after_switch_delay_in_sec)
                self.async_schedule_update_ha_state(force_refresh=True)

        except ValueError:
            return "unavailable"

    @property
    def is_on(self) -> bool | None:
        """Return true if the binary_sensor is on."""
        # return self.coordinator.data.get("title", "") == "foo"
        try:
            if self.entity_description.array_key is not None:
                value = getattr(self.coordinator.senec, self.entity_description.array_key)[self.entity_description.array_pos] == 1
            else:
                value = getattr(self.coordinator.senec, self.entity_description.key)

            if value is not None and self.entity_description.inverted:
                value = not value

            if value is None or value == "":
                value = None
            else:
                self._attr_is_on = value
        except KeyError:
            value = None
        except TypeError:
            return None
        return value

    @property
    def state(self) -> Literal["on", "off"] | None:
        """Return the state."""
        if (is_on := self.is_on) is None:
            return None
        return STATE_ON if is_on else STATE_OFF

    @property
    def icon(self):
        """Return the icon of the sensor."""
        if self._attr_icon_off is not None and self.state == STATE_OFF:
            return self._attr_icon_off
        else:
            return self._attr_icon

    @property
    def available(self):
        ret = super().available
        if hasattr(self.entity_description, "availability_check") and self.entity_description.availability_check is not None:
            ret = ret and self.entity_description.availability_check(self.coordinator.data)
        return ret