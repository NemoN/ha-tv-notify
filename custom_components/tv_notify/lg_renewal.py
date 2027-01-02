"""Opt-in Developer Mode requests for a single LG graphics receiver."""

import asyncio

from homeassistant.components import persistent_notification
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import (
    async_track_entity_registry_updated_event,
    async_track_point_in_utc_time,
    async_track_state_change_event,
)
from homeassistant.helpers.storage import Store

from . import destinations, lg_session, webos
from .lg_session import HOUR, WEEK
from .lg_session import iso as _iso
from .protocol import DOMAIN

RETRY = 6 * HOUR
SETTLE = 15
HOME_APPS = ("com.webos.app.home", "com.webos.app.fullhome", webos.DEVELOPER_MODE)


def history(hass, entry_id):
    """Only local timestamps and outcome codes, keyed to this configuration."""
    return Store(hass, 1, f"{DOMAIN}.lg_{entry_id}")


def _now():
    return lg_session.now()


class Renewal:
    """One timer per enabled TV. State changes can bring forward a deferred check."""

    def __init__(self, receiver):
        self.receiver = receiver
        self.hass = receiver.hass
        self.enabled = receiver.cfg.get("lg_auto_extend") is True
        self.monitor = receiver.monitor
        self.store = history(self.hass, receiver.unique_id)
        self.warning_id = f"{DOMAIN}_lg_{receiver.unique_id}"
        self.lock = asyncio.Lock()
        self.data = {}
        self.status = "manual"
        self.warning = None
        self._timer = None
        self._watchers = []
        self._player = None
        self._home_since = None
        self._check_again = 0

    @property
    def attributes(self):
        data = self.data
        return {
            "automatic": self.enabled,
            "status": self.status,
            "last_attempt": _iso(data.get("last_attempt")),
            "last_result": data.get("last_result"),
            "last_accepted": _iso(data.get("last_accepted")),
            "next_attempt": _iso(self._due()) if self.enabled else None,
            "failures": data.get("failures", 0),
            "warning": bool(self.warning),
            **(
                {"online": self.monitor.public(_now()), "warning_reason": self.warning}
                if self.monitor
                else {}
            ),
        }

    def _due(self):
        due = self.monitor.next_request(_now()) if self.monitor else self.data["due"]
        return max(due, self.data.get("retry", 0)) if due is not None else None

    def _target(self):
        return destinations.resolve(self.hass, self.receiver.cfg)

    def _blocked(self, target, *, manual=False):
        if not target:
            return "missing_target"
        state = self.hass.states.get(target.entity_id)
        if not state or state.attributes.get("restored"):
            return "unknown"
        if state.state in ("off", "standby"):
            return "off"
        if state.state in ("unknown", "unavailable"):
            return "unknown"
        if state.state not in ("on", "idle"):
            return "busy"
        if not manual and state.attributes.get("app_id") not in HOME_APPS:
            return "waiting_home"
        return None

    async def async_start(self):
        saved = await self.store.async_load()
        key = self.receiver.cfg["destination_id"]
        if (
            isinstance(saved, dict)
            and saved.get("destination_id") == key
            and isinstance(saved.get("due"), (int, float))
        ):
            self.data = saved
        else:
            self.data = {"destination_id": key, "due": _now()}
        stored = self.data.pop("monitor", None)
        switched = bool(self.monitor) != bool(stored) or (
            self.monitor
            and stored
            and stored.get("binding") != self.receiver.cfg["lg_binding"]
        )
        changed = self.enabled != self.data.get("automatic", False)
        if changed or switched:
            # Time spent opted out is never counted towards a missed request.
            due = max(_now(), self.data.get("last_accepted", 0) + WEEK)
            self.data.update(automatic=self.enabled, due=due, retry=0, failures=0)
        if self.monitor:
            self.monitor.start(self.receiver.cfg, stored, _now())
            self.data["monitor"] = self.monitor.data
            self.monitor.publish()
        if self.monitor or changed or switched:
            await self.store.async_save(self.data.copy())
        self._schedule(publish=False)

    async def async_stop(self):
        """The receiver marks itself inactive first. Drain any in-flight call."""
        self._cancel_timer()
        self._unwatch()
        if self.warning:
            persistent_notification.async_dismiss(self.hass, self.warning_id)
        async with self.lock:
            if self.monitor:
                self.monitor.stop()

    def _cancel_timer(self):
        if self._timer:
            self._timer()
            self._timer = None

    def _unwatch(self):
        for unsubscribe in self._watchers:
            unsubscribe()
        self._watchers.clear()
        self._player = self._home_since = None

    @callback
    def _changed(self, event):
        if not self.lock.locked():
            self._schedule()

    def _watch(self, target):
        player = target.entity_id if target else None
        if player == self._player:
            return
        self._unwatch()
        self._player = player
        if player:
            self._watchers = [
                async_track_state_change_event(self.hass, player, self._changed),
                async_track_entity_registry_updated_event(
                    self.hass, player, self._changed
                ),
            ]

    def _warning(self, now):
        overdue = now >= self.data["due"] + WEEK
        reason = (
            self.monitor.warning(now)
            if self.monitor
            else ("weekly" if self.data.get("failures", 0) >= 3 or overdue else None)
        )
        if self.warning == reason:
            return
        self.warning = reason
        if not reason:
            persistent_notification.async_dismiss(self.hass, self.warning_id)
            return
        german = self.hass.config.language == "de"
        if self.monitor:
            if german:
                message = {
                    "expired": "Die zuletzt gemeldete Laufzeit ist abgelaufen. Prüfe Developer Mode am LG-Fernseher und aktiviere ihn bei Bedarf erneut.",
                    "urgent": "Weniger als 72 Stunden verbleiben. Prüfe „Remain Session“ in Developer Mode am LG-Fernseher und wähle vor Ablauf „EXTEND“.",
                    "check_time": "Die LG-Restlaufzeit ist nicht verlässlich abrufbar. Prüfe „Remain Session“ am LG-Fernseher und die Online-Abfrage in TV Notify.",
                }[reason]
            else:
                message = {
                    "expired": "The last reported session has expired. Check Developer Mode on the LG TV and re-enable it if necessary.",
                    "urgent": "Less than 72 hours remain. Check Remain Session in Developer Mode on the LG TV and select EXTEND before it expires.",
                    "check_time": "LG session time cannot be verified. Check Remain Session on your LG TV and the online check in TV Notify.",
                }[reason]
        elif german:
            message = (
                "Seit mindestens sieben Tagen ist eine Anfrage überfällig."
                if overdue
                else "Drei Anfragen zur Verlängerung sind fehlgeschlagen."
            )
            message += (
                " Öffne am LG-Fernseher Developer Mode und prüfe „Remain Session“. "
                "Wähle vor Ablauf „EXTEND“. TV Notify versucht es erneut, "
                "sobald die LG-Startseite erkannt wird."
            )
        else:
            message = (
                "A request is at least seven days overdue."
                if overdue
                else "Three extension requests failed."
            )
            message += (
                " Open Developer Mode on the LG TV and check Remain Session. "
                "Select EXTEND before it expires. TV Notify will retry "
                "when it detects the LG home screen."
            )
        persistent_notification.async_create(
            self.hass,
            message,
            f"TV Notify · LG Developer Mode · {self.receiver.key}",
            self.warning_id,
        )

    @callback
    def _schedule(self, *, publish=True):
        if not self.receiver.active or not (self.enabled or self.monitor):
            return
        before = (self.status, self.warning, self._player)
        self._cancel_timer()
        now = _now()
        target = self._target()
        if self.enabled:
            self._watch(target)
        self._warning(now)
        blocked = self._blocked(target)
        due = self._due()
        if not self.enabled or due is None:
            self._home_since = None
            when = self.monitor.next_event(now)
            if self.monitor.pending:
                self.status = "verifying"
            elif not self.monitor.fresh(now):
                self.status = "missing_reading"
            elif not self.monitor.remaining(now):
                self.status = "expired"
            else:
                self.status = "monitoring"
        elif now < due:
            self._home_since = None
            self.status = "retry" if self.data.get("retry") == due else "scheduled"
            when = due
        elif blocked:
            self._home_since = None
            self._check_again = 0
            self.status = blocked
            # Also covers a lost registry entry or a TV left off for days.
            when = now + HOUR
        elif now < self._check_again:
            # A different app was in front when the TV answered. Give its
            # subscription time to catch up without polling during playback.
            self.status = "waiting_home"
            when = self._check_again
        else:
            self._home_since = self._home_since or now
            self.status = "pending"
            when = max(now, self._home_since + SETTLE)
        if self.monitor:
            when = min(when, self.monitor.next_event(now))
        self._timer = async_track_point_in_utc_time(
            self.hass, self._tick, lg_session.timestamp(max(now, when))
        )
        if publish and before != (self.status, self.warning, self._player):
            self.receiver.async_write_ha_state()

    async def _tick(self, _time):
        self._timer = None
        if self.monitor and self.monitor.next_check <= _now():
            await self.async_refresh()
        elif self.enabled:
            await self.async_request()
        else:
            self._finish()

    def _finish(self):
        if self.receiver.active:
            self._schedule(publish=False)
            if self.monitor:
                self.monitor.publish()
            self.receiver.async_write_ha_state()

    async def async_refresh(self, *, manual=False):
        """One read per TV for all entities, also when the TV is in standby."""
        monitor = self.monitor
        if not self.receiver.active or not monitor:
            return "inactive"
        if self.lock.locked():
            return "in_progress"
        if manual and monitor.pending:
            return "verifying"
        if manual and _now() - monitor.data.get("attempted", 0) < 60:
            return "recent"
        async with self.lock:
            self._cancel_timer()
            self._home_since = None
            monitor.checking = True
            self.receiver.async_write_ha_state()
            try:
                seconds = error = None
                try:
                    if not self._target():
                        raise lg_session.Unavailable("missing_target")
                    seconds = await lg_session.read_seconds(
                        self.hass, self.receiver.cfg["lg_token"]
                    )
                except lg_session.Unavailable as err:
                    error = str(err)
                if not self.receiver.active:
                    return "inactive"
                if not self._target():
                    error = "missing_target"
                now = _now()
                outcome = monitor.record(now, seconds, error=error)
                if outcome in ("unchanged", "unverified"):
                    self.data["failures"] = self.data.get("failures", 0) + 1
                elif not error and (seconds >= WEEK or outcome == "confirmed"):
                    self.data["failures"] = 0
                    if seconds >= WEEK:
                        self.data["retry"] = 0
                await self.store.async_save(self.data.copy())
                return error or "updated"
            finally:
                monitor.checking = False
                self._finish()

    async def async_request(self, *, manual=False, context=None):
        """Coalesce simultaneous requests. Never queue a manual request."""
        if not self.receiver.active or (not manual and not self.enabled):
            return "inactive"
        if self.lock.locked():
            return "in_progress"
        async with self.lock:
            try:
                return await self._request(manual, context)
            finally:
                self._finish()

    async def _request(self, manual, context):
        now = _now()
        if self.monitor:
            if self.monitor.pending:
                return "verifying"
            if self.monitor.remaining(now) == 0:
                return "expired"
        target = self._target()
        if blocked := self._blocked(target, manual=manual):
            return blocked
        if manual:
            if now - self.data.get("last_attempt", 0) < 60:
                return "recent"
        elif (
            (due := self._due()) is None
            or now < due
            or now < self._check_again
            or self._home_since is None
            or now < self._home_since + SETTLE
            or target.entity_id != self._player
        ):
            return "pending"

        self._cancel_timer()
        self._home_since = None
        self.status = "requesting"
        self.receiver.async_write_ha_state()
        try:
            has_command = self.hass.services.has_service("webostv", "command")
            foreground = None
            if has_command and not manual:
                foreground = await webos.foreground(self.hass, target)
            if not self.receiver.active or self._target() != target:
                return "missing_target"
            if blocked := self._blocked(target, manual=manual):
                return blocked
            if (
                not manual
                and self.monitor
                and self.monitor.next_request(_now()) is None
            ):
                return "missing_reading"
            if not has_command:
                result = "no_command"
            elif not manual and foreground not in HOME_APPS:
                if isinstance(foreground, str) and foreground:
                    self._check_again = _now() + HOUR
                    return "waiting_home"
                result = "unverified_home"
            elif await webos.extend(self.hass, target, context):
                result = "requested"
            else:
                result = "rejected"
        except ServiceValidationError:
            if manual:
                raise
            result = "rejected"
        except HomeAssistantError:
            result = "uncertain"
        finally:
            self.status = "manual"

        now = _now()
        self.data.update(last_attempt=now, last_result=result)
        if result == "requested":
            self.data.update(last_accepted=now, due=now + WEEK)
            if self.monitor:
                self.monitor.accepted(now)
                self.data["retry"] = now + RETRY
            else:
                self.data.update(failures=0, retry=0)
        else:
            self.data.update(
                failures=self.data.get("failures", 0) + 1,
                due=min(self.data["due"], now),
                retry=now + RETRY,
            )
        await self.store.async_save(self.data.copy())
        return result
