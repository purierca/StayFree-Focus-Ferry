"""Convert StayFree sessions into daily sensor values."""
from collections import defaultdict

PLATFORMS = {"android_apps": "Android", "ios_apps": "iOS", "mac_apps": "macOS",
             "windows_apps": "Windows", "linux_apps": "Linux", "websites": "Web"}


def summarize(raw, start, end):
    devices = defaultdict(list)
    apps = defaultdict(lambda: defaultdict(list))
    scoped = defaultdict(list)
    for field, platform in PLATFORMS.items():
        for app, record in raw.get(field, {}).items():
            for row in record.get("sessions", []):
                left = max(start, row["timestamp"])
                right = min(end, row["timestamp"] + row["duration"])
                if right <= left:
                    continue
                device = row["install_id"]
                devices[device].append((left, right))
                apps[app][device].append((left, right))
                scoped[platform, app, device].append((left, right))
    values = {}
    for app, rows in apps.items():
        values["app", app] = (app, minutes(rows), "min", {})
    for (platform, app, device), rows in scoped.items():
        values["source", platform, app, device] = (
            f"{app} · {platform} · {device}", minutes({device: rows}), "min", {"source": device}
        )
    return {"minutes": minutes(devices), "apps": {app: minutes(rows) for app, rows in apps.items()},
            "values": values}
    
def minutes(devices):
    seconds = 0
    for intervals in devices.values():
        previous_end = 0
        for left, right in sorted(intervals):
            seconds += max(0, right - max(left, previous_end))
            previous_end = max(previous_end, right)
    return round(seconds / 60, 2)
