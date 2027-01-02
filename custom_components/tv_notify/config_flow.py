"""One independently reconfigurable entry per receiver."""

from ipaddress import IPv4Address, IPv4Network
from uuid import uuid4

import probatio as vol
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import EntitySelector, TextSelector

from . import destinations as dest
from . import lg_session
from .protocol import DOMAIN, IDENT
from .tizen import Tizen, TVError

LOCAL = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


class TVNotifyFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1
    old = None
    draft = None

    async def async_step_user(self, user_input=None):
        return self.async_show_menu(
            step_id="user",
            menu_options=list(dest.RECEIVERS),
        )

    async def async_step_reconfigure(self, user_input=None):
        self.old = self._get_reconfigure_entry()
        platform = self.old.data.get("platform")
        if platform not in dest.RECEIVERS:
            return self.async_abort(reason="unsupported_receiver")
        return await getattr(self, "async_step_" + platform)()

    async def async_step_android(self, user_input=None):
        users = {
            u.id: u.name or u.id
            for u in await self.hass.auth.async_get_users()
            if u.is_active and not u.system_generated
        }
        return await self._form(
            "android", user_input, {vol.Required("receiver_user"): vol.In(users)}
        )

    async def async_step_matter(self, user_input=None):
        return await self._linked("matter", user_input)

    async def async_step_webostv(self, user_input=None):
        return await self._linked("webostv", user_input)

    async def _linked(self, platform, data):
        options = dest.choices(self.hass, platform)
        if not options:
            return self.async_abort(reason="no_" + platform)
        fields = {vol.Required("destination"): vol.In(options)}
        if platform == "webostv":
            # The frontend's short radio list can preselect the first TV.
            # Require a deliberate choice before enabling private stills.
            fields = {
                vol.Required("destination"): EntitySelector(
                    {"domain": "media_player", "include_entities": list(options)}
                )
            }
            fields[vol.Optional("lg_graphics", default=False)] = bool
            fields[vol.Optional("lg_online", default=False)] = bool
            fields[vol.Optional("lg_auto_extend", default=False)] = bool
            fields[vol.Optional("lg_snapshots", default=False)] = bool
        return await self._form(platform, data, fields)

    async def async_step_legacy(self, user_input=None):
        return await self._form("legacy", user_input, {})

    async def async_step_tizen(self, user_input=None):
        return await self._form(
            "tizen",
            user_input,
            {
                vol.Required("host"): str,
                vol.Required(vol.Secret("token")): TextSelector({"type": "password"}),
                vol.Optional("start_script"): EntitySelector({"domain": "script"}),
                vol.Optional("defer_check", default=False): bool,
            },
        )

    async def _form(self, platform, data, fields):
        errors = {}
        if data is not None:
            defer_check = data.get("defer_check", False)
            graphics = data.get("lg_graphics") is True
            extend = data.get("lg_auto_extend") is True
            online = data.get("lg_online") is True
            snapshots = data.get("lg_snapshots") is True
            data = {
                k: v.strip()
                for k, v in data.items()
                if isinstance(v, str) and v.strip()
            }
            data["platform"] = platform
            if platform == "webostv":
                data.update(
                    lg_graphics=graphics,
                    lg_snapshots=snapshots,
                    lg_auto_extend=extend,
                    lg_online=online,
                )
                if online and not graphics:
                    errors["lg_online"] = "online_needs_graphics"
                if extend and not graphics:
                    errors["lg_auto_extend"] = "extend_needs_graphics"
                if snapshots and not graphics:
                    errors["lg_snapshots"] = "needs_graphics"
            key = data.get("receiver", "")
            if not IDENT.fullmatch(key):
                errors["receiver"] = "identifier"
            elif not data.get("name"):
                errors["name"] = "required"
            elif data.get("start_script") and not data.get("player"):
                errors["player"] = "needs_player"
            elif platform in dest.ENDPOINTS:
                entry = er.async_get(self.hass).async_get(data["destination"])
                if not dest.matches(entry, platform):
                    errors["destination"] = "invalid_target"
                else:
                    data["destination_id"] = entry.id
            elif platform == "tizen":
                try:
                    host = IPv4Address(data.get("host", ""))
                    if not any(host in network for network in LOCAL):
                        raise ValueError
                    token = data.get("token", "").removeprefix("Bearer ").strip()
                    if not token.isprintable() or not token.isascii() or not token:
                        raise TVError("invalid_auth")
                    data["token"] = token
                    if not defer_check:
                        await Tizen(
                            async_get_clientsession(self.hass), str(host), token
                        ).request("info")
                except ValueError:
                    errors["host"] = "host"
                except TVError as err:
                    errors["base"] = str(err)
            if not errors:
                self.draft = data
                self.deferred = defer_check
                if data.get("lg_online"):
                    return await self.async_step_lg_session()
                return await self._review()

            if defer_check:
                data["defer_check"] = True

        if platform != "webostv":
            fields[vol.Optional("player")] = EntitySelector({"domain": "media_player"})
        schema = vol.Schema(
            {
                vol.Required("name"): str,
                vol.Required("receiver"): str,
                **fields,
            }
        )
        values = (
            data
            if data is not None
            else (self.draft or (self.old.data if self.old else {}))
        )
        if values.get("destination_id") and (linked := dest.resolve(self.hass, values)):
            values = {**values, "destination": linked.entity_id}
        return self.async_show_form(
            step_id=platform,
            errors=errors,
            data_schema=self.add_suggested_values_to_schema(
                schema,
                {
                    k: v
                    for k, v in values.items()
                    if k not in ("token", "lg_token", "lg_sample", "lg_binding")
                },
            ),
        )

    async def async_step_lg_session(self, user_input=None):
        """Only contact LG on explicit submit. Never echo the status credential."""
        data = self.draft
        old = self.old.data if self.old else {}
        saved = (
            old.get("lg_online") and old.get("destination_id") == data["destination_id"]
        )
        errors = {}
        if user_input is not None:
            if user_input.get("lg_back"):
                return await self.async_step_edit()
            token = user_input.get("lg_token", "").strip()
            if not token and saved:
                token = old["lg_token"]
            if not lg_session.TOKEN.fullmatch(token):
                errors["lg_token"] = "lg_token_format"
            elif any(
                item.data.get("lg_token") == token
                and item.data.get("destination_id") != data["destination_id"]
                for item in self._async_current_entries()
            ):
                errors["lg_token"] = "lg_token_used"
            elif not user_input.get("lg_consent"):
                errors["lg_consent"] = "lg_consent"
            else:
                try:
                    seconds = await lg_session.read_seconds(self.hass, token)
                except lg_session.Unavailable as err:
                    errors["base"] = str(err)
                else:
                    data.update(
                        lg_token=token,
                        lg_binding=old["lg_binding"]
                        if saved and token == old.get("lg_token")
                        else uuid4().hex,
                        lg_sample={"at": lg_session.now(), "seconds": seconds},
                    )
                    return await self._review()
        return self.async_show_form(
            step_id="lg_session",
            data_schema=vol.Schema(
                {
                    vol.Optional(vol.Secret("lg_token")): TextSelector(
                        {"type": "password"}
                    ),
                    vol.Optional("lg_consent", default=False): bool,
                    vol.Optional("lg_back", default=False): bool,
                }
            ),
            description_placeholders={"destination": data["destination"]},
            errors=errors,
        )

    async def _review(self, user_input=None):
        data = self.draft
        platform = data["platform"]
        key = data["receiver"]
        defer_check = self.deferred
        review = "review_offline" if defer_check else "review_" + platform
        if dest.graphical(data):
            review = (
                "review_lg_snapshot" if data["lg_snapshots"] else "review_lg_graphics"
            )
            if data["lg_auto_extend"]:
                review += "_auto"
            if data["lg_online"]:
                review += "_online"
        reading = {}
        if data.get("lg_online"):
            hours, rest = divmod(data["lg_sample"]["seconds"], 3600)
            reading = {"duration": f"{hours} h {rest // 60:02d} min {rest % 60:02d} s"}
        return self.async_show_menu(
            step_id=review,
            menu_options=["save", "edit"],
            description_placeholders={
                "receiver": key,
                **reading,
                **(
                    {"destination": data["destination"]}
                    if platform in dest.ENDPOINTS
                    else {}
                ),
                "player": data.get("player", "–"),
                **({"host": data["host"]} if platform == "tizen" else {}),
            },
        )

    async_step_review_tizen = _review
    async_step_review_offline = _review
    async_step_review_android = _review
    async_step_review_legacy = _review
    async_step_review_matter = _review
    async_step_review_webostv = _review
    async_step_review_lg_graphics = _review
    async_step_review_lg_snapshot = _review
    async_step_review_lg_graphics_auto = _review
    async_step_review_lg_snapshot_auto = _review
    async_step_review_lg_graphics_online = _review
    async_step_review_lg_snapshot_online = _review
    async_step_review_lg_graphics_auto_online = _review
    async_step_review_lg_snapshot_auto_online = _review

    async def async_step_edit(self, user_input=None):
        """Show the previous choices again. Never refill a secret."""
        platform = self.draft["platform"]
        for field in ("token", "lg_token", "lg_binding", "lg_sample"):
            self.draft.pop(field, None)
        if self.deferred:
            self.draft["defer_check"] = True
        return await getattr(self, "async_step_" + platform)()

    async def async_step_save(self, user_input=None):
        """Check name and host conflicts at commit time, including concurrent flows."""
        data = self.draft
        key = data["receiver"]
        if "destination_id" in data:
            if (
                not (linked := dest.resolve(self.hass, data))
                or linked.entity_id != data["destination"]
            ):
                return self.async_abort(reason="target_changed")
            data.pop("destination")
        for other in self._async_current_entries():
            if other != self.old and (
                other.unique_id == key
                or (
                    data.get("lg_token")
                    and data["lg_token"] == other.data.get("lg_token")
                )
                or (
                    "destination_id" in data
                    and other.data.get("destination_id") == data["destination_id"]
                )
                or (
                    data["platform"] == "tizen"
                    and other.data.get("host") == data["host"]
                )
            ):
                return self.async_abort(reason="already_configured")
        if self.old:
            return self.async_update_reload_and_abort(
                self.old, unique_id=key, title=data["name"], data=data
            )
        await self.async_set_unique_id(key)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=data["name"], data=data)
