"""The Results Explorer page itself. Needs Streamlit, so it is skipped where only the app's own tools are installed."""

from __future__ import annotations

from pathlib import Path

import pytest

from explorer import figures as fx

testing = pytest.importorskip("streamlit.testing.v1")
APP = str(Path(__file__).resolve().parents[2] / "explorer" / "streamlit_app.py")


@pytest.fixture
def page():
    at = testing.AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    return at


def text(at) -> str:
    return " ".join(str(x.value) for kind in ("markdown", "info", "warning", "caption") for x in getattr(at, kind))


def test_it_opens_on_the_decision_and_says_what_it_is(page):
    assert "Approve wave 1 only." in page.warning[0].value
    assert "Fictional company, synthetic data. No AI model is called." in page.info[0].value
    assert [m.value.replace("\\", "") for m in page.metric] == ["0 of 120", "14 of 120", "$328,846", "$109,615"]
    assert [t.label for t in page.tabs] == [*fx.GROUPS.values(), "Evidence"]


def test_every_version_and_both_sets_of_records_open(page):
    for g in fx.report("contract_run")["gate_history"]:
        for batch, b in g["batches"].items():
            page.selectbox(key="version").set_value(g["candidate"])
            page.radio(key="batch").set_value(batch).run()
            assert not page.exception
            assert f"**{len(b['records'])} records with two answers.**" in text(page)


def test_the_figures_can_be_searched(page):
    page.text_input(key="search").set_value("13,159").run()
    assert not page.exception and f"Showing 1 of {len(fx.load())} figures." in text(page)


def test_dollar_signs_never_turn_into_formulas(page):
    for x in (*page.markdown, *page.warning, *page.info):
        assert "$" not in x.value.replace("\\$", ""), x.value[:80]
