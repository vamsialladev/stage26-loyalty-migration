"""The Results Explorer's figures come from the saved reports. Synthetic data only."""

from __future__ import annotations

import dataclasses
import re

import pytest

from explorer import figures as fx

GOOD = next(f for f in fx.load() if f.id == "planted-rounding")


def test_every_figure_reads_what_is_published():
    assert fx.problems() == []


def test_the_exports_it_reads_are_the_ones_in_the_manifest():
    assert fx.changed_exports() == []


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"expect": "0 of 120"}, "expects '0 of 120'"),
        ({"fields": ["records.2.nothing", "records.2.records"]}, "cannot read"),
        ({"file": "reports/stage-26/nothing.json"}, "cannot read"),
        ({"group": "other"}, "unknown group"),
        ({"result": "GREAT"}, "unknown result"),
    ],
)
def test_a_wrong_figure_is_caught(change, says):
    assert any(says in p for p in fx.problems([dataclasses.replace(GOOD, **change)]))


def test_a_repeated_id_is_caught():
    assert any("duplicate id" in p for p in fx.problems([GOOD, GOOD]))


def test_each_figure_keeps_the_label_of_its_file():
    labels = {f.id: fx.basis(f) for f in fx.load()}
    assert labels["planted-rounding"] == "synthetic · measured" and labels["saving-needed"] == "synthetic · projected"


def test_the_planted_mistakes_are_the_ones_they_are_called():
    """The figures point at a place in a list, so the version at that place is checked by name."""
    want = {"records-that-differ": "version-2.0.0", "hand-worked": "version-2.0.0", "planted-rounding": "fault-half-up",
            "points-with-fault": "fault-half-up", "fault-twice": "fault-replay-posted-twice",
            "fault-reversal": "fault-early-reversal-dropped", "fault-order-120": "fault-checks-reordered",
            "fault-order-hand": "fault-checks-reordered", "fault-overdraft": "fault-overdraft-allowed"}
    for f in fx.load():
        if f.file.endswith("parity_results.json"):
            row = fx.records("parity_results")[int(f.fields[0].split(".")[1])]
            start = "generated-" if f.id == "generated-change" else "version-"
            assert row["candidate"].startswith(want.get(f.id, start))


def test_the_explorer_only_reads():
    """No network, no database, no writing, no key, and no import of the app that could change a record."""
    for name in ("streamlit_app.py", "figures.py"):
        code = (fx.ROOT / "explorer" / name).read_text(encoding="utf-8")
        banned = r"write_|open\(|\brequests\b|urllib|sqlite|environ|secrets|subprocess|\bmeridian\b"
        assert not re.search(banned, code), name
