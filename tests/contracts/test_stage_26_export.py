"""What Stage 30 may rely on, and what Stage 26 says about the stand-ins that it reads itself."""

from __future__ import annotations

import hashlib
import json

import pytest
from jsonschema import Draft202012Validator

from meridian import paths
from meridian.stages import s26_export


def schema(name):
    body = json.loads((paths.CONTRACTS / f"stage-26-{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(body)
    return Draft202012Validator(body)


@pytest.fixture(scope="module")
def folder(demo26_run):
    return demo26_run[1] / "exports" / "stage-26"


def load(folder, name):
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def records(folder, name):
    return load(folder, name)["records"]


@pytest.mark.parametrize("name", s26_export.RECORDS)
def test_stage26_export_schema(folder, name):
    errors = [f"{list(e.path)}: {e.message}" for e in schema(name.replace("_", "-")).iter_errors(load(folder, name))]
    assert not errors, errors[:3]
    assert records(folder, name)


def test_stage26_manifest_and_checksums(folder):
    m = load(folder, "manifest")
    assert not list(schema("manifest").iter_errors(m))
    for f in m["files"]:
        raw = (folder / f["name"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == f["sha256"] and len(json.loads(raw)["records"]) == f["count"]
    assert s26_export.verify(folder) == []


def test_every_stand_in_is_labelled(folder):
    """A result that rests on a stand-in says so in the manifest, in the plan and in its evidence."""
    m, plans = load(folder, "manifest"), records(folder, "wave_plan")
    for i in m["inputs"]:
        listed = [f["file"] for f in m["fixture_inputs"] if f["replace_with_stage"] == i["stage"]]
        assert (i["status"] == "SIMULATED ONLY") == bool(listed)
        assert i["source"].startswith("fixtures/upstream/" if listed else "exports/")
        for name in listed:
            body = json.loads((paths.ROOT / name).read_text(encoding="utf-8"))
            assert body["fixture"] is True
    status = next(i["status"] for i in m["inputs"] if i["stage"] == 25)
    assert {p["input_status"] for p in plans} == {status}
    if status == "SIMULATED ONLY":
        proof = next(e for e in records(folder, "evidence") if e["evidence_id"] == "EV-260011")
        assert "SIMULATED ONLY" in proof["limitations"]


def test_the_capacity_plan_is_the_one_in_its_manifest():
    """An input from another stage. Nobody edits it here."""
    assert s26_export.verify(paths.ROOT / "exports" / "stage-25") == []


def test_consumer_30_can_judge_the_migration(folder):
    """Which versions may go live, what is still open, when members move, and the evidence behind each."""
    proof = {e["evidence_id"]: e for e in records(folder, "evidence")}
    parity = records(folder, "parity_results")
    for p in parity:
        assert (p["verdict"] == "stopped") == (p["records_that_differ"] > 0) == bool(p["reasons"])
        assert len(p["differences"]) == p["records_that_differ"] <= p["records"]
        assert p["old"]["posted"] + p["old"]["ignored"] + p["old"]["rejected"] == p["records"]
    assert {p["planted"] for p in parity if p["verdict"] == "stopped"} == {True}
    last = parity[-1]["release_id"]
    assert all(p["verdict"] == "ready for approval" for p in parity if p["release_id"] == last)
    plans, risks = records(folder, "wave_plan"), records(folder, "remaining_risks")
    assert sum(p["active"] for p in plans) == 1
    assert all(r["owner"] and r["next_step"] and r["state"] == "open" for r in risks)
    for d in records(folder, "decisions"):
        assert d["approver"] != d["recommender"] and d["approval_status"].startswith("Not decided yet")
    cited = {x["evidence_id"] for x in (*parity, *risks, *plans)} | {
        e for d in records(folder, "decisions") for e in d["evidence_ids"]}
    assert cited <= set(proof) and all(e["validity"] == "current" and e["limitations"] for e in proof.values())
