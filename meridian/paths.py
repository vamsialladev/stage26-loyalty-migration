"""Every path the application reads or writes, in one place."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("MERIDIAN_ROOT", Path(__file__).resolve().parents[1]))
CONFIG = ROOT / "config"
CONTRACTS = ROOT / "contracts"
UPSTREAM_FIXTURES = ROOT / "fixtures" / "upstream"
SCENARIO_FIXTURES = ROOT / "fixtures" / "scenarios"


def out_root() -> Path:
    """Where generated files go. Tests point this at a temporary folder."""
    return Path(os.environ.get("MERIDIAN_OUT", ROOT))


def reports(stage: int = 26) -> Path:
    return out_root() / "reports" / f"stage-{stage}"


def exports(stage: int = 26) -> Path:
    return out_root() / "exports" / f"stage-{stage}"


def snapshot(stage: int = 26) -> Path:
    return out_root() / "dist" / f"snapshot-{stage}"


def db_path() -> Path:
    return Path(os.environ.get("MERIDIAN_DB", ROOT / "var" / "meridian.db"))
