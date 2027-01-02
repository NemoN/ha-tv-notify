"""Resolve a TV's existing Home Assistant endpoint without guessing service names."""

from homeassistant.components.notify import BaseNotificationService
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from .protocol import DOMAIN, KINDS

ENDPOINTS = {
    "webostv": ("media_player", "webostv"),
    "matter": ("notify", "matter"),
}
RECEIVERS = ("tizen", "android", *ENDPOINTS, "legacy")
MATTER_BYTES = 256


def matches(entry, platform):
    return (
        entry is not None
        and not entry.disabled
        and (entry.domain, entry.platform) == ENDPOINTS[platform]
    )


def choices(hass, platform):
    """Offer installed endpoints only. Never accept arbitrary notify services."""
    return {
        entry.entity_id: f"{name} ({entry.entity_id})"
        if (name := entry.name or entry.original_name)
        else entry.entity_id
        for entry in er.async_get(hass).entities.values()
        if matches(entry, platform)
    }


def resolve(hass, cfg):
    """Use the registry UUID so renames work and a reused entity_id is harmless."""
    entry = er.async_get(hass).async_get(cfg["destination_id"])
    if not matches(entry, cfg["platform"]):
        return None
    return entry


def webos_action(hass, entry):
    """HA webostv still registers one legacy notify action per config entry.

    Only use the handler bound to this exact LG entry. A name derived from a
    title could refer to a different TV or an unrelated mobile notify service.
    """
    if not entry or not entry.config_entry_id:
        return None
    config = hass.config_entries.async_get_entry(entry.config_entry_id)
    if not config or config.domain != "webostv":
        return None
    for name, service in hass.services.async_services_for_domain("notify").items():
        handler = getattr(service.job.target, "__self__", None)
        if (
            isinstance(handler, BaseNotificationService)
            and getattr(handler, "_entry", None) is config
        ):
            return name
    return None


def graphical(cfg):
    """Keep the original native-only behavior for all existing entries."""
    return cfg["platform"] == "webostv" and cfg.get("lg_graphics") is True


def capabilities(cfg):
    """The same capability data drives validation and the designer."""
    platform = cfg["platform"]
    if platform not in ENDPOINTS:
        return {"kinds": list(KINDS), "layout": True}
    if graphical(cfg):
        return {
            "kinds": ["text", "snapshot"]
            if cfg.get("lg_snapshots") is True
            else ["text"],
            "layout": True,
            "confirm": False,
            "lg_graphics": True,
        }
    result = {"kinds": ["text"], "layout": False}
    if platform == "matter":
        result["max_bytes"] = MATTER_BYTES
    return result


def plain_text(notice):
    """Combine the two fields for endpoints without a title parameter."""
    if not notice.message:
        return notice.title
    if notice.title == "Home Assistant":
        return notice.message
    return f"{notice.title}\n{notice.message}"


def validate(cfg, notice):
    """Reject unsupported operations before reading a camera or sending anything."""
    caps = capabilities(cfg)
    if not notice and graphical(cfg):
        return
    if not notice or notice.kind not in caps["kinds"] or notice.confirm:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="unsupported"
        )
    if (
        "max_bytes" in caps
        and len(plain_text(notice).encode("utf-8")) > caps["max_bytes"]
    ):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="too_long"
        )


def ready(hass, cfg, entry):
    if not entry:
        return False
    state = hass.states.get(entry.entity_id)
    # A notify entity is 'unknown' until it has sent its first notification.
    if not state or state.state == "unavailable" or state.attributes.get("restored"):
        return False
    if cfg["platform"] == "webostv":
        if graphical(cfg) and hass.services.has_service("webostv", "command"):
            return True
        return bool(webos_action(hass, entry))
    return hass.services.has_service("notify", "send_message")


async def forward(hass, cfg, notice, context):
    """Forward only to the linked entity or a positively identified service."""
    entry = resolve(hass, cfg)
    if not ready(hass, cfg, entry):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="missing_target"
        )
    domain, action = "notify", "send_message"
    target = {"entity_id": entry.entity_id}
    fields = {"message": plain_text(notice)}
    if cfg["platform"] == "webostv":
        action = webos_action(hass, entry)
        if not action:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="missing_target"
            )
        target = None
    await hass.services.async_call(
        domain, action, fields, target=target, blocking=True, context=context
    )
