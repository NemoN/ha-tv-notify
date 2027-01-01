"""Transient TV Notify camera snapshots and local HomeKit video inputs."""

import asyncio
from contextlib import aclosing

from homeassistant.components.camera import Camera
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_state_change_event

from .apple import PICTURE_SECONDS, device_info, render
from .live import live_frames, unavailable
from .tizen import TVError
from .video import VideoInputs, serve_cards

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
        self._live = None
        self._starting = None
        self._stopped = False

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.inputs = VideoInputs(self.hass)
        self.accessory.picture = self
        self.async_on_remove(
            self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._stop)
        )

    async def async_will_remove_from_hass(self):
        self.accessory.picture = None
        await self._stop()
        await super().async_will_remove_from_hass()

    async def _stop(self, event=None):
        self._stopped = True
        tasks = {t for t in (self._live, self._starting) if t}
        self.clear()
        for task in tasks:
            if not task.cancelling():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await self.inputs.close()

    @callback
    def clear(self):
        if self.expiry:
            self.expiry.cancel()
            self.expiry = None
        if task := self._live:
            self._live = None
            if task is not asyncio.current_task():
                task.cancel()
        self.frame = self.idle

    @callback
    def show(self, frame, seconds=PICTURE_SECONDS):
        self.clear()
        if self._stopped:
            raise unavailable()
        self.frame = frame
        self.expiry = self.hass.loop.call_later(
            min(seconds, PICTURE_SECONDS), self.clear
        )

    async def async_camera_image(self, width=None, height=None):
        return self.frame

    async def stream_source(self):
        """HomeKit reads MJPEG via FFmpeg. Don't advertise HLS to HA's frontend."""
        return await self.inputs.open(self._stream)

    async def _stream(self, request):
        return await serve_cards(request, lambda: self.frame)

    async def show_live(self, notice, player, check):
        """Ring only after the first real frame and a second permission check."""
        if self._stopped:
            raise unavailable()
        ready = self.hass.loop.create_future()
        task = self.hass.async_create_background_task(
            self._play(notice, player, check, ready), "TV Notify live picture"
        )

        def ended(_):
            # Unload may cancel the worker before it has even started.
            if not ready.done():
                ready.set_exception(unavailable())

        task.add_done_callback(ended)
        self._starting = task
        try:
            async with asyncio.timeout(12):
                await ready
                # The caller resumes on a later loop turn. The camera, player
                # or user may have changed since _play published its first frame.
                await check()
                if self._live is not task:
                    raise unavailable()
        except BaseException:
            if self._live is task:
                self.clear()
            raise
        finally:
            self._starting = None
            if ready.cancelled() and not task.done():
                if not task.cancelling():
                    task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    async def _play(self, notice, player, check, ready):
        task = asyncio.current_task()

        @callback
        def changed(event):
            # A stalled feed cannot be relied on to produce a next frame.
            state = event.data["new_state"]
            value = state.state if state else "unavailable"
            if value not in ("off", "standby", "unknown", "unavailable"):
                return
            if self._live is task:
                self.clear()
            elif not ready.done():
                reason = "missing_target"
                if event.data["entity_id"] == player:
                    reason = "off" if value in ("off", "standby") else "unknown"
                ready.set_exception(TVError(reason))
                task.cancel()

        watched = [notice.camera]
        if player:
            watched.append(player)
        unsubscribe = async_track_state_change_event(self.hass, watched, changed)
        try:
            async with aclosing(live_frames(self.hass, notice, self.inputs)) as frames:
                async for frame in frames:
                    try:
                        await check()
                    except (HomeAssistantError, TVError):
                        # Wipe an unauthorized frame before waiting for decoder exit.
                        if self._live is task:
                            self.clear()
                        raise
                    if self._stopped or ready.cancelled():
                        return
                    if not ready.done():
                        self.show(frame, notice.duration)
                        self._live = task
                        ready.set_result(None)
                    elif self._live is task:
                        self.frame = frame
                    else:
                        return
        except (HomeAssistantError, TVError) as err:
            if not ready.done():
                ready.set_exception(err)
        finally:
            unsubscribe()
            if self._live is task:
                self.clear()
