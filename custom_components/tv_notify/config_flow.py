"""One independently reconfigurable entry per receiver."""

from ipaddress import IPv4Address, IPv4Network

import probatio as vol
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import EntitySelector, TextSelector

from . import destinations as dest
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
            menu_options=["tizen", "android", *dest.ENDPOINTS, "apple_tv", "legacy"],
        )

    async def async_step_reconfigure(self, user_input=None):
        self.old = self._get_reconfigure_entry()
        return await getattr(self, "async_step_" + self.old.data["platform"])()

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

    async def async_step_apple_tv(self, user_input=None):
        return await self._form(
            "apple_tv",
            user_input,
            {
                vol.Optional("allow_snapshot", default=False): bool,
                vol.Optional("allow_live", default=False): bool,
            },
        )

    async def _linked(self, platform, data):
        options = dest.choices(self.hass, platform)
        if not options:
            return self.async_abort(reason="no_" + platform)
        return await self._form(
            platform, data, {vol.Required("destination"): vol.In(options)}
        )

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
            allow_snapshot = data.get("allow_snapshot", False)
            allow_live = data.get("allow_live", False)
            data = {
                k: v.strip()
                for k, v in data.items()
                if isinstance(v, str) and v.strip()
            }
            data["platform"] = platform
            key = data.get("receiver", "")
            if platform == "apple_tv":
                data["allow_snapshot"] = allow_snapshot
                data["allow_live"] = allow_live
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
                schema, {k: v for k, v in values.items() if k != "token"}
            ),
        )

    async def _review(self, user_input=None):
        data = self.draft
        platform = data["platform"]
        key = data["receiver"]
        defer_check = self.deferred
        review = "review_offline" if defer_check else "review_" + platform
        if platform == "apple_tv":
            if data.get("allow_live"):
                review = "review_both" if data.get("allow_snapshot") else "review_live"
            elif data.get("allow_snapshot"):
                review = "review_snapshot"
        return self.async_show_menu(
            step_id=review,
            menu_options=["save", "edit"],
            description_placeholders={
                "receiver": key,
                **({"name": data["name"]} if platform == "apple_tv" else {}),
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
    async_step_review_apple_tv = _review
    async_step_review_snapshot = _review
    async_step_review_live = _review
    async_step_review_both = _review

    async def async_step_edit(self, user_input=None):
        """Show the previous choices again. Never refill a secret."""
        platform = self.draft["platform"]
        self.draft.pop("token", None)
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
