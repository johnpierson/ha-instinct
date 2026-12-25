"""The always-on observation listener must log only real on/off changes."""

from datetime import datetime, timezone
from types import SimpleNamespace

from custom_components.instinct.engine import InstinctEngine

T0 = datetime(2026, 1, 5, 7, 0, tzinfo=timezone.utc)


class _Bus:
    def __init__(self):
        self.listener = None

    def async_listen(self, event_type, listener):
        self.listener = listener
        return lambda: None


class _Hass:
    def __init__(self):
        self.bus = _Bus()
        self.config = SimpleNamespace(path=lambda name: name)
        self.jobs = []

    def async_add_executor_job(self, func, *args):
        self.jobs.append(args)


def _state(value):
    return SimpleNamespace(
        state=value, last_changed=T0, context=SimpleNamespace(user_id="u1", parent_id=None)
    )


def _listener():
    hass = _Hass()
    engine = InstinctEngine(hass, SimpleNamespace(options={}, data={}))
    engine._start_observing()
    return hass


def _fire(hass, eid, old, new):
    hass.bus.listener(
        SimpleNamespace(
            data={
                "entity_id": eid,
                "old_state": _state(old) if old is not None else None,
                "new_state": _state(new),
            }
        )
    )


def test_real_transition_is_logged():
    hass = _listener()
    _fire(hass, "light.hall", "off", "on")
    assert [job[1:3] for job in hass.jobs] == [("light.hall", "turn_on")]


def test_attribute_only_updates_are_not_logged():
    hass = _listener()
    _fire(hass, "light.hall", "on", "on")  # brightness change
    _fire(hass, "media_player.tv", "playing", "playing")  # position update
    _fire(hass, "light.hall", "off", "off")
    assert hass.jobs == []


def test_entity_added_without_previous_state_is_not_logged():
    hass = _listener()
    _fire(hass, "light.hall", None, "on")  # entity added / HA start
    assert hass.jobs == []
