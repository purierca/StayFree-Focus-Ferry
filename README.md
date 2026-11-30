# Focus Ferry

Bring StayFree screen time and Android reminders into Home Assistant. Unofficial integration using the paired-device protocol described by [stayfree-mcp](https://github.com/bobby-sills/stayfree-mcp). The upstream interface can change.

## Install and pair

1. In HACS, add `https://github.com/purierca/focus-ferry` as a custom repository of type Integration, download Focus Ferry, and restart Home Assistant.
2. In StayFree, open Manage Devices → Connect Device and generate a pairing code.
3. In Home Assistant, open Settings → Devices & services → Add integration → Focus Ferry and enter the code. Home Assistant keeps the device identity and group key locally. To revoke access, remove Focus Ferry from StayFree’s device list.

## Screen time

The screen time today sensor reports minutes since local midnight, polling every minute. It merges overlapping sessions on each device and adds minutes across devices. Its app_minutes attribute maps app identifiers and websites to minutes. Only uploaded sessions are visible. Each phone’s sync cadence determines the actual delay.

## See StayFree notifications on Android

In the HA Android app, open Settings → Companion app → Manage sensors → Last notification. Enable it, grant notification access, select StayFree in the allow list, and enable notification attributes. After the first reminder, open Focus Ferry’s integration options in HA and select the phone’s Last notification entity. The new sensor holds the latest StayFree message, title and post_time across restarts. Trigger on changes to post_time to catch repeated reminders with identical text. This path works while StayFree cloud sync is offline. To open StayFree from a Companion App notification action, use URI `app://com.burockgames.timeclocker`.
