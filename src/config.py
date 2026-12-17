import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = 5 * 1024 * 1024
DEFAULT_LIMITS = {
    "MAX_AGENT_TURNS": 8, "MAX_TOOL_CALLS": 12, "MAX_RUN_SECONDS": 90,
    "MAX_DAILY_LIVE_RUNS": 10, "MAX_RUN_TOKENS": 32000,
}


@dataclass(frozen=True)
class LiveConfig:
    key: str
    model: str
    live: bool
    limits: dict[str, int]


def config(values=None, *, address=None):
    values = values or {}

    def get(name, default=""):
        return os.environ.get(name, values.get(name, default))

    key = str(get("OPENAI_API_KEY")).strip()
    enabled = str(get("ENABLE_LIVE_AI", False)).lower() in ("true", "1")
    # A trusted server startup setting, independent of the request's Host header or role toggle.
    live = bool(key and enabled and address == "127.0.0.1")
    limits = DEFAULT_LIMITS
    if live:
        limits = {name: max(1, int(get(name, value))) for name, value in DEFAULT_LIMITS.items()}
    return LiveConfig(key if live else "", get("OPENAI_MODEL", "gpt-5-mini") or "gpt-5-mini", live, limits)

