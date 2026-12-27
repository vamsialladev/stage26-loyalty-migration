"""Small helpers that several modules use: errors, people, files, checksums and the store."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from meridian import paths
from meridian.core import scenario
from meridian.core.approvals import Identity, UnknownIdentity
from meridian.core.clock import START, iso
from meridian.core.db import Database


class InvalidRequest(ValueError):
    """The server answers 400."""


class InvalidState(RuntimeError):
    """The server answers 409."""


class NotFound(KeyError):
    """The server answers 404."""


@lru_cache(maxsize=1)
def identities() -> dict[str, Identity]:
    data = json.loads((paths.CONFIG / "identities.json").read_text(encoding="utf-8"))
    return {i["user_id"]: Identity(**i) for i in data["identities"]}


def identify(user_id: str | None) -> Identity:
    who = identities().get(user_id or "")
    if who is None:
        raise UnknownIdentity("unknown or missing identity")
    return who


def write_json(path: Path, body: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8",
                    newline="\n")


def baseline() -> dict[str, Any]:
    return scenario.load_baseline(paths.CONFIG / "baseline.json")


def open_store(path: Path | None = None) -> Database:
    db = Database(path or paths.db_path())
    scenario.store(db, baseline(), iso(START))
    return db


def verify(folder: Path | None = None) -> list[str]:
    """Recompute every checksum in the manifest. Returns the problems found."""
    folder = folder or paths.exports()
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    bad = []
    for f in manifest["files"]:
        p = folder / f["name"]
        if not p.exists():
            bad.append(f"{f['name']} is missing")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
            bad.append(f"{f['name']} does not match its checksum")
    return bad


def fixture(sid: str) -> dict[str, Any]:
    return json.loads((paths.SCENARIO_FIXTURES / f"{sid}.json").read_text(encoding="utf-8"))
