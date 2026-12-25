"""_get_history: availability gaps are skipped, real transitions across them kept."""

import asyncio
import sys
import types
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from custom_components.instinct.engine import InstinctEngine

T0 = datetime(2026, 1, 5, 7, 0, tzinfo=timezone.utc)


def _run_history(monkeypatch, states):
    rows = [
        SimpleNamespace(state=s, last_changed=T0 + timedelta(minutes=i))
        for i, s in enumerate(states)
    ]

    class _Recorder:
        async def async_add_executor_job(self, func):
            return func()

    recorder = types.ModuleType("homeassistant.components.recorder")
    recorder.get_instance = lambda hass: _Recorder()
    history = types.ModuleType("homeassistant.components.recorder.history")
    history.get_significant_states = lambda *a, **k: {"light.lamp": rows}
    monkeypatch.setitem(sys.modules, "homeassistant.components.recorder", recorder)
    monkeypatch.setitem(
        sys.modules, "homeassistant.components.recorder.history", history
    )

    hass = SimpleNamespace(config=SimpleNamespace(path=lambda name: name))
    engine = InstinctEngine(hass, SimpleNamespace(options={}, data={}))
    out = asyncio.run(engine._get_history(["light.lamp"], T0, T0))
    return [service for _eid, _ts, service in out]


def test_dropout_and_return_is_not_an_action(monkeypatch):
    assert _run_history(monkeypatch, ["on", "unavailable", "on"]) == []


def test_real_change_across_a_gap_is_kept(monkeypatch):
    assert _run_history(monkeypatch, ["off", "unavailable", "on"]) == ["turn_on"]
    assert _run_history(monkeypatch, ["on", "unknown", "off"]) == ["turn_off"]


def test_plain_transitions(monkeypatch):
    assert _run_history(monkeypatch, ["off", "on", "off"]) == ["turn_on", "turn_off"]
