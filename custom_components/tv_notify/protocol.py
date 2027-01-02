"""Portable TV Notify messages. Keep transport credentials out of this module."""

import re
from dataclasses import dataclass

DOMAIN = "tv_notify"
COLORS = {
    "info": "#70d6ff",
    "success": "#71edb9",
    "warning": "#ffca70",
    "error": "#ff8487",
}
CORNERS = ("top-right", "top-left", "bottom-right", "bottom-left")
KINDS = ("text", "snapshot", "live")
LG_SYMBOLS = ("brand", "door", "washer")
IDENT = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}")
CAMERA = re.compile(r"camera\.[a-z0-9_]+")


@dataclass(frozen=True)
class Notice:
    title: str = "Home Assistant"
    message: str = ""
    kind: str = "text"
    camera: str = ""
    level: str = "info"
    position: str = "top-right"
    duration: int = 8
    slot: str = "standard"
    confirm: bool = False
    lg_symbol: str = "brand"

    def __post_init__(self):
        if (
            self.kind not in KINDS
            or self.position not in CORNERS
            or self.level not in COLORS
            or self.lg_symbol not in LG_SYMBOLS
        ):
            raise ValueError("Ungültige Darstellung")
        if not IDENT.fullmatch(self.slot) or not 1 <= self.duration <= 120:
            raise ValueError("Kennung oder Dauer ungültig")
        if not self.title.strip() or len(self.title) > 60 or len(self.message) > 180:
            raise ValueError("Titel fehlt oder Text ist zu lang")
        if self.kind == "text":
            if self.camera:
                raise ValueError(
                    "Kameras sind nur für Standbild und Livebild vorgesehen"
                )
        elif not CAMERA.fullmatch(self.camera) or self.confirm or self.message:
            raise ValueError(
                "Kamerameldungen benötigen eine Kamera und unterstützen nur einen Titel"
            )

    @property
    def key(self):
        return "tvn-" + self.slot

    def android(self, target):
        data = close_event(target, self.slot)
        data.update(
            type={"text": "notification", "snapshot": "snapshot", "live": "video"}[
                self.kind
            ],
            title=self.title,
            message=self.message,
            position=self.position,
            duration=self.duration,
            level=self.level,
            require_ack=self.confirm,
            remote_dismiss=self.confirm,
        )
        if self.camera:
            data["camera"] = self.camera
        return data

    def tizen(self, src=None):
        accent = COLORS[self.level]
        width = 672 if self.camera else 610
        bottom = 438 if self.camera else (154 if self.message else 80)
        height = bottom + (64 if self.confirm else 16)
        nodes = [
            {
                "type": "text",
                "text": self.title,
                "x": 24,
                "y": 4,
                "w": width - 48,
                "h": 64,
                "size": 30,
                "bold": True,
                "color": accent,
                "valign": "center",
                "markup": False,
            }
        ]
        if self.camera:
            if not src:
                raise ValueError("Kameraquelle fehlt")
            nodes.append(
                {
                    "type": "mjpeg" if self.kind == "live" else "image",
                    "src": src,
                    "x": 16,
                    "y": 70,
                    "w": 640,
                    "h": 360,
                    "fit": "cover",
                }
            )
        elif self.message:
            nodes.append(
                {
                    "type": "text",
                    "text": self.message,
                    "x": 24,
                    "y": 64,
                    "w": width - 48,
                    "h": 84,
                    "size": 23,
                    "multiline": True,
                    "color": "#f0f3fa",
                    "markup": False,
                }
            )
        if self.confirm:
            nodes.append(
                {
                    "type": "text",
                    "text": "OK oder Zurück zum Bestätigen",
                    "action": "ok",
                    "focus": {"color": "#ffffff"},
                    "x": 24,
                    "y": bottom,
                    "w": width - 48,
                    "h": 50,
                    "size": 21,
                    "align": "center",
                    "color": accent,
                }
            )
        else:
            nodes.append(
                {
                    "type": "progress",
                    "x": 16,
                    "y": bottom,
                    "w": width - 32,
                    "h": 5,
                    "ms": self.duration * 1000,
                    "bg": "#ffffff22",
                    "color": accent,
                }
            )
        payload = {
            "id": self.key,
            "duration": 0 if self.confirm else self.duration,
            "anchor": self.position,
            "margin": 44,
            "w": width,
            "h": height,
            "root": {"type": "box", "bg": "#101d2af5", "radius": 16, "children": nodes},
        }
        if self.confirm:
            payload["timeout"] = 600
        return payload


def close_event(target, slot):
    if not IDENT.fullmatch(slot):
        raise ValueError("Ungültige Kennung")
    return {
        "target": target,
        "type": "dismiss",
        "slot": "tvn-" + slot,
        "id": "tvn-" + slot,
    }
