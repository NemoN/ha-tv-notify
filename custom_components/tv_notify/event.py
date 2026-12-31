"""Doorbell linked to the notification camera by their shared device."""

from homeassistant.components.event import (
    DoorbellEventType,
    EventDeviceClass,
    EventEntity,
)
from homeassistant.core import callback

from .apple import device_info

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([MessageButton(entry)])


class MessageButton(EventEntity):
    _attr_has_entity_name = True
    _attr_device_class = EventDeviceClass.DOORBELL
    _attr_should_poll = False

    def __init__(self, entry):
        self._attr_event_types = [DoorbellEventType.RING]
        self._attr_unique_id = entry.entry_id + "_doorbell"
        self._attr_device_info = device_info(entry)
        self.accessory = entry.runtime_data

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.accessory.button = self

    async def async_will_remove_from_hass(self):
        self.accessory.button = None
        await super().async_will_remove_from_hass()

    @callback
    def ring(self, context):
        if context:
            self.async_set_context(context)
        self._trigger_event(DoorbellEventType.RING)
        self.async_write_ha_state()
