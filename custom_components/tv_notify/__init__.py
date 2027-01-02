"""TV Notify. Register native HA entity services and the local designer."""

from pathlib import Path

import probatio as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import SupportsResponse, callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import service

from .destinations import RECEIVERS, graphical
from .lg_session import Monitor
from .protocol import COLORS, CORNERS, DOMAIN, IDENT, KINDS, LG_SYMBOLS

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = [Platform.NOTIFY, Platform.SENSOR, Platform.BINARY_SENSOR]
MODULE = "/tv-notify-assets/designer.js"
PANEL = "tv-notify"


@websocket_api.websocket_command(
    {
        vol.Required("type"): "tv_notify/subscribe",
        vol.Required("receiver"): str,
    }
)
@callback
def subscribe(hass, connection, msg):
    """No global bus subscription. Only the account assigned to this receiver may listen."""
    entity = hass.data[DOMAIN]["receivers"].get(msg["receiver"])
    if (
        entity is None
        or entity.cfg["platform"] != "android"
        or entity.cfg["receiver_user"] != connection.user.id
    ):
        connection.send_error(
            msg["id"], "unauthorized", "TV Notify: Konto oder Ziel prüfen"
        )
        return
    if entity.listener:
        connection.send_error(
            msg["id"], "already_connected", "Zielkennung bereits verbunden"
        )
        return
    sub_id = msg["id"]

    def deliver(payload):
        connection.send_message(websocket_api.event_message(sub_id, payload))

    def unsubscribe():
        if entity.listener is deliver:
            entity.listener = None
            if entity.active:
                entity.async_write_ha_state()

    connection.subscriptions[sub_id] = unsubscribe
    entity.listener = deliver
    entity.async_write_ha_state()
    connection.send_result(sub_id)


async def async_setup(hass, config):
    hass.data[DOMAIN] = {"receivers": {}, "entries": set()}
    websocket_api.async_register_command(hass, subscribe)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(MODULE, str(Path(__file__).with_name("designer.js")), False)]
    )
    fields = {
        vol.Optional("skip_offline", default=False): cv.boolean,
        vol.Optional("title", default="Home Assistant"): cv.string,
        vol.Optional("message", default=""): cv.string,
        vol.Optional("kind", default="text"): vol.In(KINDS),
        vol.Optional("camera"): cv.entity_id,
        vol.Optional("level", default="info"): vol.In(list(COLORS)),
        vol.Optional("lg_symbol", default="brand"): vol.In(LG_SYMBOLS),
        vol.Optional("position", default="top-right"): vol.In(CORNERS),
        vol.Optional("duration", default=8): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=120)
        ),
        vol.Optional("confirm", default=False): cv.boolean,
        vol.Optional("slot", default="standard"): vol.Match(IDENT.pattern + r"\Z"),
    }
    for action, schema in (
        ("send", fields),
        ("check", {}),
        ("refresh_lg", {}),
        ("extend_lg", {vol.Required("confirm"): vol.All(bool, vol.In([True]))}),
        ("dismiss", {vol.Required("slot"): vol.Match(IDENT.pattern + r"\Z")}),
    ):
        service.async_register_platform_entity_service(
            hass,
            DOMAIN,
            action,
            entity_domain="notify",
            func="async_tv_" + action,
            schema=schema,
            supports_response=SupportsResponse.OPTIONAL,
        )
    return True


async def async_setup_entry(hass, entry):
    entries = hass.data[DOMAIN]["entries"]
    # An obsolete configuration is removable but must never become another receiver.
    if entry.data.get("platform") not in RECEIVERS:
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="unsupported_receiver"
        )
    entry.runtime_data = None
    if graphical(entry.data) and entry.data.get("lg_online") is True:
        entry.runtime_data = Monitor()
    elif entry.data["platform"] == "webostv":
        # A deliberate opt-out removes the diagnostic entities, including renamed ones.
        registry = er.async_get(hass)
        for item in er.async_entries_for_config_entry(registry, entry.entry_id):
            if item.platform == DOMAIN and item.unique_id.startswith(
                f"{entry.entry_id}_lg_developer_mode_"
            ):
                registry.async_remove(item.entity_id)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if not entries:
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL,
            webcomponent_name="tv-notify-designer",
            sidebar_title="TV Notify",
            sidebar_icon="mdi:television-guide",
            module_url=MODULE + "?v=0.4.1",
            trust_external=True,
        )
    entries.add(entry.entry_id)
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    entries = hass.data[DOMAIN]["entries"]
    entries.discard(entry.entry_id)
    if not entries:
        frontend.async_remove_panel(hass, PANEL)
    return True


async def async_remove_entry(hass, entry):
    """Forget local renewal history when the user removes this receiver."""
    if entry.data.get("platform") == "webostv":
        from .lg_renewal import history

        await history(hass, entry.entry_id).async_remove()
