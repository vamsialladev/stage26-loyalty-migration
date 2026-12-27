"""Figures for the Results Explorer, each read from a saved file, and the checks that keep them honest.

`figures.toml` says where each figure lives and what it should read. The app shows the stored value, never the typed
one, and `problems()` lists every figure where the two differ. Standard library only. Fictional company, synthetic data.
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "explorer" / "figures.toml"
EXPORTS = "exports/stage-26"
REPORTS = "reports/stage-26"
GROUPS = {"decision": "Decision", "same": "Same answers", "faults": "Planted mistakes", "cost": "Cost and waves"}
RESULTS = {"PASS", "STOPPED", "OPEN"}


@dataclass(frozen=True)
class Figure:
    id: str
    group: str
    label: str
    file: str
    fields: list[str]
    expect: str
    show: str = "{}"
    fmt: str = "plain"
    result: str = ""
    note: str = ""
    status: str = ""  # only where one figure is weaker than its file says


@cache
def data(name: str) -> Any:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def records(name: str) -> list[dict[str, Any]]:
    return data(f"{EXPORTS}/{name}.json")["records"]


def report(name: str) -> dict[str, Any]:
    return data(f"{REPORTS}/{name}.json")


def load(path: Path = FIGURES) -> list[Figure]:
    return [Figure(**x) for x in tomllib.loads(path.read_text(encoding="utf-8"))["figure"]]


def money(minor: float) -> str:
    return f"{'-' if minor < 0 else ''}${abs(minor) / 100:,.0f}"


def render(value: Any, fmt: str) -> str:
    if value is None:
        return "not known yet"
    if fmt == "usd":
        return money(value)
    return f"{value:,}" if isinstance(value, int | float) else str(value)


def stored(file: str, dotted: str) -> Any:
    node = data(file)
    for part in dotted.split("."):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def value(f: Figure) -> str:
    return f.show.format(*(render(stored(f.file, x), f.fmt) for x in f.fields))


def basis(f: Figure) -> str:
    """The label in the saved file, such as "synthetic · measured", unless the figure is weaker."""
    body = data(f.file)
    if f.status:
        return f"synthetic · {f.status}"
    if "label" in body:
        return str(body["label"])
    row = body["records"][int(f.fields[0].split(".")[1])]
    return f"{row['origin']} · {row['status']}"


def problems(figures: list[Figure] | None = None) -> list[str]:
    found, seen = [], set()
    for f in load() if figures is None else figures:
        if f.id in seen:
            found.append(f"{f.id}: duplicate id")
        seen.add(f.id)
        if f.group not in GROUPS:
            found.append(f"{f.id}: unknown group {f.group}")
        if f.result and f.result not in RESULTS:
            found.append(f"{f.id}: unknown result {f.result}")
        try:
            got, label = value(f), basis(f)
        except (OSError, KeyError, IndexError, TypeError, ValueError) as exc:
            found.append(f"{f.id}: cannot read {f.fields} from {f.file} ({type(exc).__name__})")
            continue
        if got != f.expect:
            found.append(f"{f.id}: {f.file} says {got!r}, figures.toml expects {f.expect!r}")
        if label not in ("synthetic · measured", "synthetic · projected", "synthetic · unverified"):
            found.append(f"{f.id}: {f.file} does not say what its data is")
    return found


def changed_exports() -> list[str]:
    """Exported files whose checksum is not the one in the manifest."""
    out = []
    for x in data(f"{EXPORTS}/manifest.json")["files"]:
        raw = (ROOT / EXPORTS / x["name"]).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(raw).hexdigest() != x["sha256"]:
            out.append(x["name"])
    return out


def search(figures: list[Figure], text: str) -> list[Figure]:
    needle = text.strip().lower()
    return [f for f in figures if needle in f"{f.id} {f.label} {value(f)} {f.note} {f.file}".lower()]
