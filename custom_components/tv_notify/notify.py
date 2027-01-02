"""All supported TV platforms share the same Home Assistant notification entity."""

import asyncio
from urllib.parse import urlencode

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.components.notify import NotifyEntity, NotifyEntityFeature
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import NoURLAvailableError, get_url

from . import destinations as dest
from . import webos
from .lg_renewal import Renewal
from .protocol import DOMAIN, Notice, close_event
from .tizen import Tizen, TVError

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Receiver(entry)])


class Receiver(NotifyEntity):
    _attr_supported_features = NotifyEntityFeature.TITLE
    _attr_icon = "mdi:television-guide"
    active = False
    listener = None

    def __init__(self, entry):
        self._attr_name = entry.title
        self._attr_unique_id = entry.entry_id
        self.cfg = entry.data
        self.monitor = entry.runtime_data
        self.key = self.cfg["receiver"]
        self.platform_name = self.cfg["platform"]
        self.linked = self.platform_name in dest.ENDPOINTS
        self.lock = asyncio.Lock()
        self.status = "idle"
        self._lg_slot = None
        self.renewal = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        if dest.graphical(self.cfg):
            self.renewal = Renewal(self)
        self.hass.data[DOMAIN]["receivers"][self.key] = self
        self.active = True
        if self.renewal:
            await self.renewal.async_start()

    async def async_will_remove_from_hass(self):
        self.active = False
        if self.renewal:
            await self.renewal.async_stop()
        if self.listener:
            self.listener({"target": self.key, "type": "reconnect"})
        self.listener = None
        self.hass.data[DOMAIN]["receivers"].pop(self.key, None)
        await super().async_will_remove_from_hass()

    def _player(self):
        if self.platform_name == "webostv":
            entry = dest.resolve(self.hass, self.cfg)
            return entry.entity_id if entry else None
        return self.cfg.get("player")

    @property
    def extra_state_attributes(self):
        return {
            "tv_notify": self.platform_name,
            "receiver": self.key,
            "delivery": self.status,
            "player": self._player(),
            "capabilities": dest.capabilities(self.cfg),
            **({"lg_developer_mode": self.renewal.attributes} if self.renewal else {}),
            "connected": bool(self.listener)
            if self.platform_name == "android"
            else None,
        }

    async def async_send_message(self, message, title=None):
        await self._send(title=title or "Home Assistant", message=message)

    async def async_tv_send(self, **data):
        result = await self._send(**data)
        if result["status"] in (
            "sent",
            "event",
            "accepted",
            "warning",
            "forwarded",
            "lg_requested",
            "lg_fallback",
        ):
            self._async_record_notification()
        return result

    async def _send(self, skip_offline=False, **data):
        try:
            notice = Notice(**data)
        except ValueError as exc:
            raise ServiceValidationError(str(exc)) from None
        return await self._dispatch(notice.slot, notice, skip_offline)

    async def async_tv_dismiss(self, slot):
        return await self._dispatch(slot, None, True)

    async def async_tv_extend_lg(self, confirm):
        """One explicit request, independent of automatic renewal and delivery."""
        if not self.renewal or confirm is not True:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="lg_graphics_required"
            )
        context = self._context
        if not await self._lg_access(context):
            return {"status": "missing_target"}
        status = await self.renewal.async_request(manual=True, context=context)
        return {"status": status}

    async def async_tv_refresh_lg(self):
        """Check the status only. No wake or launch command is sent here."""
        if not self.renewal or not self.monitor:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="lg_online_required"
            )
        if not await self._lg_access(self._context):
            return {"status": "missing_target"}
        return {"status": await self.renewal.async_refresh(manual=True)}

    async def _lg_access(self, context):
        target = dest.resolve(self.hass, self.cfg)
        if not target:
            return False
        await self._check_access(target.entity_id, context, POLICY_CONTROL)
        await self._check_access(target.entity_id, context)
        return dest.resolve(self.hass, self.cfg) == target

    async def _blocked(self, context):
        if self.linked:
            entry = dest.resolve(self.hass, self.cfg)
            if not entry:
                return "missing_target"
            await self._check_access(entry.entity_id, context, POLICY_CONTROL)
            if not dest.ready(self.hass, self.cfg, entry):
                return "missing_target"
        if player := self._player():
            await self._check_access(player, context)
            state = self.hass.states.get(player)
            if not state or state.state in ("unknown", "unavailable"):
                return "unknown"
            if state.state in ("off", "standby"):
                return "off"
        if self.platform_name == "android" and not self.listener:
            return "offline"
        return None

    async def async_tv_check(self):
        """Check reachability without starting apps or changing delivery history."""
        context = self._context
        async with self.lock:
            if not self.active:
                raise HomeAssistantError("Der Empfänger wird neu geladen.")
            if blocked := await self._blocked(context):
                return {"status": blocked}
            if dest.graphical(self.cfg):
                entry = dest.resolve(self.hass, self.cfg)
                if not entry:
                    return {"status": "missing_target"}
                return {"status": await webos.check(self.hass, entry, context)}
            if self.linked:
                return {"status": "configured"}
            if self.platform_name == "legacy":
                return {"status": "unverified"}
            if self.platform_name == "tizen":
                try:
                    await self._client().request("info")
                except TVError as err:
                    return {"status": str(err)}
                if blocked := await self._blocked(context):
                    return {"status": blocked}
            return {"status": "ready"}

    async def _check_access(self, entity_id, context, policy=POLICY_READ):
        if context and context.user_id:
            user = await self.hass.auth.async_get_user(context.user_id)
            if (
                not user
                or not user.is_active
                or not user.permissions.check_entity(entity_id, policy)
            ):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="no_access"
                )

    async def _dispatch(self, slot, notice, skip_offline):
        context = self._context
        async with self.lock:
            if not self.active:
                raise HomeAssistantError("Der Empfänger wird neu geladen.")
            if self.linked:
                dest.validate(self.cfg, notice)
            if blocked := await self._blocked(context):
                self.status = blocked
                self.async_write_ha_state()
                if skip_offline:
                    return {"status": blocked}
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key=blocked
                )
            if notice and notice.camera:
                await self._check_access(notice.camera, context)
                camera = self.hass.states.get(notice.camera)
                if not camera or camera.state in ("unavailable", "unknown"):
                    raise ServiceValidationError("Kamera nicht verfügbar")
            try:
                if self.linked:
                    try:
                        if dest.graphical(self.cfg):
                            self.status = await self._lg(notice, slot, context)
                        else:
                            await dest.forward(self.hass, self.cfg, notice, context)
                            self.status = "forwarded"
                    except HomeAssistantError as err:
                        self.status = (
                            "lg_uncertain"
                            if err.translation_key == "lg_uncertain"
                            else "rejected"
                        )
                        raise
                elif self.platform_name == "tizen":
                    self.status = await self._tizen(notice, slot, context)
                else:
                    payload = (
                        notice.android(self.key)
                        if notice
                        else close_event(self.key, slot)
                    )
                    if self.platform_name == "legacy":
                        self.hass.bus.async_fire(
                            "ha_tv_toast", payload, context=context
                        )
                        self.status = "event"
                    elif self.listener:
                        self.listener(payload)
                        self.status = "sent"
                    else:
                        raise TVError("offline")
            except TimeoutError:
                self.status = "cannot_connect"
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key=self.status
                ) from None
            except TVError as err:
                self.status = str(err)
                if skip_offline and self.status in (
                    "off",
                    "offline",
                    "unknown",
                    "missing_target",
                ):
                    return {"status": self.status}
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key=str(err)
                ) from None
            finally:
                if self.active:
                    self.async_write_ha_state()
            return {"status": self.status}

    async def _lg(self, notice, slot, context):
        """One passive window per LG. Never dismiss a newer, unrelated slot."""
        if not notice and self._lg_slot != slot:
            return "lg_not_current"
        image = None
        if notice and notice.kind == "snapshot":
            if not self.hass.services.has_service("webostv", "command"):
                raise TVError("lg_unavailable")
            image = await webos.snapshot(self.hass, notice.camera)
            await self._check_access(notice.camera, context)
            if blocked := await self._blocked(context):
                raise TVError(blocked)
        entry = dest.resolve(self.hass, self.cfg)
        if not self.active or not entry:
            raise TVError("missing_target")
        if not notice:
            if not await webos.close(self.hass, entry, context):
                raise TVError("lg_unavailable")
            self._lg_slot = None
            return "lg_closed"
        # An interrupted launch may already have replaced the visible card.
        # Forget the old slot until we know which one can safely be dismissed.
        previous, self._lg_slot = self._lg_slot, None
        if await webos.show(self.hass, entry, notice, context, image):
            self._lg_slot = slot
            return "lg_requested"
        self._lg_slot = previous
        if notice.kind != "text":
            raise TVError("lg_unavailable")
        if blocked := await self._blocked(context):
            raise TVError(blocked)
        if not self.active or dest.resolve(self.hass, self.cfg) != entry:
            raise TVError("missing_target")
        await dest.forward(self.hass, self.cfg, notice, context)
        return "lg_fallback"

    def _client(self):
        return Tizen(
            async_get_clientsession(self.hass), self.cfg["host"], self.cfg["token"]
        )

    async def _tizen(self, notice, slot, context):
        tv = self._client()
        if not notice:
            await tv.request("dismiss", {"id": "tvn-" + slot})
            return "accepted"
        if script := self.cfg.get("start_script"):
            try:
                await tv.request("health")
            except TVError as exc:
                if str(exc) != "cannot_connect":
                    raise
                # Power may have changed during the health request.
                if blocked := await self._blocked(context):
                    raise TVError(blocked) from None
                async with asyncio.timeout(18):
                    await self.hass.services.async_call(
                        "script",
                        "turn_on",
                        {},
                        target={"entity_id": script},
                        blocking=True,
                        context=context,
                    )
                    for i in range(6):
                        await asyncio.sleep(1)
                        if blocked := await self._blocked(context):
                            raise TVError(blocked)
                        try:
                            await tv.request("health")
                            break
                        except TVError as retry:
                            if str(retry) != "cannot_connect" or i == 5:
                                raise
            if blocked := await self._blocked(context):
                raise TVError(blocked)
        src = None
        if notice.camera:
            cam = self.hass.states.get(notice.camera)
            token = cam.attributes.get("access_token") if cam else None
            if not token:
                raise TVError("camera_url")
            try:
                base = get_url(self.hass, allow_external=False, allow_cloud=False)
            except NoURLAvailableError:
                raise TVError("camera_url") from None
            route = "camera_proxy_stream" if notice.kind == "live" else "camera_proxy"
            src = f"{base}/api/{route}/{notice.camera}?" + urlencode({"token": token})
        warning = await tv.send(notice, src)
        return "warning" if warning else "accepted"
