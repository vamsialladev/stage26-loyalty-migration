"""One writer per member. The referee is the Python check of the rules, which knows nothing about routing."""

from __future__ import annotations

import importlib.util
import json
import random

import pytest

from meridian import paths
from meridian.stages import s26_gate as gate
from meridian.stages import s26_routing as routing

CONTRACT = paths.ROOT / "loyalty" / "contract"


@pytest.fixture(scope="module")
def rules():
    spec = importlib.util.spec_from_file_location("check_batch", CONTRACT / "check_batch.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def text(name):
    return (CONTRACT / name).read_text(encoding="utf-8")


def records(batch):
    return [x.split(",") for x in gate.record_lines(batch)]


def run(book, batch):
    before = sum(book.balance.values())
    rows = records(batch)
    book.run(rows)
    return book.files(rows, before)


def book_from(rules, state):
    """A service that only knows a state file, as after a move."""
    book = rules.Book(rules.member_levels())
    for line in routing.read_state(state):
        kind, *f = line.split(",")
        if kind == "T":
            book.first[f[0]] = f[:8]
            if f[8] == "posted":
                book.post(0, f[:8], int(f[9]))
                if f[1] == "REVERSE":
                    book.reversed.add(f[7])
        elif kind == "R":
            book.runs[f[0]] = (f[1], {})
        else:
            book.runs[f[0]][1][f[1]] = int(f[2])
            book.balance[f[1]] += int(f[2])
    return book


@pytest.fixture(autouse=True)
def out(rules, monkeypatch):
    monkeypatch.setattr(rules.Book, "out", {}, raising=False)


BATCHES = ("batch_120.csv", "hand_worked.csv", "after_move.csv")


@pytest.mark.parametrize("seed", range(40))
def test_two_services_together_answer_like_one(rules, seed):
    """Forty groupings of the members, three batches each. All five files must be the same to the byte."""
    levels, rng = rules.member_levels(), random.Random(seed)
    members = set(rng.sample(sorted(levels), rng.randint(1, len(levels))))
    one = rules.Book(levels)
    run(one, text(BATCHES[0]))
    stay, move = routing.take_out(one.state(), members)
    assert routing.put_back(stay, move) == one.state()
    old, new = book_from(rules, stay), book_from(rules, move)
    for name in BATCHES[1:]:
        whole = run(one, text(name))
        parts = routing.split(text(name), members, set(old.first), set(new.first))
        assert sorted(parts["old"][1] + parts["new"][1]) == list(range(1, len(records(text(name))) + 1))
        both = [(run(book, parts[k][0]), parts[k][1]) for k, book in (("old", old), ("new", new))]
        assert routing.join(both) == whole
    assert routing.put_back(old.state(), new.state()) == one.state()


@pytest.mark.parametrize("seed", range(60))
def test_random_batches_full_of_reversals(rules, seed):
    """Small ID space, so chains, circles, repeats and wrong members happen all the time."""
    levels, rng = rules.member_levels(), random.Random(1000 + seed)
    people, ids = sorted(levels)[:4], [f"R{i}" for i in range(14)]
    lines = []
    for _ in range(40):
        kind, member = rng.choice(["EARN", "REDEEM", "REVERSE", "REVERSE"]), rng.choice([*people, "", "MC-999999"])
        lines.append(",".join([rng.choice(ids), kind, member, rng.choice(["5.00", "7.00"]) if kind == "EARN" else "",
                               "USD" if kind == "EARN" else "", "3" if kind == "REDEEM" else "",
                               "2027-01-04T09:00:00Z", rng.choice(ids) if kind == "REVERSE" else ""]))
    batch = "\n".join([routing.HEADER, *lines, ""])
    members = set(rng.sample(people, 2))
    parts = routing.split(batch, members, set(), set())
    one, old, new = (rules.Book(levels) for _ in range(3))
    both = [(run(book, parts[k][0]), parts[k][1]) for k, book in (("old", old), ("new", new))]
    assert routing.join(both) == run(one, batch)
    assert routing.put_back(old.state(), new.state()) == one.state()


def test_no_member_has_two_writers(rules):
    members = {"MC-000002", "MC-000005"}
    parts = routing.split(text("hand_worked.csv"), members, set(), set())
    book = {k: rules.Book(rules.member_levels()) for k in parts}
    held = {k: set(gate.points(run(book[k], batch)["balances.csv"])) for k, (batch, _) in parts.items()}
    assert held["new"] == members and not held["old"] & members


def test_a_reversal_goes_where_its_target_is(rules):
    when = "2027-01-04T09:00:00Z"
    batch = "\n".join([routing.HEADER, f"A,EARN,MC-000001,5.00,USD,,{when},",
                       f"B,REVERSE,MC-000002,,,,{when},A",  # the target is in the old service, the member is not
                       f"C,REVERSE,MC-000001,,,,{when},M-1",  # the target moved, the member did not
                       f"D,REVERSE,MC-000002,,,,{when},D",  # names itself
                       "", "short,line", ""])
    parts = routing.split(batch, {"MC-000002"}, set(), {"M-1"})
    assert parts["old"][1] == [1, 2, 5, 6] and parts["new"][1] == [3, 4]


def test_two_reversals_that_name_each_other_stay_together():
    when = "2027-01-04T09:00:00Z"
    batch = "\n".join([routing.HEADER, f"E,REVERSE,MC-000002,,,,{when},F", f"F,REVERSE,MC-000001,,,,{when},E", ""])
    parts = routing.split(batch, {"MC-000002"}, set(), set())
    assert sorted(parts["old"][1] + parts["new"][1]) == [1, 2]
    assert not parts["old"][1] or not parts["new"][1]


@pytest.mark.parametrize("bad", ["", "circle-state,1\nEND,2\n", "circle-state,2\nEND,1\n", "circle-state,1\nEND,1",
                                 "circle-state,1\nR,2027-01,2027-01-31\nEND,1\n"])
def test_a_damaged_state_is_refused(bad):  # empty, too short, other version, no last line feed, wrong count
    with pytest.raises(routing.BadState):
        routing.read_state(bad)


def test_two_states_that_disagree_are_not_merged():
    a = routing.write_state(["T,A,EARN,MC-000001,5.00,USD,,2027-01-04T09:00:00Z,,posted,5"])
    b = routing.write_state(["T,A,EARN,MC-000001,6.00,USD,,2027-01-04T09:00:00Z,,posted,6"])
    with pytest.raises(routing.BadState):
        routing.put_back(a, b)


def test_two_balances_for_one_member_are_refused(rules):
    files = run(rules.Book(rules.member_levels()), text("hand_worked.csv"))
    with pytest.raises(routing.BadState):
        routing.join([(files, list(range(1, 51))), (files, list(range(51, 101)))])


# The gate ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["batch_120.csv", "hand_worked.csv"])
@pytest.mark.parametrize("fault", ["half-up", "replay-posted-twice", "early-reversal-dropped", "checks-reordered",
                                   "overdraft-allowed"])
def test_the_gate_names_exactly_the_records_of_each_fault(rules, fault, name):
    levels, batch = rules.member_levels(), text(name)
    good, bad = run(rules.Book(levels), batch), run(rules.Book(levels, fault), batch)
    v = gate.verdict(good, bad, batch, rules="1.0", health={"rules_version": "1.0"})
    want = json.loads(text("planted_faults.json"))["faults"][fault][name]
    assert [r["line"] for r in v["records"]] == want
    assert v["verdict"] == (gate.STOPPED if want else gate.READY)
    # Each service still agrees with itself, so reconciliation alone would let every one of these through.
    assert v["reconciled"] == {"old": True, "new": True}


def test_the_gate_accepts_equal_answers_and_only_those(rules):
    batch = text("batch_120.csv")
    good = run(rules.Book(rules.member_levels()), batch)
    ok = {"rules": "1.0", "health": {"rules_version": "1.0"}}
    assert gate.verdict(good, good, batch, **ok)["verdict"] == gate.READY
    assert gate.verdict(good, good, batch, rules="1.0", health={"rules_version": "1.1"})["verdict"] == gate.STOPPED
    assert gate.verdict(good, good, batch + batch.split("\n")[1] + "\n", **ok)["verdict"] == gate.STOPPED
    spaced = {**good, "summary.json": good["summary.json"].replace(",", ", ")}
    v = gate.verdict(good, spaced, batch, **ok)  # same figures, other bytes
    assert v["verdict"] == gate.STOPPED and v["records"] == [] and v["files_that_differ"] == ["summary.json"]
    wrong = {**good, "balances.csv": good["balances.csv"].replace("MC-000003,", "MC-000003,1")}
    v = gate.verdict(good, wrong, batch, **ok)
    assert v["reconciled"] == {"old": True, "new": False} and [b["member_id"] for b in v["balances"]] == ["MC-000003"]


@pytest.mark.parametrize("damage", [lambda t: t[:-1], lambda t: t + "7,extra\n"])
def test_a_damaged_output_is_refused(rules, damage):
    batch = text("batch_120.csv")
    good = run(rules.Book(rules.member_levels()), batch)
    with pytest.raises(gate.BadOutput):
        gate.compare(good, {**good, "postings.csv": damage(good["postings.csv"])}, batch)


def test_a_line_with_two_results_is_refused(rules):
    good = run(rules.Book(rules.member_levels()), text("batch_120.csv"))
    twice = {**good, "ignored.csv": good["ignored.csv"] + good["postings.csv"].split("\n")[1].split(",MC")[0] + "\n"}
    with pytest.raises(gate.BadOutput):
        gate.by_line(twice)
