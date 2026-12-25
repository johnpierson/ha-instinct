"""_execute must call services that exist for the entity's domain."""

import asyncio
from types import SimpleNamespace

from custom_components.instinct.engine import Candidate, InstinctEngine


class _Services:
    def __init__(self):
        self.calls = []

    async def async_call(self, domain, service, data, blocking=False):
        self.calls.append((domain, service, data))


def _engine():
    hass = SimpleNamespace(
        services=_Services(),
        config=SimpleNamespace(path=lambda name: name),
    )
    return InstinctEngine(hass, SimpleNamespace(options={}, data={})), hass


def test_cover_uses_open_and_close_services():
    engine, hass = _engine()
    asyncio.run(engine._execute(Candidate("cover.blinds", "turn_on")))
    asyncio.run(engine._execute(Candidate("cover.blinds", "turn_off")))
    assert hass.services.calls == [
        ("cover", "open_cover", {"entity_id": "cover.blinds"}),
        ("cover", "close_cover", {"entity_id": "cover.blinds"}),
    ]


def test_other_domains_keep_turn_on_off():
    engine, hass = _engine()
    asyncio.run(engine._execute(Candidate("light.hall", "turn_off")))
    asyncio.run(engine._execute(Candidate("media_player.tv", "turn_on")))
    assert hass.services.calls == [
        ("light", "turn_off", {"entity_id": "light.hall"}),
        ("media_player", "turn_on", {"entity_id": "media_player.tv"}),
    ]
