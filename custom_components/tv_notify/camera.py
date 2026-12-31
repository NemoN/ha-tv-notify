"""Camera snapshots served to the built-in HomeKit Bridge."""

from homeassistant.components.camera import Camera
from homeassistant.core import callback

from .apple import PICTURE_SECONDS, device_info, render

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    idle = await hass.async_add_executor_job(render, "TV Notify", entry.title)
    async_add_entities([MessageCamera(entry, idle)])


class MessageCamera(Camera):
    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, entry, idle):
        super().__init__()
        self._attr_extra_state_attributes = {"tv_notify_picture": True}
        self._attr_unique_id = entry.entry_id + "_picture"
        self._attr_device_info = device_info(entry)
        self.accessory = entry.runtime_data
        self.idle = idle
        self.frame = idle
        self.expiry = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.accessory.picture = self

    async def async_will_remove_from_hass(self):
        self.accessory.picture = None
        self.clear()
        await super().async_will_remove_from_hass()

    @callback
    def clear(self):
        if self.expiry:
            self.expiry.cancel()
            self.expiry = None
        self.frame = self.idle

    @callback
    def show(self, frame):
        self.clear()
        self.frame = frame
        self.expiry = self.hass.loop.call_later(PICTURE_SECONDS, self.clear)

    async def async_camera_image(self, width=None, height=None):
        return self.frame
