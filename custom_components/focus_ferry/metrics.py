"""Convert StayFree sessions into daily sensor values."""
from collections import defaultdict

PLATFORMS = {"android_apps": "Android", "ios_apps": "iOS", "mac_apps": "macOS",
             "windows_apps": "Windows", "linux_apps": "Linux", "websites": "Web"}


def summarize(raw, start, end, config, brands):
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
    catalog = {str(brand["brand_id"]): brand for brand in brands}
    categories = {}
    names = {str(item["id"]): item["name"] for item in config.get("user_category_types", [])}
    for category in config.get("categories", []):
        cid = str(category["id"])
        targets = targets_for(category, catalog)
        categories[cid] = targets
        name = names.get(cid) or category.get("name") or cid
        used = matched_minutes(targets, scoped)
        values["category", cid] = (f"{name} category", used, "min", {})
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

    
def targets_for(spec, catalog):
    """Expand explicit StayFree app, website and brand membership."""
    targets = set()
    def add(platform, members):
        for member in members:
            name = member.lower().removeprefix("www.") if platform == "Web" else member
            targets.add((platform, name))

    add("Web", spec.get("websites", []))
    add("Android", spec.get("android_apps", []))
    add("Desktop", spec.get("desktop_apps", []))
    for brand_id in spec.get("brands", []):
        brand = catalog.get(str(brand_id))
        if brand is None:
            return None
        add("Web", brand.get("websites", []))
        add("Android", [item["id"] for item in brand.get("android_apps", [])])
        for item in brand.get("desktop_apps") or []:
            add("Desktop", [item["name"], *(item.get("alternative_names") or [])])
            if item.get("reg_exps"):
                # A name-only match could undercount this brand.
                return None
    return targets


def matched_minutes(targets, scoped):
    if targets is None:
        return None
    devices = defaultdict(list)
    for (platform, app, device), intervals in scoped.items():
        if platform in ("Windows", "macOS", "Linux"):
            platform = "Desktop"
        if platform == "Web":
            app = app.lower().removeprefix("www.")
        if (platform, app) in targets:
            devices[device].extend(intervals)
    return minutes(devices)
