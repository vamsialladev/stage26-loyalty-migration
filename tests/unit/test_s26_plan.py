"""Stage 26 without Docker: the gate, the capacity plan, the waves, the cost, the study and the labels."""

from __future__ import annotations

import hashlib
import json
import re

import pytest

from meridian import paths
from meridian.stages import s26_contract, s26_devstudy, s26_docker, s26_gate, s26_inputs, s26_waves
from meridian.stages.s26_docker import CONTRACT, LOYALTY

PLANS = paths.UPSTREAM_FIXTURES / "stage-25"


# Gate -----------------------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def good():
    return {f: s26_contract.saved()["batch_120"][f] for f in s26_gate.FILES}


BATCH = (CONTRACT / "batch_120.csv").read_text(encoding="utf-8")
HEALTH = {"rules_version": "1.0"}


def test_saved_outputs_are_untouched_and_pass_the_gate(good):
    v = s26_gate.verdict(good, dict(good), BATCH, rules="1.0", health=HEALTH)
    assert v["verdict"] == s26_gate.READY and v["records"] == v["reasons"] == []
    assert [v["summary"]["old"][k] for k in ("posted", "ignored", "rejected")] == [79, 8, 33]


def test_one_wrong_point_stops_a_release_and_is_named(good):
    first = s26_gate.rows(good["postings.csv"])[0]
    line = ",".join(first.values())
    wrong = ",".join([*list(first.values())[:-1], str(int(first["points"]) + 1)])
    v = s26_gate.verdict(good, {**good, "postings.csv": good["postings.csv"].replace(line, wrong, 1)}, BATCH,
                         rules="1.0", health=HEALTH)
    assert v["verdict"] == s26_gate.STOPPED and [r["line"] for r in v["records"]] == [int(first["line"])]
    assert v["records"][0]["member_id"] == first["member_id"]


@pytest.mark.parametrize("change", [{"rules": "1.1"}, {"health": {"rules_version": "0.9"}}])
def test_other_rules_stop_a_release(good, change):
    v = s26_gate.verdict(good, dict(good), BATCH, **{"rules": "1.0", "health": HEALTH, **change})
    assert v["verdict"] == s26_gate.STOPPED


def test_an_unreadable_output_is_never_a_pass(good):
    with pytest.raises(s26_gate.BadOutput):
        s26_gate.verdict(good, {**good, "postings.csv": good["postings.csv"][:-3]}, BATCH, rules="1.0", health=HEALTH)


def test_a_changed_saved_output_is_noticed(tmp_path, monkeypatch):
    import shutil
    shutil.copytree(s26_contract.SAVED, tmp_path / "saved")
    monkeypatch.setattr(s26_contract, "SAVED", tmp_path / "saved")
    p = tmp_path / "saved" / "batch_120" / "balances.csv"
    p.write_text(p.read_text(encoding="utf-8") + "MC-000099,1\n", encoding="utf-8", newline="")
    with pytest.raises(s26_contract.LabError, match="was changed"):
        s26_contract.saved()


def test_the_saved_java_test_counts_belong_to_this_code():
    """The README quotes them, so they are saved with a checksum of the source that they were run on."""
    r = json.loads((paths.ROOT / "reports/stage-26/java_tests.json").read_text(encoding="utf-8"))
    assert r["total"] == sum(s["tests"] for s in r["services"].values()) == 290
    for name, s in r["services"].items():
        assert s["source"] == s26_docker.fingerprint(LOYALTY / name), f"run the {name} JUnit tests again"
        assert s["failures"] == s["errors"] == s["skipped"] == 0
        assert s["tests"] == sum(x["tests"] for x in s["suites"])


# Capacity plan and waves----------------------------------------------------------------------------------------------


def edited(tmp_path, change, name="capacity_plan.json", seal=True):
    """A copy of the stand-in with one change. With `seal` the checksum is made to fit, so only the content is wrong."""
    for p in PLANS.iterdir():
        (tmp_path / p.name).write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))
    body = json.loads((tmp_path / name).read_text(encoding="utf-8"))
    change(body["records"])
    raw = json.dumps(body).encode()
    (tmp_path / name).write_bytes(raw)
    if seal:
        m = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
        next(f for f in m["files"] if f["name"] == name)["sha256"] = hashlib.sha256(raw).hexdigest()
        (tmp_path / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    return tmp_path


def expired(records):
    records[0]["expires_at"] = "2027-01-01T00:00:00Z"


def withdrawn(records):
    records[0]["validity"] = "withdrawn"


def two_active(records):
    records[0]["active"] = records[1]["active"] = True


def none_active(records):
    for r in records:
        r["active"] = False


def not_protected(records):
    next(o for o in records[1]["objectives"] if o["objective_id"] == "OBJ-03")["protected"] = False


def goal_missing(records):
    records[2]["objectives"] = [o for o in records[2]["objectives"] if o["objective_id"] != "OBJ-06"]


@pytest.mark.parametrize(("change", "name", "says"), [
    (expired, "evidence.json", "out of date"), (withdrawn, "evidence.json", "out of date"),
    (two_active, "capacity_plan.json", "exactly one plan"), (none_active, "capacity_plan.json", "exactly one plan"),
    (not_protected, "capacity_plan.json", "does not protect"), (goal_missing, "capacity_plan.json", "three loyalty")])
def test_stale_or_ambiguous_capacity_plan_refused(tmp_path, change, name, says):
    with pytest.raises(s26_inputs.BadInput, match=says):
        s26_inputs.capacity(edited(tmp_path, change, name))


def test_changed_or_missing_capacity_plan_refused(tmp_path):
    with pytest.raises(s26_inputs.BadInput, match="checksum"):
        s26_inputs.capacity(edited(tmp_path, two_active, seal=False))
    with pytest.raises(s26_inputs.BadInput, match="cannot be read"):
        s26_inputs.capacity(tmp_path / "nowhere")


def test_freeze_moves_waves_not_tests():
    """The exit test of Stages 25 and 26: a hiring freeze changes how many members move, and never the tests."""
    plans = s26_waves.place(s26_inputs.capacity())
    as_planned = next(p for p in plans if not any(s["moved"] for s in p["steps"]))
    planned = {s["step"]: s["quarter"] for s in as_planned["steps"]}
    later = [p for p in plans if any(s["moved"] for s in p["steps"])]
    assert later and {p["scope"] for p in later} != {"all_members"}
    for p in plans:
        tests = p["steps"][0]
        assert tests["protected"] and tests["quarter"] == planned["parity_tests"] and not tests["moved"]
        assert p["critical_tests"] == plans[0]["critical_tests"]
        assert p["retirement"].startswith("Not this year")
    assert len(plans[0]["critical_tests"]) == 7


def test_no_wave_before_its_tests():
    for p in s26_waves.place(s26_inputs.capacity()):
        when = [s["quarter"] if isinstance(s["quarter"], int) else 5 for s in p["steps"]]
        assert when == sorted(when), p["plan_id"]


def test_business_case_claims_no_saving():
    b = s26_waves.business_case()
    rows = {r["effort_pct"]: r for r in b["rows"]}
    assert (b["weeks"], b["saving"]) == (90, None) and [rows[k]["weeks"] for k in (-20, 0, 20)] == [72, 90, 108]
    assert rows[0]["engineer_time_minor"] == 32_884_615  # 90 x $190,000 / 52
    assert rows[0]["saving_needed_each_year_minor"] == {"2": 16_442_308, "3": 10_961_538, "5": 6_576_923}
    assert "Retirement" in b["not_included"] and b["label"] == "synthetic · projected"


# Developer study ------------------------------------------------------------------------------------------------------


def task(pair, arm, **more):
    return {"task_id": f"T{pair}-{arm}", "pair": pair, "arm": arm, "elapsed_minutes": 20, "review_minutes": 7,
            "accepted": "after_edits", "rework_lines": 3, "hidden_tests_failed": 0, "cost_minor": 0, "tools": "editor",
            "human_decisions": "none", **more}


def test_time_and_review_reported_separately():
    done = s26_devstudy.summary([task(1, "with_ai"), task(1, "without_ai", elapsed_minutes=30, review_minutes=5)])
    assert done["status"] == "measured" and done["claim"] is None
    assert (done["arms"]["with_ai"]["elapsed_minutes"], done["arms"]["with_ai"]["review_minutes"]) == (20, 7)
    assert not [k for k in done["arms"]["with_ai"] if "total" in k] and 27 not in done["arms"]["with_ai"].values()
    for missing in ("elapsed_minutes", "review_minutes"):
        with pytest.raises(s26_devstudy.StudyError):
            s26_devstudy.summary([task(1, "with_ai", **{missing: None})])
    with pytest.raises(s26_devstudy.StudyError):
        s26_devstudy.check({k: v for k, v in task(1, "with_ai").items() if k != "review_minutes"})


@pytest.mark.parametrize("tasks", [[], [task(1, "with_ai")], [task(1, "with_ai"), task(1, "with_ai")],
                                   [task(1, "with_ai"), task(1, "without_ai"), task(2, "with_ai")]])
def test_productivity_claim_unverified_without_comparison(tasks):
    s = s26_devstudy.summary(tasks)
    assert (s["status"], s["claim"]) == ("unverified", None) and "arms" not in s
    assert "no productivity claim" in s26_devstudy.public(s)["wording"]
    with pytest.raises(s26_devstudy.StudyError):
        s26_devstudy.public({**s, "claim": "Twice as fast"})


def test_nothing_is_claimed_today():
    assert s26_devstudy.summary()["status"] == "unverified"


# Labels ---------------------------------------------------------------------------------------------------------------


def test_every_mock_is_marked():
    """Whoever opens a stand-in sees that it is one, in its name or in its first lines."""
    answers = list((CONTRACT / "MOCK_member_directory").iterdir())
    assert answers and all("MOCK" in p.read_text(encoding="utf-8") for p in answers if p.suffix == ".xml")
    for name in ("legacy", "modern"):
        soap = [p for p in (LOYALTY / name / "src" / "main").rglob("*.java")
                if "Envelope" in p.read_text(encoding="utf-8")]
        marked = {p.parent for p in (LOYALTY / name / "src" / "main").rglob("*.java")
                  if "MOCK" in p.read_text(encoding="utf-8")}
        assert soap and all(p.parent in marked for p in soap), name
        readme = (LOYALTY / name / "README.md").read_text(encoding="utf-8")
        assert "MOCK" in readme and "synthetic" in readme and "fictional" in readme


def test_inventory_is_complete():
    """Every row has a license from the library itself. The contract run compares the list with the program."""
    from meridian.stages import s26_inventory
    rows = s26_inventory.listed()
    assert rows and all(r[k] for r in rows for k in s26_inventory.FIELDS)
    assert len({s26_inventory.file_name(r) for r in rows}) == len(rows)
    pom = (LOYALTY / "modern" / "pom.xml").read_text(encoding="utf-8")
    assert all(f"<artifactId>{r['library']}</artifactId>" in pom for r in rows if r["direct"] == "yes")


def test_every_library_was_scanned():
    """The saved scan is about these libraries, by checksum, and it could find flaws where there are some."""
    from meridian.stages import s26_inventory, s26_scan
    rows, saved = s26_inventory.listed(), json.loads(s26_scan.report().read_text(encoding="utf-8"))
    bom = {c["purl"].split("?")[0]: {h["content"] for h in c["hashes"] if h["alg"] == "SHA-256"}
           for c in json.loads(s26_scan.BOM.read_text(encoding="utf-8"))["components"]}
    assert all(bom[s26_scan.purl(r)] == {r["sha256"]} for r in rows)
    flawed = {f["library"] for f in saved["findings"]}
    assert saved["libraries_scanned"] == len(rows) and saved["libraries_with_known_flaws"] == len(flawed)
    assert all(r["known_flaws"] == f"none found {saved['date']}" for r in rows if s26_scan.purl(r) not in flawed)
    assert set(saved["control_flaws_found"]) == set(s26_scan.KNOWN_BAD) and all(saved["control_flaws_found"].values())


def test_one_source_has_one_checksum_on_every_system(tmp_path):
    # Windows puts "a.txt" before "B.txt" and Linux does not. Then a run saved on one was out of date on the other.
    for name in ("a.txt", "B.txt", "c/D.txt", "C.txt"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_bytes(b"x\n")
    order = [p.relative_to(tmp_path).as_posix() for p in s26_docker.tree(tmp_path)]
    assert order == ["B.txt", "C.txt", "a.txt", "c/D.txt"]
    before = s26_docker.fingerprint(tmp_path)
    (tmp_path / "a.txt").write_bytes(b"x\r\n")
    assert s26_docker.fingerprint(tmp_path) == before, "line ends are not a change"
    (tmp_path / "a.txt").write_bytes(b"y\n")
    assert s26_docker.fingerprint(tmp_path) != before


def test_images_are_pinned():
    from meridian.stages.s26_docker import IMAGES
    assert all(re.search(r"@sha256:[0-9a-f]{64}$", i) for i in IMAGES.values())
    for p in LOYALTY.rglob("Dockerfile"):
        assert all("@sha256:" in x for x in p.read_text(encoding="utf-8").splitlines() if x.startswith("FROM")), p
