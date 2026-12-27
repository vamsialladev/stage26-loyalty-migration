"""Append-only case events with action-key replay protection.

(tenant, action_key) is unique. Same key and same payload is a replay: no new effect, the first event comes back.
Same key and a different payload is refused.

`case_events` is the plain log that the core's tests use. The releases have a log of their own, in
`s26_release.py`, with the same rules.
"""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from typing import Any

from meridian.core.db import Database
from meridian.core.ids import canonical, make_id, payload_hash

# Log -> the number its event IDs start after, so an ID says which log it came from and never repeats.
LOGS = {"case_events": 0}


class ActionKeyConflict(RuntimeError):
    pass


@dataclass(frozen=True)
class Appended:
    event: dict[str, Any]
    replayed: bool


def as_dict(row: sqlite3.Row) -> dict[str, Any]:
    out = dict(row)
    out["payload"] = json.loads(out["payload"])
    return out


def _table(log: str) -> str:
    if log not in LOGS:
        raise ValueError(f"unknown event log {log}")
    return log


def replay_or_none(db: Database, *, tenant: str, action_key: str, case_id: str, actor: str, type_: str,
                   payload: dict[str, Any], log: str = "case_events") -> Appended | None:
    if not isinstance(action_key, str) or not 1 <= len(action_key) <= 128:
        raise ValueError("action_key must be 1 to 128 characters")
    # The key is stored as it is, so it may not carry a person's details.
    if not re.fullmatch(r"[\w:.-]+", action_key) or re.search(r"\d{12}", action_key):
        raise ValueError("action_key may use letters, digits, : . _ and - only, and no long numbers")
    row = db.one(f"SELECT * FROM {_table(log)} WHERE tenant = ? AND action_key = ?", (tenant, action_key))
    if row is None:
        return None
    if (row["payload_hash"], row["case_id"], row["actor"], row["type"]) != (payload_hash(payload), case_id, actor,
                                                                            type_):
        raise ActionKeyConflict(f"action key {action_key!r} was already used for a different request")
    return Appended(as_dict(row), True)


def append(db: Database, *, tenant: str, case_id: str, action_key: str, actor: str, ts: str, state: str, type_: str,
           payload: dict[str, Any], log: str = "case_events") -> Appended:
    table = _table(log)
    with db.tx() as c:
        replay = replay_or_none(db, tenant=tenant, action_key=action_key, case_id=case_id, actor=actor, type_=type_,
                                payload=payload, log=log)
        if replay:
            return replay
        last = c.execute(f"SELECT event_id FROM {table} WHERE tenant = ? AND case_id = ? "
                         "ORDER BY event_id DESC LIMIT 1", (tenant, case_id)).fetchone()
        event = {"event_id": make_id("EVT", LOGS[log] + db.count(table) + 1), "case_id": case_id, "tenant": tenant,
                 "action_key": action_key, "actor": actor, "ts": ts, "state": state,
                 "prior_event_id": last["event_id"] if last else None, "type": type_, "payload": payload,
                 "payload_hash": payload_hash(payload)}
        c.execute(f"INSERT INTO {table} (event_id, case_id, tenant, action_key, actor, ts, state, prior_event_id, "
                  "type, payload, payload_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (event["event_id"], case_id, tenant, action_key, actor, ts, state, event["prior_event_id"], type_,
                   canonical(payload), event["payload_hash"]))
    return Appended(event, False)


def history(db: Database, tenant: str, case_id: str, log: str = "case_events") -> list[dict[str, Any]]:
    return [as_dict(r) for r in db.rows(
        f"SELECT * FROM {_table(log)} WHERE tenant = ? AND case_id = ? ORDER BY event_id", (tenant, case_id))]
