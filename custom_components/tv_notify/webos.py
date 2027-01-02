"""Passively display TV Notify over an existing LG webOS TV connection."""

import asyncio
import base64
import io

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .protocol import DOMAIN

APP_ID = "de.tvnotify.overlay"
DEVELOPER_MODE = "com.palmdts.devmode"
FOREGROUND = "com.webos.applicationManager/getForegroundAppInfo"
LAUNCH = "system.launcher/launch"
CLOSE = "system.launcher/close"
LIST = "com.webos.applicationManager/listApps"
MAX_IMAGE = 32768


def thumbnail(content):
    """Bound and re-encode one still in a worker. Do not retain metadata."""
    from PIL import Image, ImageOps

    if not content or len(content) > 16 * 1024 * 1024:
        raise ValueError("Invalid snapshot size")
    with Image.open(io.BytesIO(content), formats=("JPEG", "PNG", "WEBP")) as source:
        if source.width * source.height > 24_000_000:
            raise ValueError("Snapshot resolution too high")
        source.draft("RGB", (576, 324))
        source.thumbnail((288, 288), Image.Resampling.LANCZOS)
        frame = ImageOps.exif_transpose(source).convert("RGB")
    frame.thumbnail((288, 162), Image.Resampling.LANCZOS)
    frame.info.clear()
    for quality in (82, 65, 45):
        buf = io.BytesIO()
        frame.save(buf, format="JPEG", quality=quality, optimize=True)
        value = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(
            "ascii"
        )
        if len(value) <= MAX_IMAGE:
            return value
    raise ValueError("Cannot fit snapshot into LG launch parameters")


async def snapshot(hass, entity_id):
    """Fetch only through HA's camera API after both permissions were checked."""
    from homeassistant.components import camera

    try:
        async with asyncio.timeout(12):
            image = await camera.async_get_image(hass, entity_id, width=288, height=162)
            return await hass.async_add_executor_job(thumbnail, image.content)
    except Exception:  # noqa: BLE001 - shield messages from arbitrary camera platforms
        # Camera backends may include private URLs and image data in errors.
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="lg_image"
        ) from None


def _rejected(error):
    """Only an explicit LG error permits a second send via native text."""
    if isinstance(error, HomeAssistantError):
        if (
            error.translation_domain != "webostv"
            or error.translation_key != "communication_error"
        ):
            return False
        error = error.__cause__
    if not error or not error.args or not isinstance(error.args[0], dict):
        return False
    response = error.args[0]
    payload = response.get("payload")
    return (
        response.get("type") == "error"
        and isinstance(payload, dict)
        and payload.get("returnValue") is False
    )


async def _command(hass, entry, command, payload, context, *, private=False):
    """Return a positive response, None for refusal, or fail on uncertain delivery."""
    if not hass.services.has_service("webostv", "command"):
        return None
    try:
        async with asyncio.timeout(18):
            if private:
                # A call_service event would publish the JPEG to unrelated bus listeners.
                # Use only the client owned by this exact authorized LG config entry.
                config = hass.config_entries.async_get_entry(entry.config_entry_id)
                if not config or config.domain != "webostv":
                    return None
                client = config.runtime_data.client
                if not client.tv_state.is_on:
                    return None
                result = await client.request(command, payload=payload)
            else:
                responses = await hass.services.async_call(
                    "webostv",
                    "command",
                    {"command": command, "payload": payload},
                    target={"entity_id": entry.entity_id},
                    blocking=True,
                    return_response=True,
                    context=context,
                )
                result = (
                    responses.get(entry.entity_id)
                    if isinstance(responses, dict)
                    else None
                )
    except ServiceValidationError:
        raise
    except Exception as err:  # noqa: BLE001 - shield provider errors and private payloads
        if _rejected(err):
            return None
        # A timeout, permissions error or dropped connection is not a rejection.
        # Do not echo any request, image or raw exception to HA.
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="lg_uncertain"
        ) from None
    if isinstance(result, dict):
        if result.get("returnValue") is False:
            return None
        if result.get("returnValue") is True:
            return result
    raise HomeAssistantError(translation_domain=DOMAIN, translation_key="lg_uncertain")


async def foreground(hass, entry):
    """Use the TV's fresh foreground ID. Source names can refer to an earlier app."""
    result = await _command(hass, entry, FOREGROUND, {}, None)
    return result.get("appId") if result else None


async def extend(hass, entry, context):
    """A positive response acknowledges the launch, never the LG session time."""
    payload = {"id": DEVELOPER_MODE, "params": {"extend": True}}
    return await _command(hass, entry, LAUNCH, payload, context) is not None


async def check(hass, entry, context):
    """Read the installed app list, never launch anything or expose the list."""
    if not hass.services.has_service("webostv", "command"):
        return "lg_no_command"
    try:
        result = await _command(hass, entry, LIST, {}, context)
    except ServiceValidationError:
        raise
    except HomeAssistantError:
        return "lg_unverified"
    apps = result.get("apps") if result else None
    if not isinstance(apps, list) or not all(
        isinstance(app, dict) and isinstance(app.get("id"), str) for app in apps
    ):
        return "lg_unverified"
    return "lg_ready" if any(item["id"] == APP_ID for item in apps) else "lg_missing"


async def show(hass, entry, notice, context, image=None):
    params = {
        "title": notice.title,
        "message": notice.message,
        "symbol": notice.lg_symbol,
        "position": notice.position,
        "level": notice.level,
        "duration": notice.duration,
    }
    if image:
        params["image"] = image
    result = await _command(
        hass,
        entry,
        LAUNCH,
        {"id": APP_ID, "params": params},
        context,
        private=image is not None,
    )
    return result is not None


async def close(hass, entry, context):
    return await _command(hass, entry, CLOSE, {"id": APP_ID}, context) is not None
