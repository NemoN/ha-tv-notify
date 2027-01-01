"""Decode a permitted HA camera into transient, silent TV Notify cards."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import suppress
from urllib.parse import urlsplit

from homeassistant.components import camera
from homeassistant.exceptions import HomeAssistantError

from .apple import render
from .protocol import DOMAIN

MAX_JPEG = 4 * 1024 * 1024
LIVE_FPS = 10


def unavailable() -> HomeAssistantError:
    return HomeAssistantError(
        translation_domain=DOMAIN, translation_key="live_unavailable"
    )


async def _input(source: camera.Camera, inputs) -> list[str]:
    """Use HA's own authenticated MJPEG implementation, or its stream URL."""
    if (
        type(source).handle_async_mjpeg_stream
        is not camera.Camera.handle_async_mjpeg_stream
    ):
        url = await inputs.open(source.handle_async_mjpeg_stream)
        if not url:
            raise unavailable()
        return ["-f", "mpjpeg", "-probesize", "32", "-i", url]

    url = await source.stream_source()
    if not isinstance(url, str) or not url.isprintable():
        raise unavailable()
    parsed = urlsplit(url)
    if not parsed.hostname or parsed.scheme not in {"rtsp", "rtsps", "http", "https"}:
        raise unavailable()
    transport = ["-rtsp_transport", "tcp"] if parsed.scheme.startswith("rtsp") else []
    return [
        *transport,
        "-analyzeduration",
        "500000",
        "-probesize",
        "1000000",
        "-i",
        url,
    ]


async def _read_jpeg(reader: asyncio.StreamReader) -> bytes:
    """Parse only the known multipart output of our local FFmpeg process."""
    headers = await reader.readuntil(b"\r\n\r\n")
    for line in headers.splitlines():
        if line.lower().startswith(b"content-length:"):
            size = int(line.partition(b":")[2])
            if 0 < size <= MAX_JPEG:
                return await reader.readexactly(size)
    raise unavailable()


async def live_frames(hass, notice, inputs) -> AsyncIterator[bytes]:
    """Use the FFmpeg instance installed for HomeKit Bridge. Never export its input."""
    from homeassistant.components.ffmpeg import get_ffmpeg_manager

    proc = None
    try:
        source = camera.get_camera_from_entity_id(hass, notice.camera)
        if not source.is_on or not source.available:
            raise unavailable()
        args = await _input(source, inputs)
        # Pass one literal input argument. Never interpret camera data as a command.
        proc = await asyncio.create_subprocess_exec(
            get_ffmpeg_manager(hass).binary,
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-protocol_whitelist",
            "http,https,tcp,tls,rtp,udp,rtsp,rtsps,crypto",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-use_wallclock_as_timestamps",
            "1",
            *args,
            "-map",
            "0:v:0",
            "-an",
            "-sn",
            "-dn",
            "-vf",
            f"fps={LIVE_FPS},scale=1280:564:force_original_aspect_ratio=decrease",
            "-c:v",
            "mjpeg",
            "-threads",
            "1",
            "-q:v",
            "3",
            "-f",
            "mpjpeg",
            "pipe:1",
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        first = True
        while True:
            async with asyncio.timeout(10 if first else 4):
                jpeg = await _read_jpeg(proc.stdout)
            first = False
            if (
                not source.is_on
                or not source.available
                or camera.get_camera_from_entity_id(hass, notice.camera) is not source
            ):
                raise unavailable()
            yield await hass.async_add_executor_job(render, notice.title, "", jpeg)
    except Exception:  # noqa: BLE001 - sanitize third-party camera errors
        # Camera exceptions can contain authenticated stream URLs.
        raise unavailable() from None
    finally:
        if proc is not None:
            if proc.returncode is None:
                with suppress(ProcessLookupError):
                    proc.kill()
            await proc.communicate()
