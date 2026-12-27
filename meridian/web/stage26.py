"""Routes for the loyalty migration: `/api/v1/stage26/...` and the pages under `/modernization`."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any

from meridian import paths
from meridian.core import evidence
from meridian.core.approvals import Identity, require_role
from meridian.core.clock import START, iso
from meridian.stages import s26_pipeline
from meridian.stages.s26_release import READERS, Releases
from meridian.stages.shared import InvalidRequest, NotFound
from meridian.web.pages26 import LoyaltySite

if TYPE_CHECKING:
    from meridian.web.server import App

PREFIX = "/modernization"
RELEASE = r"(REL-\d{6})"
FIELDS = {"recommend": ("action_key", "reason"), "approve": ("action_key", "reason", "gate_hash"),
          "decline": ("action_key", "reason", "gate_hash"), "appeal": ("action_key", "reason")}


def attach(app: App) -> None:
    app.loyalty_site, app.releases = LoyaltySite(), Releases(app.db)


def site(app: App) -> Any:
    return app.loyalty_site


def report(name: str, folder: str = "reports") -> Any:
    path = (paths.reports(26) if folder == "reports" else paths.exports(26)) / f"{name}.json"
    if not path.exists():
        raise NotFound("The reports are missing. Run `python -m meridian demo` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def saved_run() -> dict[str, Any]:
    try:
        return s26_pipeline.saved_run(check=False)
    except s26_pipeline.NoRun as exc:
        raise NotFound(str(exc)) from exc


def differences(run: dict[str, Any], candidate: str) -> dict[str, Any]:
    return next((g["batches"] for g in run["gate_history"] if g["candidate"] == candidate), {})


def api(app: App, method: str, path: str, query: dict[str, str], body: dict[str, Any], who: Identity) \
        -> tuple[int, dict[str, Any]]:
    require_role(who, *READERS)
    if method == "GET":
        if path == "/releases":
            return 200, {"releases": app.releases.list(who)}
        if m := re.fullmatch(f"/releases/{RELEASE}", path):
            v = app.releases.view(m[1])
            return 200, {**v, "batches": differences(saved_run(), v["candidate"])}
        if path == "/wave-plan":
            return 200, report("wave_plan")
        if path == "/retirement":
            return 200, report("retirement")
        if path == "/contract-run":
            return 200, saved_run()
    if method == "POST" and (m := re.fullmatch(f"/releases/{RELEASE}/({'|'.join(FIELDS)})", path)):
        wrong = sorted(set(body) ^ set(FIELDS[m[2]]))
        if wrong:
            raise InvalidRequest(f"send exactly {', '.join(FIELDS[m[2]])}. Wrong or missing: {', '.join(wrong)}")
        with app.write_lock:
            out = getattr(app.releases, m[2])(who, m[1], **body)
        return 200 if out["replayed"] else 201, out
    raise NotFound("no such address")


def page(app: App, path: str, query: dict[str, str], who: Identity) -> str:
    require_role(who, *READERS)
    s = app.loyalty_site
    if m := re.fullmatch(f"{PREFIX}/release/{RELEASE}", path):
        v = app.releases.view(m[1])
        return s.release(v, differences(saved_run(), v["candidate"]), who)
    if path == f"{PREFIX}/releases":
        return s.releases(app.releases.list(who), who)
    if path == f"{PREFIX}/waves":
        return s.waves(report("wave_plan"), report("business_case"), who)
    if path == f"{PREFIX}/proof":
        return s.proof(report("acceptance"), saved_run(), report("scenarios_observed"), report("retirement"), who)
    if path != PREFIX:
        raise NotFound("There is no page at this address.")
    now = iso(START)
    stale = frozenset(e["evidence_id"] for e in evidence.all_records(app.db, "EV-26")
                      if not evidence.is_current(e, now))
    return s.home(report("decisions", "exports")["records"], saved_run(), report("business_case"),
                  report("developer_study"), who, stale)
