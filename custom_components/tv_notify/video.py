"""One-use loopback inputs for Home Assistant's local FFmpeg processes."""

import asyncio
import secrets
from collections.abc import Awaitable, Callable

from aiohttp import web
from homeassistant.core import HomeAssistant, callback

LOCAL = "127.0.0.1"
CONNECT_SECONDS = 20
MAX_INPUTS = 8
FRAME_SECONDS = 1 / 25  # FFmpeg's default time base for multipart JPEG.
Handler = Callable[[web.Request], Awaitable[web.StreamResponse | None]]


class VideoInputs:
    """Issue a different local URL for every reader, including concurrent sessions."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._lock = asyncio.Lock()
        self._runner: web.AppRunner | None = None
        self._pending: dict[str, tuple[Handler, asyncio.TimerHandle]] = {}
        self._active = 0
        self._closed = False

    async def open(self, handler: Handler) -> str | None:
        """Only a local process may claim an input, and only once."""
        async with self._lock:
            if self._closed or len(self._pending) + self._active >= MAX_INPUTS:
                return None
            if self._runner is None:
                app = web.Application()
                app.router.add_get("/{ticket}.mjpeg", self._claim, allow_head=False)
                runner = web.AppRunner(
                    app, access_log=None, handler_cancellation=True, shutdown_timeout=1
                )
                await runner.setup()
                try:
                    await web.TCPSite(runner, LOCAL, 0).start()
                except BaseException:
                    await runner.cleanup()
                    raise
                self._runner = runner
            port = self._runner.addresses[0][1]
            ticket = secrets.token_urlsafe(32)
            timer = self.hass.loop.call_later(CONNECT_SECONDS, self._expire, ticket)
            self._pending[ticket] = (handler, timer)
            return f"http://{LOCAL}:{port}/{ticket}.mjpeg"

    async def _claim(self, request: web.Request) -> web.StreamResponse:
        if self._closed or request.remote != LOCAL:
            raise web.HTTPNotFound
        entry = self._pending.pop(request.match_info["ticket"], None)
        if entry is None:
            raise web.HTTPNotFound
        handler, timer = entry
        expired = timer.when() <= self.hass.loop.time()
        timer.cancel()
        self._active += 1
        try:
            if expired:
                raise web.HTTPNotFound
            try:
                result = await handler(request)
            except Exception:  # noqa: BLE001 - prevent camera URLs in aiohttp logs
                raise web.HTTPServiceUnavailable from None
            if result is None:
                raise web.HTTPServiceUnavailable
            return result
        finally:
            self._active -= 1
            self.hass.loop.call_soon(self._release_idle)

    @callback
    def _expire(self, ticket: str) -> None:
        self._pending.pop(ticket, None)
        self._release_idle()

    @callback
    def _release_idle(self) -> None:
        if self._runner and not self._active and not self._pending:
            runner, self._runner = self._runner, None
            self.hass.async_create_task(runner.cleanup(), "TV Notify close video input")

    async def close(self) -> None:
        """Revoke outstanding URLs and stop any connected readers on unload."""
        async with self._lock:
            self._closed = True
            for _, timer in self._pending.values():
                timer.cancel()
            self._pending.clear()
            if self._runner:
                runner, self._runner = self._runner, None
                await runner.cleanup()


async def serve_cards(
    request: web.Request, current: Callable[[], bytes]
) -> web.StreamResponse:
    """Repeat the current frame at a steady cadence, even for static text."""
    stream = web.StreamResponse(
        headers={
            "Content-Type": "multipart/x-mixed-replace; boundary=card",
            "Cache-Control": "no-store",
        }
    )
    stream.force_close()
    await stream.prepare(request)
    last = packet = None
    try:
        while True:
            frame = current()
            if frame is not last:
                packet = (
                    b"--card\r\nContent-Type: image/jpeg\r\nContent-Length: "
                    + str(len(frame)).encode("ascii")
                    + b"\r\n\r\n"
                    + frame
                    + b"\r\n"
                )
                last = frame
            async with asyncio.timeout(3):
                await stream.write(packet)
            await asyncio.sleep(FRAME_SECONDS)
    except (ConnectionError, TimeoutError):
        return stream
