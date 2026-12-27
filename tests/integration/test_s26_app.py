"""Stage 26 from the saved run to the pages: the demo, who may release, the scenarios and the commands."""

from __future__ import annotations

import http.client
import json
import re
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from helpers import copy_db

from meridian import cli, paths
from meridian.core import scenario
from meridian.core.approvals import AccessError
from meridian.core.events import ActionKeyConflict
from meridian.stages import s26_pipeline, s26_release, s26_scenarios, shared
from meridian.stages.shared import InvalidRequest, InvalidState, identify
from meridian.web import server, snapshot

LEAD, CTO, OPS, OWNER, ANALYST, CUSTOMER = ("u-platform-1", "u-cto-1", "u-eng-ops-1", "u-loyalty-1", "u-analyst-1",
                                            "u-cust-1")
WHY = "Same answers in both services"


@pytest.fixture
def desk(demo26_run, tmp_path):
    db, releases = s26_pipeline.open_all(copy_db(demo26_run[2], tmp_path / "r.db"))
    yield releases
    db.close()


def waiting(desk):
    return next(r for r in desk.list(identify(LEAD)) if r["state"] == "awaiting_approval")


# Releases -------------------------------------------------------------------------------------------------------------


def test_recommender_cannot_approve_release(desk):
    v = waiting(desk)
    with pytest.raises(AccessError):
        desk.approve(identify(LEAD), v["release_id"], "k1", WHY, v["gate_hash"])
    for user in (OPS, OWNER, ANALYST):
        with pytest.raises(AccessError):
            desk.approve(identify(user), v["release_id"], "k2", WHY, v["gate_hash"])
    assert waiting(desk)["release_id"] == v["release_id"]
    out = desk.approve(identify(CTO), v["release_id"], "k3", WHY, v["gate_hash"])
    assert out["state"] == "approved" and [e["actor"] for e in out["events"]][-2:] == [LEAD, CTO]


def test_nobody_can_release_a_stopped_version(desk):
    stopped = [r for r in desk.list(identify(CTO)) if r["gate"]["verdict"] == "stopped"]
    assert len(stopped) == 6
    for r in stopped:
        with pytest.raises(InvalidState):
            desk.recommend(identify(LEAD), r["release_id"], f"a-{r['release_id']}", WHY)
        with pytest.raises(InvalidState):
            desk.approve(identify(CTO), r["release_id"], f"b-{r['release_id']}", WHY, r["gate_hash"])


def test_approval_names_the_gate_run_it_read(desk):
    v = waiting(desk)
    with pytest.raises(InvalidState, match="another gate run"):
        desk.approve(identify(CTO), v["release_id"], "k", WHY, "0" * 64)
    for reason in ("", "yes", None, "x" * 501):
        with pytest.raises(InvalidRequest):
            desk.approve(identify(CTO), v["release_id"], "k", reason, v["gate_hash"])


def test_repeated_approval_has_one_effect(desk):
    v = waiting(desk)
    first = desk.approve(identify(CTO), v["release_id"], "k", WHY, v["gate_hash"])
    again = desk.approve(identify(CTO), v["release_id"], "k", WHY, v["gate_hash"])
    assert (first["replayed"], again["replayed"]) == (False, True) and len(first["events"]) == len(again["events"])
    with pytest.raises(ActionKeyConflict):
        desk.approve(identify(CTO), v["release_id"], "k", "Another reason", v["gate_hash"])
    with pytest.raises(InvalidState):
        desk.decline(identify(CTO), v["release_id"], "k9", WHY, v["gate_hash"])


def test_two_answers_at_once_leave_one(demo26_run, tmp_path):
    """Two servers on one database: the CTO approves in one window and declines in another."""
    path = copy_db(demo26_run[2], tmp_path / "two.db")
    pair = [s26_pipeline.open_all(path) for _ in range(2)]
    v = waiting(pair[0][1])

    def act(i):
        try:
            fn = (pair[i][1].approve, pair[i][1].decline)[i]
            return fn(identify(CTO), v["release_id"], f"k{i}", WHY, v["gate_hash"])["state"]
        except InvalidState:
            return "refused"
    with ThreadPoolExecutor(2) as pool:
        got = sorted(pool.map(act, range(2)))
    last = pair[0][1].view(v["release_id"])
    assert got[1] == "refused" or got[0] == "refused"
    assert sum(e["type"] in ("approved", "declined") for e in last["events"]) == 1
    for db, _ in pair:
        db.close()


def test_appeal_stops_a_release_until_it_is_recommended_again(desk):
    v = waiting(desk)
    rid = v["release_id"]
    desk.approve(identify(CTO), rid, "k1", WHY, v["gate_hash"])
    with pytest.raises(AccessError):
        desk.appeal(identify(OPS), rid, "k2", "Support staff are not trained")
    assert desk.appeal(identify(OWNER), rid, "k3", "Support staff are not trained")["state"] == "appealed"
    with pytest.raises(InvalidState):
        desk.approve(identify(CTO), rid, "k4", WHY, v["gate_hash"])
    desk.recommend(identify(LEAD), rid, "k5", "Support staff are trained now")
    assert desk.approve(identify(CTO), rid, "k6", WHY, v["gate_hash"])["state"] == "approved"


def test_release_history_cannot_be_changed(desk):
    for sql in ("UPDATE release_events SET state = 'approved'", "DELETE FROM release_events"):
        with pytest.raises(sqlite3.DatabaseError), desk.db.tx() as c:
            c.execute(sql)


# Pipeline and scenarios -----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("sid", s26_scenarios.STAGE_SCENARIOS)
def test_scenarios_16_17_18(sid):
    r = s26_scenarios.run_one(sid)
    assert r["passed"], r["differences"]
    assert r["customer_impact"] and r["recovery"]
    assert "observed" not in json.loads((paths.SCENARIO_FIXTURES / f"{sid}.json").read_text(encoding="utf-8"))


def test_scenario_difference_is_reported(monkeypatch):
    monkeypatch.setattr(s26_scenarios, "observe", lambda *_: {"posted": 1})
    r = s26_scenarios.run_one("17")
    assert not r["passed"] and r["differences"]["posted"] == {"expected": 0, "observed": 1}


@pytest.mark.parametrize("still_open", s26_release.config()["retirement_criteria"])
def test_one_open_condition_is_enough_to_keep_the_old_service(still_open):
    run, names = s26_pipeline.saved_run(), s26_release.config()["retirement_criteria"]
    told = {**dict.fromkeys(names, True), still_open: False}
    assert s26_release.retirement(run, told)["open"] == [still_open]
    assert s26_release.retirement(run, told)["verdict"] == "refused"
    assert s26_release.retirement(run, dict.fromkeys(names, True))["verdict"] == "may be proposed"


def test_an_outdated_or_failed_run_is_refused(tmp_path, monkeypatch):
    run = json.loads(s26_pipeline.run_path().read_text(encoding="utf-8"))
    p = tmp_path / "run.json"
    monkeypatch.setattr(s26_pipeline, "run_path", lambda: p)
    with pytest.raises(s26_pipeline.NoRun, match="no saved"):
        s26_pipeline.saved_run()
    p.write_text(json.dumps({**run, "sources": {**run["sources"], "modern": "0" * 64}}), encoding="utf-8")
    with pytest.raises(s26_pipeline.NoRun, match="out of date: modern"):
        s26_pipeline.saved_run()
    p.write_text(json.dumps({**run, "checks_passed": run["checks_passed"] - 1}), encoding="utf-8")
    with pytest.raises(s26_pipeline.NoRun, match="failed checks"):
        s26_pipeline.saved_run()


def test_demo_does_not_run_twice_on_one_database(demo26_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    with pytest.raises(RuntimeError, match="already run"):
        s26_pipeline.demo(copy_db(demo26_run[2], tmp_path / "again.db"))


def test_the_demo_gives_the_same_files_twice(demo26_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    s26_pipeline.demo(tmp_path / "second.db")
    for part in ("exports/stage-26", "reports/stage-26"):
        a, b = demo26_run[1] / part, tmp_path / part
        assert {p.name: p.read_bytes() for p in a.iterdir()} == {p.name: p.read_bytes() for p in b.iterdir()}


def test_every_number_in_a_decision_comes_from_the_results(demo26_run):
    """A changed result must change the text. The figures that a reader quotes are looked up here one by one."""
    r = demo26_run[0]["results"]
    ds = json.loads((demo26_run[1] / "exports/stage-26/decisions.json").read_text(encoding="utf-8"))["records"]
    text = json.dumps(ds)
    plan = r["business_case"]["as_planned"]
    for minor in (plan["engineer_time_minor"], plan["saving_needed_each_year_minor"]["3"]):
        assert f"${round(minor / 100):,}" in text
    named = len(next(g for g in r["run"]["gate_history"] if g["candidate"] == "fault-half-up")["batches"]["batch_120"][
        "records"])
    assert f"changed {named} of 120 answers" in text and "same answer for 120 of 120 records" in text


def test_snapshot_is_clean_and_read_only(demo26_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo26_run[1]))
    assert snapshot.write(copy_db(demo26_run[2], tmp_path / "s.db"), stage=26) == []
    out = paths.snapshot(26)
    pages = {p.name: p.read_text(encoding="utf-8") for p in out.glob("*.html")}
    assert len(pages) == 4 + 8 and not [n for n, x in pages.items() if "<form" in x]
    for name, x in pages.items():
        for link in re.findall(r'href="([^"#:]+)"', x):
            assert (out / link).exists(), f"{name} links to {link}"


def test_contract_command_says_when_docker_is_missing(monkeypatch, capsys):
    from meridian.stages import s26_docker
    monkeypatch.setattr(s26_docker, "available", lambda: False)
    assert cli.main(["contract"]) == 1 and "Docker does not answer" in capsys.readouterr().out
    assert cli.main(["setup", "--services"]) == 1


# HTTP -----------------------------------------------------------------------------------------------------------------


@pytest.fixture
def web(demo26_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo26_run[1]))
    s = server.make_server(copy_db(demo26_run[2], tmp_path / "w.db"))
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def call(method, path, user, body=None):
        con = http.client.HTTPConnection("127.0.0.1", s.server_address[1], timeout=30)
        try:
            con.request(method, path, json.dumps(body) if body is not None else None,
                        {"X-Meridian-User": user, "Cookie": f"persona={user}", "Content-Type": "application/json"})
            r = con.getresponse()
            return r.status, r.read().decode("utf-8")
        finally:
            con.close()
    yield call
    s.shutdown()
    s.server_close()
    s.RequestHandlerClass.app.db.close()


API = "/api/v1/stage26"


def test_release_over_http(web):
    rows = json.loads(web("GET", f"{API}/releases", CTO)[1])["releases"]
    v = next(r for r in rows if r["state"] == "awaiting_approval")
    path, body = f"{API}/releases/{v['release_id']}/approve", {"action_key": "web:one", "reason": WHY,
                                                              "gate_hash": v["gate_hash"]}
    assert web("POST", path, LEAD, body)[0] == 403
    assert web("POST", path, CTO, {**body, "force": True})[0] == 400
    assert web("POST", path, CTO, {k: body[k] for k in ("action_key", "reason")})[0] == 400
    assert [web("POST", path, CTO, body)[0] for _ in range(2)] == [201, 200]
    assert web("POST", path, CTO, {**body, "reason": "Something else"})[0] == 409
    assert json.loads(web("GET", f"{API}/releases/{v['release_id']}", CTO)[1])["state"] == "approved"


def test_reads_and_refusals_over_http(web):
    for path in ("wave-plan", "retirement", "contract-run"):
        assert web("GET", f"{API}/{path}", OPS)[0] == 200
        for user in (ANALYST, CUSTOMER):
            assert web("GET", f"{API}/{path}", user)[0] == 403
    assert web("GET", f"{API}/releases/REL-999999", CTO)[0] == 404
    assert web("GET", f"{API}/nothing", CTO)[0] == 404


def test_pages_and_who_may_see_them(web):
    for path in ("", "/releases", "/waves", "/proof", "/release/REL-260001", "/release/REL-260002"):
        status, text = web("GET", f"/modernization{path}", CTO)
        assert status == 200 and "synthetic data" in text and "unverified" not in text.lower(), path
        assert web("GET", f"/modernization{path}", ANALYST)[0] == 403
    assert web("GET", "/modernization/nothing", CTO)[0] == 404
    rid = "/modernization/release/REL-260008"
    assert "/approve" in web("GET", rid, CTO)[1] and "/approve" not in web("GET", rid, LEAD)[1]
    assert "Half-even" in web("GET", "/modernization/release/REL-260002", CTO)[1] or "rounded" in web(
        "GET", "/modernization/release/REL-260002", CTO)[1].lower()


def test_pages_without_reports_say_what_to_do(web, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path / "empty"))
    status, text = web("GET", "/modernization/waves", CTO)
    assert status == 404 and "python -m meridian demo" in text


def test_baseline_scenario_is_untouched(demo26_run, tmp_path):
    db = shared.open_store(copy_db(demo26_run[2], tmp_path / "b.db"))
    try:
        assert scenario.get(db, scenario.BASELINE_ID)["assumptions"] == shared.baseline()["assumptions"]
    finally:
        db.close()
