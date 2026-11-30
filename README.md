# Focus Ferry

Bring StayFree screen time, synced limits and Android reminders into Home Assistant. Use a remaining-time sensor to trigger an automation when a daily budget falls below five minutes.

## Install

1. [Add Focus Ferry to HACS / Marketplace](https://my.home-assistant.io/redirect/hacs_repository/?owner=purierca&repository=StayFree-Focus-Ferry&category=integration). Alternatively, open **Custom repositories**, paste `https://github.com/purierca/StayFree-Focus-Ferry`, and select **Integration**.
2. Download **Focus Ferry** and restart Home Assistant.
3. Open **Settings → Devices & services → Add integration → Focus Ferry**.

Requires Home Assistant 2026.4 or later. Installation uses the custom repository.

## Pair your StayFree group

1. On a device already linked to your group, open StayFree’s **Manage Devices → Connect Device** and generate a six-digit code.
2. Enter the code in Home Assistant. Focus Ferry registers a new device named **Focus Ferry** and joins the group.
3. Check the device list in StayFree. To revoke access later, remove **Focus Ferry** there.

StayFree supplies the code on the existing device. This flow requires no email address or password. Home Assistant stores the device identity and group credential locally.

## Sensors

| Sensor | What it reports |
| --- | --- |
| Screen time today | Minutes across devices since the StayFree daily reset. Overlapping sessions on one device count once. |
| App or website | Daily minutes for each observed identifier. |
| App or website by source | Minutes for one identifier on one installation and platform. Enable the desired entities in the entity registry. |
| Category | Daily minutes for the synced members of a StayFree category. |
| Rule | Rule type, enabled flag, synced targets and schedule fields where present. |
| Daily limit | Configured minutes for a time-based daily rule. |
| Remaining | Daily limit minus uploaded usage for the rule’s targets, down to zero. Disabled rules or unresolved targets show unknown. |
| StayFree notification | Latest Android reminder, including its title, posting time and app link. Optional setup below. |

Usage refreshes every minute. A device can upload sessions later, so a balance can change after the app closes. Remaining time describes the daily budget. Scheduled blocks, session limits and launch-count rules expose their configuration. Category totals cover memberships returned by sync. Source labels identify StayFree installations.

### Android notifications

1. On the phone, open Home Assistant **Settings → Companion app → Manage sensors → Last notification**.
2. Grant notification access, add **StayFree** to the allow list and enable notification attributes. Wait for a StayFree reminder.
3. In Home Assistant, open **Focus Ferry → Configure** and select the phone’s **Last notification** entity.

Trigger an automation on the sensor’s `post_time` attribute to catch consecutive reminders with identical text. Its `app_uri` attribute opens StayFree from an Android Companion notification action.

### Try an automation

In the automation editor, add a **Numeric state** trigger. Select a Focus Ferry **remaining** sensor and set **Below** to **5**. Add a phone notification as the action. The trigger fires when a synced update crosses the threshold.

## About

Focus Ferry uses StayFree’s unofficial device-sync interface. Pairing and uploads depend on StayFree’s service. [StayFree device guide](https://userguide.stayfreeapps.com/settings/manage-devices) · [Protocol reference and attribution](https://github.com/bobby-sills/stayfree-mcp)
