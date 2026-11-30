"""StayFree device sync using the protocol documented by stayfree-mcp."""
from .metrics import summarize
from datetime import datetime, time, timedelta

import aiohttp
from homeassistant.util import dt as dt_util


class SyncError(Exception):
    """An upstream failure safe to display without credential-bearing URLs."""


async def request(session, method, path, params=None, body=None):
    try:
        async with session.request(
            method, "https://api.stayfreeapps.com/v1/" + path,
            params=params, json=body, headers={"Panel-Client": "StayFree Extension"},
            timeout=aiohttp.ClientTimeout(total=15), allow_redirects=False,
        ) as response:
            if not 200 <= response.status < 300:
                raise SyncError(f"StayFree returned HTTP {response.status}")
            if method == "GET":
                return await response.json()
    except (aiohttp.ClientError, TimeoutError, ValueError):
        raise SyncError("StayFree connection or response error") from None


async def pair(session, identity, timezone, code):
    await request(session, "POST", "web/upload", body={
        "app_id": "elfaihghhjjoknimpccccmkioofjjfkf", "install_id": identity,
        "time_zone": timezone, "device_name": "Focus Ferry",
        "device_type": "Home Assistant", "websites": {},
    })
    params = {"install_id": identity}
    # Check first so a retry after a lost validation response can recover.
    try:
        group = await request(session, "GET", "sync/pairing/check", params)
    except SyncError as err:
        if str(err) != "StayFree returned HTTP 404":
            raise
        group = None
    if not group or not group.get("key"):
        await request(session, "POST", "sync/pairing/validate", {**params, "code": code})
        group = await request(session, "GET", "sync/pairing/check", params)
    if not isinstance(group, dict) or not group.get("key"):
        raise SyncError("Pairing incomplete")
    return group["key"]


async def usage(session, data):
    now = dt_util.utcnow()
    config = await request(session, "GET", "sync/config", {"key": data["key"]})
    local = dt_util.as_local(now)
    hour = config.get("daily_reset_time", 0)
    reset = datetime.combine(local.date(), time(int(hour)), local.tzinfo)
    if local < reset:
        reset -= timedelta(days=1)
    midnight = reset.astimezone(now.tzinfo)
    needs_brands = any(c.get("brands") for c in config.get("categories", [])) or any(
        r.get("brand_ids") for r in config.get("generic_usage_limits", [])
    )
    brands = []
    if needs_brands:
        brands = await request(session, "GET", "brands", {"install_id": data["install_id"]})
    raw = await request(session, "GET", "sync/devices/sessions", {
        "key": data["key"], "install_id": data["install_id"],
        "start_time": (midnight - timedelta(days=1)).isoformat(),
        "end_time": now.isoformat(),
    })
    return summarize(raw, midnight.timestamp(), now.timestamp(), config, brands)
