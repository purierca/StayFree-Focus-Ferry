"""Usage and notification sensors."""
import json
from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    entities = [Usage(entry)]
    if source := entry.options.get("source"):
        entities.append(Notification(entry, source))
    async_add_entities(entities)
    known = set()

    @callback
    def discover():
        values = (entry.runtime_data.data or {}).get("values", {})
        new = [Metric(entry, key, row) for key, row in values.items() if key not in known]
        known.update(values)
        if new:
            async_add_entities(new)

    entry.async_on_unload(entry.runtime_data.async_add_listener(discover))
    discover()


class Metric(CoordinatorEntity, SensorEntity):
    def __init__(self, entry, key, row):
        super().__init__(entry.runtime_data)
        self.key = key
        self._attr_name = f"Focus Ferry {row[0]}"
        self._attr_unique_id = entry.entry_id + json.dumps(key, ensure_ascii=True)
        self._attr_native_unit_of_measurement = row[2]
        self._attr_entity_registry_enabled_default = key[0] != "source"

    @property
    def row(self):
        return (self.coordinator.data or {}).get("values", {}).get(self.key)

    @property
    def native_value(self):
        if self.row:
            return self.row[1]
        return 0 if self.key[0] in ("app", "source") else None

    @property
    def extra_state_attributes(self):
        return self.row[3] if self.row else {}



class Usage(CoordinatorEntity, SensorEntity):
    _attr_name = "Focus Ferry screen time today"
    _attr_native_unit_of_measurement = "min"

    def __init__(self, entry):
        super().__init__(entry.runtime_data)
        self._attr_unique_id = entry.entry_id + "_minutes"

    @property
    def native_value(self):
        return self.coordinator.data["minutes"] if self.coordinator.data else None

    @property
    def extra_state_attributes(self):
        return {"app_minutes": self.coordinator.data["apps"]} if self.coordinator.data else {}


class Notification(RestoreEntity, SensorEntity):
    _attr_name = "Focus Ferry StayFree notification"
    _attr_should_poll = False

    @property
    def extra_state_attributes(self):
        return {**self._attr_extra_state_attributes, "app_uri": "app://com.burockgames.timeclocker"}

    def __init__(self, entry, source):
        self.source = source
        self._attr_unique_id = entry.entry_id + "_notification"
        self._attr_extra_state_attributes = {"source": source}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        previous = await self.async_get_last_state()
        if previous and previous.attributes.get("source") == self.source and previous.state not in ("unknown", "unavailable"):
            self._attr_native_value = previous.state
            self._attr_extra_state_attributes = {k: previous.attributes.get(k) for k in ("source", "title", "post_time")}
        self.async_on_remove(async_track_state_change_event(self.hass, [self.source], self.changed))
        self.accept(self.hass.states.get(self.source))

    @callback
    def changed(self, event):
        if self.accept(event.data.get("new_state")):
            self.async_write_ha_state()

    def accept(self, state):
        if state is None or state.attributes.get("package") != "com.burockgames.timeclocker":
            return False
        attrs = state.attributes
        self._attr_native_value = str(attrs.get("android.text") or state.state)[:255]
        self._attr_extra_state_attributes = {"source": self.source, "title": attrs.get("android.title"),
                                            "post_time": attrs.get("post_time")}
        return True
