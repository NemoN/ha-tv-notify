"""One LG countdown and two absolute times per consenting graphics receiver."""

from datetime import timedelta

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_interval

from . import lg_session as session

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.runtime_data is not None:
        async_add_entities(
            [
                Remaining(entry, "lg_developer_mode_remaining"),
                Expires(entry, "lg_developer_mode_expires"),
                Confirmed(entry, "lg_developer_mode_last_extension"),
            ]
        )


class Remaining(session.StatusEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:timer-sand"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._minute, timedelta(minutes=1))
        )

    @callback
    def _minute(self, _time):
        self.async_write_ha_state()

    @property
    def native_value(self):
        seconds = self.monitor.remaining(session.now())
        if seconds is None:
            return None
        return round(seconds / session.HOUR, 6)

    @property
    def extra_state_attributes(self):
        return {"checked_at": session.iso(self.monitor.data.get("checked"))}


class Expires(session.StatusEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:calendar-clock"

    @property
    def native_value(self):
        return (
            session.timestamp(self.monitor.data.get("expires"))
            if self.available
            else None
        )


class Confirmed(session.StatusEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:calendar-check"

    @property
    def available(self):
        # A previous confirmation remains valid even when a new read fails.
        return self.monitor.active

    @property
    def native_value(self):
        return session.timestamp(self.monitor.data.get("last_confirmed"))
