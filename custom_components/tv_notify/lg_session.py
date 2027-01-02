"""Opt-in, read-only LG Developer Mode status. No account login or device access."""

import asyncio
import json
import re
from datetime import UTC, datetime

import aiohttp
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.util import dt as dt_util

CHECK_URL = "https://developer.lge.com/secure/CheckDevModeSession.dev"
HOUR = 3600
POLL = 6 * HOUR
MAX_AGE = 2 * POLL
WEEK = 168 * HOUR
URGENT = 72 * HOUR
VERIFY_DELAY = 60
VERIFY_RETRY = 300
VERIFY_WINDOW = 900
# Allow for time spent in transit and for clocks rounding to minutes.
MIN_GAIN = 60
MAX_SECONDS = 1000 * HOUR
MAX_BODY = 8192
TOKEN = re.compile(r"[A-Za-z0-9._~+/\-=]{8,1024}")
DURATION = re.compile(r"([0-9]{1,4}):([0-5][0-9]):([0-5][0-9])")


def now():
    return dt_util.utcnow().timestamp()


def timestamp(value):
    return datetime.fromtimestamp(value, UTC) if value is not None else None


def iso(value):
    # Match the native HA timestamp sensor's precision, also on real clocks.
    return timestamp(value).isoformat(timespec="seconds") if value is not None else None


class Unavailable(Exception):
    """Only a public error code may leave the HTTP client."""


def parse_seconds(body):
    """An HTTP success without a valid duration is not a reading."""
    if not isinstance(body, dict):
        raise Unavailable("invalid_response")
    if body.get("result") != "success" or str(body.get("errorCode", 200)) != "200":
        raise Unavailable("denied")
    value = body.get("errorMsg")
    match = DURATION.fullmatch(value.strip()) if isinstance(value, str) else None
    if not match:
        raise Unavailable("invalid_response")
    hours, minutes, seconds = map(int, match.groups())
    total = hours * HOUR + minutes * 60 + seconds
    if total > MAX_SECONDS:
        raise Unavailable("invalid_response")
    return total


async def read_seconds(hass, token):
    """Use only the configured owner's status credential, only with LG."""
    if not isinstance(token, str) or not TOKEN.fullmatch(token):
        raise Unavailable("denied")
    session = async_create_clientsession(
        hass, auto_cleanup=False, cookie_jar=aiohttp.DummyCookieJar()
    )
    try:
        async with (
            asyncio.timeout(10),
            session.get(
                CHECK_URL,
                params={"sessionToken": token},
                headers={"Accept-Encoding": "identity", "Cache-Control": "no-store"},
                allow_redirects=False,
                auto_decompress=False,
            ) as response,
        ):
            if response.status in (401, 403):
                raise Unavailable("denied")
            if response.status != 200:
                raise Unavailable("unreachable")
            body = bytearray()
            async for chunk in response.content.iter_chunked(1024):
                body.extend(chunk)
                if len(body) > MAX_BODY:
                    raise Unavailable("invalid_response")
            return parse_seconds(json.loads(body.decode("utf-8-sig")))
    except Unavailable:
        raise
    except (ValueError, RecursionError):
        raise Unavailable("invalid_response") from None
    except Exception:  # noqa: BLE001 - client errors can contain the full request URL
        raise Unavailable("unreachable") from None
    finally:
        session.detach()


class Monitor:
    """One clock and one observation shared by all four entities for one TV."""

    def __init__(self):
        self.data = {}
        self.listeners = set()
        self.active = False
        self.checking = False

    @callback
    def subscribe(self, listener):
        self.listeners.add(listener)
        return lambda: self.listeners.discard(listener)

    @callback
    def publish(self):
        for listener in tuple(self.listeners):
            listener()

    def start(self, cfg, saved, at):
        # A new credential or TV must never inherit someone else's dates.
        if isinstance(saved, dict) and saved.get("binding") == cfg["lg_binding"]:
            self.data = saved
        else:
            self.data = {"binding": cfg["lg_binding"]}
        self.active = True
        first = cfg.get("lg_sample")
        if (
            first
            and not self.pending
            and first["at"] > self.data.get("attempted", 0)
            and 0 <= at - first["at"] < POLL
        ):
            self.record(first["at"], first["seconds"])
        if self.data.get("attempted", 0) > at:
            self.data["next_check"] = at

    def stop(self):
        self.active = False
        self.publish()

    @property
    def next_check(self):
        return self.data.get("next_check", 0)

    @property
    def pending(self):
        return self.data.get("pending")

    def fresh(self, at):
        checked = self.data.get("checked")
        return (
            self.active
            and not self.data.get("error")
            and checked is not None
            and 0 <= at - checked < MAX_AGE
        )

    def remaining(self, at):
        if self.fresh(at):
            return max(0, self.data["expires"] - at)
        return None

    def next_request(self, at):
        """Strictly below 168 hours, only with a non-expired verified reading."""
        if self.pending or not self.remaining(at):
            return None
        return self.data["expires"] - WEEK + 1

    def next_event(self, at):
        """Cover both thresholds and expiry, including when a TV is turned off."""
        times = [self.next_check]
        expiry = self.data.get("expires")
        # Even during an outage, warn when the last known deadline is near.
        if expiry is not None and expiry - URGENT + 1 > at:
            times.append(expiry - URGENT + 1)
        if self.fresh(at):
            times.extend(t for t in (expiry - WEEK + 1, expiry) if t > at)
        return min(times)

    def accepted(self, at):
        data = self.data
        data["pending"] = {
            "at": at,
            "before": data.get("expires") if self.fresh(at) else None,
            "previous_seconds": data["expires"] - data["checked"]
            if self.fresh(at)
            else None,
            "checks": 0,
        }
        data.update(verification="pending", next_check=at + VERIFY_DELAY)

    def record(self, at, seconds=None, *, error=None):
        """Compare absolute deadlines. A successful launch is only a request."""
        data = self.data
        data.update(attempted=at, next_check=at + POLL, error=error)
        if error:
            data["errors"] = data.get("errors", 0) + 1
        else:
            data.update(checked=at, expires=at + seconds, errors=0)
        pending = self.pending
        if not pending:
            return None
        before = pending["before"]
        if not 0 <= at - pending["at"] <= VERIFY_WINDOW:
            # A change after a long HA outage could be an unrelated extension.
            outcome = "unverified"
        elif (
            not error
            and before is not None
            and data["expires"] > before + MIN_GAIN
            # A cached copy of the previous duration is not proof of an extension.
            and seconds > pending.get("previous_seconds", before - pending["at"])
        ):
            data["last_confirmed"] = pending["at"]
            outcome = "confirmed"
        elif not error and before is None:
            outcome = "no_baseline"
        elif pending["checks"] == 0:
            pending["checks"] += 1
            data["next_check"] = at + VERIFY_RETRY
            return "pending"
        else:
            outcome = "unverified" if error else "unchanged"
        data.pop("pending")
        data["verification"] = outcome
        return outcome

    def warning(self, at):
        """Keep an urgent warning through a failed read or an unverified launch."""
        data = self.data
        expiry = data.get("expires")
        if expiry is not None and expiry - at < URGENT:
            if self.fresh(at) and expiry <= at:
                return "expired"
            return "urgent" if self.fresh(at) else "check_time"
        if data.get("errors", 0) >= 3 or data.get("error") in (
            "denied",
            "missing_target",
        ):
            return "check_time"
        return None

    def public(self, at):
        """No config data, request identifiers or response strings in HA states."""
        data = self.data
        return {
            "available": self.fresh(at),
            "checked_at": iso(data.get("checked")),
            "expires_at": iso(data.get("expires")) if self.fresh(at) else None,
            "last_confirmed": iso(data.get("last_confirmed")),
            "next_check": iso(self.next_check) if self.next_check else None,
            "error": data.get("error"),
            "verification": data.get("verification"),
            "checking": self.checking,
        }


class StatusEntity:
    """Shared identity, translations and notifications for LG diagnostics."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry, key):
        self.monitor = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_translation_placeholders = {"receiver": entry.title}
        self._suggested = f"{entry.data['receiver']}_{key}"

    @property
    def suggested_object_id(self):
        return self._suggested

    @property
    def available(self):
        return self.monitor.fresh(now())

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.monitor.subscribe(self.async_write_ha_state))
