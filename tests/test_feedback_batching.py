"""Feedback is applied per candidate but read from the DB once per press."""

import asyncio
import sqlite3
from datetime import datetime, timezone
from types import SimpleNamespace

from custom_components.instinct import engine as engine_mod
from custom_components.instinct.engine import InstinctEngine

NOW = datetime(2026, 1, 5, 7, 0, tzinfo=timezone.utc)  # Monday 07:00
CTX = "wd:07"
ENTITIES = [f"light.l{i}" for i in range(20)]


class _Hass:
    def __init__(self, tmp_path):
        self.config = SimpleNamespace(path=lambda name: str(tmp_path / name))
        self.states = SimpleNamespace(
            get=lambda eid: SimpleNamespace(state="off", attributes={})
        )

    async def async_add_executor_job(self, func, *args):
        return func(*args)


def _engine(tmp_path, monkeypatch):
    engine = InstinctEngine(
        _Hass(tmp_path), SimpleNamespace(options={"min_score": 0.0}, data={})
    )
    engine._init_db()
    con = sqlite3.connect(engine.db_path)
    rows = [
        (0, CTX, "light.l0", "turn_on", "confirm"),
        (0, CTX, "light.l0", "turn_on", "confirm"),
        (0, CTX, "light.l1", "turn_on", "reject"),
        (0, CTX, "light.l2", "turn_on", "auto"),
        (0, CTX, "light.l2", "turn_on", "reject"),
        (0, "we:07", "light.l3", "turn_on", "reject"),  # other context
    ]
    con.executemany("INSERT INTO feedback VALUES (?,?,?,?,?)", rows)
    con.commit()
    con.close()

    async def _history(entities, start, end):
        return [(eid, NOW, "turn_on") for eid in ENTITIES]

    monkeypatch.setattr(engine, "_get_history", _history)
    monkeypatch.setattr(engine, "_candidate_entities", lambda: ENTITIES)
    return engine


def test_feedback_scores(tmp_path, monkeypatch):
    engine = _engine(tmp_path, monkeypatch)
    scores = {c.entity_id: c.score for c in asyncio.run(engine._score_candidates(NOW))}
    assert scores["light.l0"] == 1.0 * 1.25 * 1.25
    assert scores["light.l1"] == 0.5
    assert scores["light.l2"] == 1.25 * 0.5
    assert scores["light.l3"] == 1.0  # feedback from another context ignored
    assert scores["light.l9"] == 1.0


def test_confidence(tmp_path, monkeypatch):
    engine = _engine(tmp_path, monkeypatch)
    cands = {c.entity_id: c for c in asyncio.run(engine._score_candidates(NOW))}
    assert engine._confidence(cands["light.l0"]) == (3 / 4, 2)
    assert engine._confidence(cands["light.l2"]) == (2 / 4, 2)
    assert engine._confidence(cands["light.l9"]) == (1 / 2, 0)


def test_one_feedback_query_per_press(tmp_path, monkeypatch):
    engine = _engine(tmp_path, monkeypatch)
    connects = []
    real_connect = sqlite3.connect

    def _counting_connect(*args, **kwargs):
        connects.append(args)
        return real_connect(*args, **kwargs)

    monkeypatch.setattr(engine_mod.sqlite3, "connect", _counting_connect)
    cands = asyncio.run(engine._score_candidates(NOW))
    assert len(cands) == len(ENTITIES)
    assert len(connects) == 1  # was one connection per candidate
    engine._confidence(cands[0])  # reuses the loaded counts
    assert len(connects) == 1
