"""Local Tizen transport. Never propagate response bodies or URLs to traces."""

import asyncio

import aiohttp


class TVError(Exception):
    pass


class Tizen:
    def __init__(self, session, host, token):
        self.session = session
        self.base = f"http://{host}:9123/"
        self.headers = {"Authorization": "Bearer " + token}

    async def request(self, route, payload=None):
        try:
            async with self.session.request(
                "POST" if payload is not None else "GET",
                self.base + route,
                headers=self.headers,
                json=payload,
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=10 if route == "notify" else 3),
            ) as response:
                if response.status in (401, 403):
                    raise TVError("invalid_auth")
                if route == "update" and response.status == 404:
                    return {"closed": True}
                if response.status != 200:
                    raise TVError("rejected")
                data = await response.json(content_type=None)
                if not isinstance(data, dict) or data.get("ok") is not True:
                    raise TVError("rejected")
                return data
        except (aiohttp.ClientError, TimeoutError, ValueError):
            raise TVError("cannot_connect") from None

    async def send(self, notice, src):
        response = await self.request("notify", notice.tizen(src))
        if notice.confirm:
            # Interactive notes have a 600s cap on creation. Update never reopens a dismissed note.
            for attempt in range(3):
                try:
                    await self.request(
                        "update", {"id": notice.key, "nodes": {}, "duration": 0}
                    )
                    break
                except TVError:
                    if attempt == 2:
                        raise TVError("timer") from None
                    await asyncio.sleep(0.2)
        return bool(response.get("warnings"))
