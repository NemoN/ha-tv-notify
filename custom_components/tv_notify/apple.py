"""One local, short-lived notification picture and doorbell per Apple TV entry."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING

from homeassistant.components import camera
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from PIL import Image, ImageDraw, ImageFont, ImageOps

from .protocol import DOMAIN

if TYPE_CHECKING:
    from .camera import MessageCamera
    from .event import MessageButton

PICTURE_SECONDS = 35
SIZE = 1280, 720


def device_info(entry):
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        entry_type=DeviceEntryType.SERVICE,
        name="TV Notify " + entry.title,
        manufacturer="TV Notify",
        model="HomeKit Doorbell",
    )


@lru_cache(maxsize=2)
def _font_data(bold):
    return (
        Path(__file__).parent
        / "fonts"
        / ("Roboto-Bold.ttf" if bold else "Roboto-Regular.ttf")
    ).read_bytes()


def _font(size, bold=False):
    return ImageFont.truetype(BytesIO(_font_data(bold)), size)


def _lines(text, font, width):
    """Wrap by measured width, including individual long words."""
    lines = []
    current = ""
    for word in text.split():
        merged = f"{current} {word}".strip()
        if font.getlength(merged) <= width:
            current = merged
            continue
        if current:
            lines.append(current)
        current = ""
        for letter in word:
            if font.getlength(current + letter) > width:
                lines.append(current)
                current = ""
            current += letter
    if current:
        lines.append(current)
    return lines


def render(title, message="", photo=None):
    """Only call in an executor. Never save a picture or camera token to disk."""
    frame = Image.new("RGB", SIZE, "#102833")
    draw = ImageDraw.Draw(frame)
    if photo is not None:
        with Image.open(BytesIO(photo)) as source:
            if source.width * source.height > 25000000:
                raise ValueError("Image too large")
            resized = ImageOps.contain(
                ImageOps.exif_transpose(source).convert("RGB"), (1280, 564)
            )
            frame.paste(
                resized, ((1280 - resized.width) // 2, (564 - resized.height) // 2)
            )
        for size in (64, 54, 46, 36, 30):
            font = _font(size, True)
            lines = _lines(title, font, 1160)
            if len(lines) * (size + 8) <= 144:
                break
        draw.multiline_text(
            (56, 570), "\n".join(lines), font=font, fill="#FFFFFF", spacing=4
        )
    else:
        draw.rounded_rectangle((62, 54, 78, 100), 8, fill="#68E6BE")
        draw.text((100, 55), "TV NOTIFY", font=_font(34, True), fill="#93EED2")
        for size in (98, 86, 74, 62, 54, 46, 40, 36):
            heading = _font(size, True)
            body = _font(round(size * 0.71))
            head = _lines(title, heading, 1140)
            detail = _lines(message, body, 1140)
            line_h = int(size * 1.22)
            line_b = int(size * 0.9)
            height = len(head) * line_h + len(detail) * line_b + (26 if detail else 0)
            if height <= 510:
                break
        y = 128 + (526 - height) // 2
        for line in head:
            draw.text((60, y), line, font=heading, fill="white")
            y += line_h
        y += 26
        for line in detail:
            draw.text((60, y), line, font=body, fill="#D9EEF0")
            y += line_b
    buf = BytesIO()
    frame.save(buf, "JPEG", quality=90)
    return buf.getvalue()


class Doorbell:
    """Shared runtime state for the Camera, Event and Notify platforms."""

    def __init__(self):
        self.picture: MessageCamera | None = None
        self.button: MessageButton | None = None

    def status(self, hass):
        if not self.picture or not self.button:
            return "missing_target"
        for bridge in hass.config_entries.async_entries("homekit"):
            if bridge.state is not ConfigEntryState.LOADED:
                continue
            opts = {**bridge.data, **bridge.options}
            if opts.get("mode") == "accessory" and self.picture.entity_id in opts.get(
                "filter", {}
            ).get("include_entities", []):
                return None
        return "bridge_required"

    @staticmethod
    def check_source(hass, entity_id):
        """Do not feed virtual notification cameras back into one another."""
        entity = er.async_get(hass).async_get(entity_id)
        state = hass.states.get(entity_id)
        if (entity and entity.platform == DOMAIN) or (
            state and state.attributes.get("tv_notify_picture")
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="unsupported"
            )

    async def prepare(self, hass, notice):
        photo = None
        if notice.camera:
            self.check_source(hass, notice.camera)
            photo = (
                await camera.async_get_image(hass, notice.camera, timeout=10)
            ).content
        try:
            return await hass.async_add_executor_job(
                render, notice.title, notice.message, photo
            )
        except (ValueError, OSError, Image.DecompressionBombError) as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="picture_error"
            ) from err
