import logging
from dataclasses import replace

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TYPE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from . import SenecEntity, SenecDataUpdateCoordinator
from .const import (
    DOMAIN,
    MAIN_BUTTON_TYPES,
    WEB_BUTTON_TYPES,
    ExtButtonEntityDescription,
    CONF_SYSTYPE_INVERTER,
    CONF_SYSTYPE_WEB, StaticFuncs, CONF_SYSTYPE_SENECCONNECT, CONF_SYSTYPE_OPENAPI)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, add_entity_cb: AddEntitiesCallback):
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    _LOGGER.info(f"{coordinator.LOGPREFIX}BUTTON async_setup_entry")
    entities = []
    if CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] in [CONF_SYSTYPE_INVERTER, CONF_SYSTYPE_OPENAPI]:
        _LOGGER.info(f"{coordinator.LOGPREFIX}No buttons for Inverters or OpenAPI...")

    elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_SENECCONNECT:
        _LOGGER.info(f"{coordinator.LOGPREFIX}No bbuttons for SENEC.Connect...")

    elif CONF_TYPE in config_entry.data and config_entry.data[CONF_TYPE] == CONF_SYSTYPE_WEB:
        for description in WEB_BUTTON_TYPES:
            # when we have wallbox data, we want to enable the entity by default...
            if description.key.startswith("wallbox"):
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

            entity = SenecButton(coordinator, description)
            entities.append(entity)
    else:
        is_2408_or_higher: bool = await coordinator._async_is2408_or_later()

        for description in MAIN_BUTTON_TYPES:
            do_add = False
            if hasattr(description, 'require_2408') and description.require_2408:
                if is_2408_or_higher:
                    do_add = True
            else:
                do_add = True

            if do_add:
                entity = SenecButton(coordinator, description)
                entities.append(entity)

    add_entity_cb(entities)


class SenecButton(SenecEntity, ButtonEntity):
    def __init__(self, coordinator: SenecDataUpdateCoordinator, description: ExtButtonEntityDescription):
        super().__init__(entity_type=Platform.BUTTON, coordinator=coordinator, description=description)
        if (hasattr(self.entity_description, 'entity_registry_enabled_default')):
            self._attr_entity_registry_enabled_default = self.entity_description.entity_registry_enabled_default
        else:
            self._attr_entity_registry_enabled_default = True

        title = self.coordinator._config_entry.title
        key = self.entity_description.key.lower()
        name = self.entity_description.name
        self._attr_icon = self.entity_description.icon
        self.entity_id = f"button.{slugify(title)}_{key}".lower()

        # we use the "key" also as our internal translation-key - and EXTREMELY important we have
        self._attr_translation_key = key

    async def async_press(self, **kwargs):
        try:
            await self.coordinator._async_trigger_button(trigger_key=self.entity_description.key, payload=self.entity_description.payload)
            if self.entity_description.key == 'delete_cache':
                self.coordinator.reset_total_increasing_values()
        except ValueError:
            return "unavailable"
