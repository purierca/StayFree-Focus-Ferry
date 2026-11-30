"""StayFree device sync using the protocol documented by stayfree-mcp."""
from collections import defaultdict
from datetime import timedelta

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
    midnight = dt_util.start_of_local_day().astimezone(now.tzinfo)
    raw = await request(session, "GET", "sync/devices/sessions", {
        "key": data["key"], "install_id": data["install_id"],
        "start_time": (midnight - timedelta(days=1)).isoformat(),
        "end_time": now.isoformat(),
    })
    return summarize(raw, midnight.timestamp(), now.timestamp())


def summarize(raw, start, end):
    devices = defaultdict(list)
    apps = defaultdict(lambda: defaultdict(list))
    for category in ("android_apps", "ios_apps", "mac_apps", "linux_apps", "windows_apps", "websites"):
        for app, record in raw.get(category, {}).items():
            for row in record.get("sessions", []):
                left = max(start, row["timestamp"])
                right = min(end, row["timestamp"] + row["duration"])
                if right > left:
                    interval = (left, right)
                    device = row["install_id"]
                    devices[device].append(interval)
                    apps[app][device].append(interval)
    return {"minutes": minutes(devices), "apps": {app: minutes(rows) for app, rows in apps.items()}}


def minutes(devices):
    seconds = 0
    for intervals in devices.values():
        previous_end = 0
        for left, right in sorted(intervals):
            seconds += max(0, right - max(left, previous_end))
            previous_end = max(previous_end, right)
    return round(seconds / 60, 2)
