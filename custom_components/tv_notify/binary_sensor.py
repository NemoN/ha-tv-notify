"""Renewal is due only when LG supplied a usable observation."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import EntityCategory

from . import lg_session as session

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.runtime_data is not None:
        async_add_entities([Needed(entry, "lg_developer_mode_renewal_required")])


class Needed(session.StatusEntity, BinarySensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:calendar-alert"

    @property
    def is_on(self):
        seconds = self.monitor.remaining(session.now())
        return seconds < session.WEEK if seconds is not None else None
