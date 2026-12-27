"""Pages for the loyalty migration, and its read-only snapshot. `static=True` leaves out every form."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from meridian import paths
from meridian.core.approvals import Identity
from meridian.core.money import fmt
from meridian.stages.s26_config import config
from meridian.stages.shared import identities
from meridian.web.pages import Site, esc, table, when, words

STATES = {"ready": "Ready for approval", "stopped": "Stopped by the gate", "awaiting_approval": "Awaiting approval",
          "approved": "Approved", "declined": "Declined", "appealed": "Appealed"}
EVENTS = {"gate_finished": "Release gate finished", "recommended": "Recommended", "approved": "Approved",
          "declined": "Declined", "appealed": "Appealed"}
BATCHES = {"batch_120": "The 120 fixed records", "hand_worked": "The records worked out by hand"}
STEPS = {"parity_tests": "Parity tests", "wave_1": "Wave 1", "wave_2": "Wave 2"}
SCOPES = {"all_members": "All members", "wave_1_only": "Wave 1 only", "tests_only": "Tests only"}
MONEY, SEEN = "synthetic · projected", "synthetic · measured"


def answer(x: dict[str, str]) -> str:
    more = x["points"] and f"{int(x['points']):+,} points" or words(x["reason"].lower())
    return f"{esc(x['result'].capitalize())}{f', {more}' if more else ''}"


def effort(pct: int) -> str:
    return "As planned" if pct == 0 else f"{abs(pct)}% {'less' if pct < 0 else 'more'}"


def checks_of(t: dict[str, Any]) -> str:
    name = t["test"].removeprefix("test_").replace("_", " ").capitalize()
    items = "".join(f"<li>{esc(c['check'])}</li>" for c in t["checks"])
    return f"<details><summary>{esc(name)}: {t['passed']} of {t['total']}</summary><ul>{items}</ul></details>"


def quarter(x: Any) -> str:
    return f"Q{x}" if isinstance(x, int) else "After this year"


class LoyaltySite(Site):
    brand = "Loyalty migration"
    nav = (("home", "Decision"), ("releases", "Releases"), ("waves", "Waves and cost"), ("proof", "Proof"))
    root = "/modernization"

    def notice(self) -> str:
        return ("Fictional company, synthetic data. Nothing is deployed. The member directory and the event broker are "
                "MOCKS. ") + ("This is a recorded example: it is read-only." if self.static
                              else "Runs on this computer only. People are simulated.")

    def _form(self, release: str, act: str, title: str, text: str, button: str, done: str, quiet: bool = False,
              **hidden: Any) -> str:
        if self.static:
            return ""
        return (f'<form class="panel" data-api="/api/v1/stage26/releases/{release}/{act}" data-done="{esc(done)}">'
                f'<h2>{esc(title)}</h2><p>{esc(text)}</p>{self.hidden(**hidden)}{self.reason_field(f"{act}-reason")}'
                f'<button type="submit"{" class=quiet" if quiet else ""}>{esc(button)}</button><p role="status" '
                f'aria-live="polite"></p><p><a data-reload hidden href="{self.url("release/" + release)}">Show the '
                'updated page</a></p></form>')

    # Decision ---------------------------------------------------------------------------------------------------------

    def home(self, ds: list[dict[str, Any]], run: dict[str, Any], b: dict[str, Any], study: dict[str, Any],
             who: Identity | None = None, stale: frozenset[str] = frozenset()) -> str:
        d = ds[0]
        first = run["gate_history"][0]["batches"]["batch_120"]
        fault = next(g for g in run["gate_history"] if g["candidate"] == "fault-half-up")["batches"]["batch_120"]
        total, plan = first["summary"]["old"]["records"], b["as_planned"]
        old = sorted(stale & {e for x in ds for e in x["evidence_ids"]})
        warning = (f'<p class="verdict"><strong>Some evidence is out of date.</strong> {esc(", ".join(old))} no longer '
                   "counts. Check the decision before you use it.</p>" if old else "")
        head = [("Option", False), ("Decision", False), ("Why", False)]

        def options(x: dict[str, Any]) -> str:
            return "".join(f'<tr><th scope="row" class="wide" data-label="Option">{esc(a["name"])}</th>'
                           f'<td data-label="Decision">{"Recommended" if a["chosen"] else "Not recommended"}</td>'
                           f'<td data-label="Why">{esc(a["reason"])}</td></tr>' for a in x["alternatives"])
        others = "".join(f"""<details><summary>{esc(x['question'])}</summary>
<p><strong>{esc(x['recommendation'])}</strong> {esc(x['rationale'])}</p>{table(x['question'], head, options(x))}
<p>{esc(x['dissent'])}</p></details>""" for x in ds[1:])
        body = f"""<h1>Should store loyalty points move to a new service?</h1>
<p class="lead">The points of a store chain's loyalty program live in an old Java 8 batch job. A new Java 21 service does the same work. The question is when it may take over.</p>
<div class="verdict"><strong>{esc(d['recommendation'])}</strong><p>{esc(d['rationale'])}</p></div>
{warning}<dl class="facts">
<div><dt>Same answer in both</dt><dd>{total - len(first['records'])} of {total}<small>fixed records, compared one by one</small></dd></div>
<div><dt>Planted mistake</dt><dd>Stopped<small>the gate named the {len(fault['records'])} wrong records</small></dd></div>
<div><dt>Engineer time</dt><dd>{fmt(plan['engineer_time_minor'], 0)}<small>{b['weeks']} engineer-weeks</small></dd></div>
<div><dt>Must save</dt><dd>{fmt(plan['saving_needed_each_year_minor']['3'], 0)}<small>a year, to pay back in 3 years. No saving is shown yet</small></dd></div>
</dl>
<p class="label">First two: {SEEN}, in a saved run of {when(run['recorded_at'])}. Last two: {MONEY}</p>
<h2>What we considered</h2>{table("Options", head, options(d))}
<h2>Who disagreed</h2><p>{esc(d['dissent'])}</p>
<h2>What sends a wave back</h2><p>{esc(d['rollback_trigger'])}</p>
<h2>What members see</h2><p>{esc(d['customer_impact'])}</p>
<h2>Who decides</h2>
<dl class="pairs"><dt>Recommended by</dt><dd>{esc(d['recommender'])}</dd><dt>Status</dt><dd>{esc(d['approval_status'])}</dd><dt>To be decided by</dt><dd>{esc(d['approver'])}</dd><dt>Runs it</dt><dd>{esc(d['operator'])}</dd><dt>May appeal</dt><dd>{esc(d['appeal_owner'])}</dd><dt>Next review</dt><dd>{esc(d['review_date'])}</dd></dl>
<h2>Three smaller decisions</h2>{others}
<h2>AI and developer speed</h2><p>An AI model wrote both services. {esc(study['wording'])} The service itself calls no AI model.</p>"""
        return self.page("Decision", body, current="home", who=who)

    # Releases ---------------------------------------------------------------------------------------------------------

    def releases(self, rows: list[dict[str, Any]], who: Identity | None = None) -> str:
        out = "".join(
            f'<tr data-group="{r["state"]}"><th scope="row" data-label="Release"><a href="'
            f'{self.url("release/" + r["release_id"])}">{r["release_id"]}</a></th><td data-label="Version">'
            f'{esc(r["candidate"])}</td><td data-label="What it is">{esc(r["gate"]["what"])}</td>'
            f'<td class="num" data-label="Differences">{sum(map(len, r["gate"]["records_that_differ"].values()))}</td>'
            f'<td data-label="Status">{STATES[r["state"]]}</td></tr>' for r in rows)
        present = sorted({r["state"] for r in rows}, key=list(STATES).index)
        opts = '<option value="">All releases</option>' + "".join(
            f'<option value="{k}">{STATES[k]}</option>' for k in (*present, *(k for k in STATES if k not in present)))
        stopped = sum(r["gate"]["verdict"] == "stopped" for r in rows)
        listing = table("Releases", [("Release", False), ("Version", False), ("What it is", False), ("Differences", True),
                                     ("Status", False)], out, "Differences: records with two answers, over both batches",
                        ident="releases") if rows else "<p>No version was checked yet.</p>"
        body = f"""<h1>Releases</h1>
<p class="lead">The gate checked {len(rows)} versions and stopped {stopped}. Six were made to be wrong on purpose. A stopped run stays on record.</p>
<div class="verdict"><p>A release needs the same answer for every record, in both services. The gate can only stop it. A person approves it, and never the person who recommended it.</p></div>
<div class="inline"><div><label for="state">Show</label><select id="state" name="state" data-filter="#releases" data-empty="#none" data-count="#shown">{opts}</select></div><p class="small" role="status" aria-live="polite"><span id="shown">{len(rows)}</span> releases</p></div>
{listing}
<p id="none" hidden>No releases here. Choose another view.</p>"""
        return self.page("Releases", body, current="releases", who=who)

    def release(self, v: dict[str, Any], batches: dict[str, Any], who: Identity | None = None) -> str:
        rid, parts = v["release_id"], ""
        for name, b in batches.items():
            o, n = b["summary"]["old"], b["summary"]["new"]
            counts = "".join(f'<tr><th scope="row" data-label="Count">{label}</th><td class="num" data-label="Old service">'
                             f'{o[k]:,}</td><td class="num" data-label="New service">{n[k]:,}</td></tr>'
                             for k, label in (("posted", "Posted"), ("ignored", "Ignored as repeats"),
                                              ("rejected", "Rejected"), ("points_posted", "Points posted")))
            differ = "".join(
                f'<tr><th scope="row" data-label="Line">{x["line"]}</th><td data-label="Record">{esc(x["txn_id"])}</td>'
                f'<td data-label="Member">{esc(x["member_id"] or "none")}</td><td data-label="Old service">'
                f'{answer(x["old"])}</td><td data-label="New service">{answer(x["new"])}</td></tr>' for x in b["records"])
            found = table(f"Differences, {BATCHES[name]}", [("Line", False), ("Record", False), ("Member", False),
                                                          ("Old service", False), ("New service", False)], differ,
                          f"{len(b['records'])} records with two answers") if differ else \
                "<p>Every record has the same answer, and all five files match to the byte.</p>"
            agrees = "Both services agree with themselves." if all(b["reconciled"].values()) else \
                "A service does not agree with itself."
            if differ and all(b["reconciled"].values()):
                agrees += " Only the comparison names the wrong records."
            parts += f"<h2>{BATCHES[name]}</h2><p>{agrees}</p>" + table(
                f"Counts, {BATCHES[name]}", [("Count", False), ("Old service", True), ("New service", True)], counts) + found
        log = "".join(
            f'<tr><th scope="row" data-label="Step">{EVENTS[e["type"]]}</th><td data-label="Status after">'
            f'{STATES[e["state"]]}</td><td data-label="Who">{esc(self._name(e["actor"]))}</td><td data-label="When">'
            f'{when(e["ts"])}</td><td data-label="Reason">{esc(e["payload"].get("reason") or e["payload"]["what"])}</td></tr>'
            for e in v["events"])
        body = f"""<p><a href="{self.url('releases')}">Back to the releases</a></p>
<h1>{rid}</h1>
<p class="lead">{esc(v['gate']['what'])}. Status: <strong>{STATES[v['state']]}</strong></p>
{self._acts(v, who)}{parts}
<h2>History</h2><p>Nothing here is ever edited.</p>
{table("History", [("Step", False), ("Status after", False), ("Who", False), ("When", False), ("Reason", False)], log)}"""
        return self.page(rid, body, who=who)

    @staticmethod
    def _name(user: str) -> str:
        i = identities().get(user)
        return i.name if i else "Release gate"

    def _acts(self, v: dict[str, Any], who: Identity | None) -> str:
        if self.static or not who:
            return ""
        rid, state, rule, out = v["release_id"], v["state"], config()["release"], ""
        if who.role == rule["recommender_role"] and state in ("ready", "declined", "appealed"):
            out += self._form(rid, "recommend", "Recommend this version", "The CTO then decides. You cannot approve it.",
                              "Recommend", "Recommended.")
        if who.role == rule["approver_role"] and state == "awaiting_approval":
            out += self._form(rid, "approve", "Approve", "This is a simulated approval. Nothing is deployed.", "Approve",
                              "Approved.", gate_hash=v["gate_hash"])
            out += self._form(rid, "decline", "Decline", "It needs a new recommendation after that.", "Decline",
                              "Declined.", quiet=True, gate_hash=v["gate_hash"])
        if who.role == rule["appeal_role"] and state in ("awaiting_approval", "approved"):
            out += self._form(rid, "appeal", "Appeal", "Your members own these points. An appeal stops the release until "
                              "it is recommended again.", "Appeal", "Appealed.", quiet=True)
        if out:
            return f'<div class="two">{out}</div>'
        waits = {"awaiting_approval": "It waits for the CTO.", "stopped": "Nobody can approve it.",
                 "ready": "It waits for a recommendation by the Head of Platform."}.get(state, "")
        return f"<p>{waits}</p>" if waits else ""

    # Waves and cost ---------------------------------------------------------------------------------------------------

    def waves(self, w: dict[str, Any], b: dict[str, Any], who: Identity | None = None) -> str:
        rows = ""
        for p in w["plans"]:
            cells = "".join(f'<td data-label="{STEPS[s["step"]]}">{quarter(s["quarter"])}{" (moved)" if s["moved"] else ""}'
                            '</td>' for s in p["steps"])
            need = p["requests_for_approval"]["cover_needed_now"]
            ask = ", ".join(f"{n} {k} weeks" for k, n in need.items()) or "None"
            rows += (f'<tr><th scope="row" class="wide" data-label="Capacity plan">{esc(p["plan_name"])}'
                     f'{" (current)" if p["active"] else ""}</th>{cells}<td data-label="Members moved">{SCOPES[p["scope"]]}'
                     f'</td><td data-label="Help needed for the tests">{esc(ask)}</td></tr>')
        plans = table("Waves under each capacity plan", [
            ("Capacity plan", False), *((x, False) for x in STEPS.values()), ("Members moved", False),
            ("Help needed for the tests", False)], rows)
        cost = "".join(
            f'<tr><th scope="row" data-label="Effort">{effort(r["effort_pct"])}, {r["weeks"]} weeks</th><td class="num" data-label="Engineer time">{fmt(r["engineer_time_minor"], 0)}</td>'
            + "".join(f'<td class="num" data-label="In {y} years">{fmt(s, 0)}</td>'
                      for y, s in r["saving_needed_each_year_minor"].items()) + "</tr>" for r in b["rows"])
        years = list(b["rows"][0]["saving_needed_each_year_minor"])
        tests = "".join(f"<li>{esc(t['file'])}, checksum {t['sha256'][:12]}</li>" for t in w["plans"][0]["critical_tests"])
        body = f"""<h1>Waves and cost</h1>
<p class="lead">If hiring stops, members move later, and fewer may move this year. The tests keep their quarter in every plan. The last column shows the outside help that this needs.</p>
<div class="verdict"><p><strong>{esc(w['input']['status'])}.</strong> The capacity plans come from {esc(w['input']['source'])}.</p></div>
{plans}
<h2>The same tests in every plan</h2><p>These files decide a release. No plan may leave one out.</p><ul>{tests}</ul>
<h2>What the move must save</h2><p>{esc(b['summary'])} {esc(b['saving_note'])}</p>
{table("What the move must save each year", [("Effort", False), ("Engineer time", True), *((f"In {y} years", True) for y in years)], cost, "Saving needed each year to pay the move back in that time")}
<p>Not in these figures: {esc(', '.join(x[0].lower() + x[1:] for x in b['not_included']))}. This is time, not extra cash: the engineers are already in the budget of the capacity plan, which nobody has approved yet. Part of that team is not hired yet.</p>
<p class="label">{MONEY}. The inputs are assumptions.</p>"""
        return self.page("Waves and cost", body, current="waves", who=who)

    # Proof ------------------------------------------------------------------------------------------------------------

    def proof(self, a: dict[str, Any], run: dict[str, Any], scenarios: dict[str, Any], old: dict[str, Any],
              who: Identity | None = None) -> str:
        tests = "".join(map(checks_of, a["tests"]))
        drill = run["wave_drill"]
        steps = "".join(f"<li>{esc(s['what'])}.</li>" for s in drill["steps"])
        seen = "".join(f'<tr><th scope="row" data-label="Scenario">{r["scenario"]}, {esc(r["name"])}</th><td '
                       f'data-label="Result">{"As expected" if r["passed"] else "Not as expected"}</td><td data-label="Way '
                       f'back">{esc(r["recovery"])}</td></tr>' for r in scenarios["results"])
        criteria = "".join(f'<tr><th scope="row" data-label="Condition">{esc(c["text"])}</th><td data-label="Status">'
                           f'{"Shown" if c["met"] else "Open"}</td></tr>' for c in old["criteria"])
        java = run["environment"]["java"]
        body = f"""<h1>Proof</h1>
<p class="lead">{a['checks_passed']} of {a['checks']} checks passed in the saved run of {when(a['recorded_at'])}.</p>
<div class="verdict"><p><strong>Recorded.</strong> Both services ran in containers on one computer: the old one on Java {esc(java['run-8'])}, the new one on Java {esc(java['run-21'])} with PostgreSQL {esc(run['environment']['postgresql'])}. This page shows that run and does not start it again.</p></div>
<h2>What was checked</h2>{tests}
<h2>One group moved, and moved back</h2><p>{len(drill['members'])} of {drill['of']} members moved. Then the new service crashed in the middle of a batch.</p><ol>{steps}</ol>
<h2>Three bad days</h2>{table("Scenarios", [("Scenario", False), ("Result", False), ("Way back", False)], seen)}
<h2>May the old service be switched off?</h2><p><strong>{"Not yet" if old['open'] else "It may be proposed"}.</strong> {len(old['open'])} of {len(old['criteria'])} conditions are open. {esc(old['note'])}</p>
{table("Conditions", [("Condition", False), ("Status", False)], criteria)}
<h2>What this does not show</h2><ul><li>An AI model wrote both services from the same two pages, so both could share a mistake. An AI model also worked out 50 records from the rules, one by one, before either service was added. That lowers the risk and does not remove it.</li><li>170 records and 12 members say nothing about speed or size.</li><li>The member directory and the event broker are MOCKS.</li></ul>
<p class="label">{SEEN}</p>"""
        return self.page("Proof", body, current="proof", who=who)


# Snapshot -------------------------------------------------------------------------------------------------------------


def build(db_path: Path | None = None) -> dict[str, str]:
    """The migration's recorded example, with every version that the gate looked at."""
    from meridian.stages import s26_export, s26_pipeline
    from meridian.web.snapshot import STATIC
    from meridian.web.stage26 import differences
    site, reports, exports = LoyaltySite(static=True), paths.reports(26), paths.exports(26)

    def load(folder: Path, name: str) -> Any:
        return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    run = s26_pipeline.saved_run()
    db, releases = s26_pipeline.open_all(db_path)
    try:
        rows = releases.list(Identity("svc-snapshot", "Snapshot", "service", "t-etec"))
        if not rows or not (exports / "manifest.json").exists():
            raise FileNotFoundError("run `python -m meridian demo` first")
        files = {"index.html": site.home(load(exports, "decisions")["records"], run, load(reports, "business_case"),
                                         load(reports, "developer_study")),
                 "releases.html": site.releases(rows),
                 "waves.html": site.waves(load(reports, "wave_plan"), load(reports, "business_case")),
                 "proof.html": site.proof(load(reports, "acceptance"), run, load(reports, "scenarios_observed"),
                                          load(reports, "retirement"))}
        for r in rows:
            files[f"release-{r['release_id']}.html"] = site.release(r, differences(run, r["candidate"]))
    finally:
        db.close()
    for name in ("app.css", "app.js"):
        files[name] = (STATIC / name).read_text(encoding="utf-8")
    for name in (*(f"{x}.json" for x in s26_export.RECORDS), "manifest.json"):
        files[f"data/{name}"] = (exports / name).read_text(encoding="utf-8")
    for name in ("acceptance", "business_case", "retirement", "releases"):
        files[f"data/report_{name}.json"] = (reports / f"{name}.json").read_text(encoding="utf-8")
    return files
