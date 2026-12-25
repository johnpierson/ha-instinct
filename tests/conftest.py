"""Test harness for Instinct.

If Home Assistant is installed, the real modules are used. Otherwise a minimal
stand-in for the handful of HA names the integration imports is registered so
the engine's pure logic can be unit-tested without a full HA install.
"""

from __future__ import annotations

import sys
import types
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:  # pragma: no cover - depends on environment
    import homeassistant.core  # noqa: F401
except ImportError:  # pragma: no cover - depends on environment

    def _mod(name: str) -> types.ModuleType:
        mod = types.ModuleType(name)
        sys.modules[name] = mod
        return mod

    ha = _mod("homeassistant")
    core = _mod("homeassistant.core")
    core.HomeAssistant = object
    core.ServiceCall = object
    core.callback = lambda func: func

    const = _mod("homeassistant.const")
    const.EVENT_STATE_CHANGED = "state_changed"

    util = _mod("homeassistant.util")
    dt = _mod("homeassistant.util.dt")
    dt.now = lambda: datetime.now(timezone.utc)
    dt.as_local = lambda value: value
    dt.utc_from_timestamp = lambda ts: datetime.fromtimestamp(ts, timezone.utc)
    util.dt = dt

    components = _mod("homeassistant.components")
    webhook = _mod("homeassistant.components.webhook")
    components.webhook = webhook

    config_entries = _mod("homeassistant.config_entries")
    config_entries.ConfigEntry = object

    ha.core = core
    ha.const = const
    ha.util = util
    ha.components = components
    ha.config_entries = config_entries
