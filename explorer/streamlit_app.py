"""Loyalty Migration Results Explorer: the saved results of the migration, read-only.

It reads committed files in `reports/stage-26/` and `exports/stage-26/`. It calls no AI model, needs no key and no
database, starts neither loyalty service and saves nothing. Run it from the root of the repository:

    python -m pip install -r explorer/requirements.txt
    python -m streamlit run explorer/streamlit_app.py

Fictional company, synthetic data.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from explorer import figures as fx  # noqa: E402

REPO = "https://github.com/vamsialladev/stage26-loyalty-migration"
CASE_STUDY = "https://vamsialla.com/projects/loyalty-migration.html"
COLOURS = {"PASS": "green", "STOPPED": "red", "OPEN": "orange"}
BATCHES = {"batch_120": "The 120 fixed records", "hand_worked": "The 50 extra records, answers worked out by an AI model"}
STEPS = {"parity_tests": "Tests", "wave_1": "First group", "wave_2": "Everybody else"}
SCOPES = {"all_members": "All members", "wave_1_only": "First group only", "tests_only": "Nobody, tests only"}


def md(text: str) -> str:
    """Streamlit reads a pair of dollar signs as a formula, so every one is escaped."""
    return text.replace("$", r"\$")


def when(ts: str) -> str:
    return ts.replace("T", " ").rstrip("Z") + " UTC"


def answer(x: dict[str, Any]) -> str:
    more = f"{int(x['points']):+,} points" if x["points"] else x["reason"].lower().replace("_", " ")
    return x["result"].capitalize() + (f", {more}" if more else "")


def quarter(x: Any) -> str:
    return f"Q{x}" if isinstance(x, int) else "After this year"


def source(f: fx.Figure, key: str) -> None:
    with st.popover("Source", key=f"src-{key}-{f.id}"):
        st.markdown(md(f"**{f.label}:** {fx.value(f)}  \n{fx.basis(f)}"))
        st.code("\n".join(f"{x} = {fx.stored(f.file, x)}" for x in f.fields), language=None, wrap_lines=True)
        if f.fmt == "usd":
            st.caption("Money is stored in cents.")
        st.markdown(f"[{f.file}]({REPO}/blob/main/{f.file})")


def rows(figures: list[fx.Figure], group: str) -> None:
    for f in (x for x in figures if x.group == group):
        name, value, result, button = st.columns([5, 2.4, 1.2, 1.4], vertical_alignment="center")
        name.markdown(md(f.label + (f"  \n:gray[{f.note}]" if f.note else "")))
        value.markdown(md(f"**{fx.value(f)}**"))
        result.markdown(f":{COLOURS[f.result]}-badge[{f.result}]" if f.result else "")
        with button:
            source(f, group)


def decision_tab(figures: list[fx.Figure]) -> None:
    d, *others = fx.records("decisions")
    st.warning(md(f"**{d['recommendation']}** {d['rationale']}"))
    main = [f for f in figures if f.group == "decision"]
    for column, f in zip(st.columns(len(main)), main, strict=True):
        with column:
            st.metric(f.label, md(fx.value(f)), help=md(f.note))
            source(f, "top")
    st.subheader("What was considered")
    st.table(
        [
            {
                "Option": md(a["name"]),
                "Decision": "Recommended" if a["chosen"] else "Not recommended",
                "Why": md(a["reason"]),
            }
            for a in d["alternatives"]
        ]
    )
    left, right = st.columns(2)
    left.markdown(md(f"**Who disagreed**  \n{d['dissent']}"))
    right.markdown(md(f"**What sends a group back**  \n{d['rollback_trigger']}"))
    st.markdown(md(f"**Where it stands**  \n{d['approval_status']}"))
    for x in others:
        with st.expander(md(f"{x['question']} {x['recommendation']}")):
            st.markdown(md(x["rationale"]))
            st.markdown(md(f"**Who disagreed:** {x['dissent']}"))
    st.caption("The people who recommend, disagree and decide are simulated. Decision dates follow a simulated 2027 calendar.")


def same_tab(figures: list[fx.Figure]) -> None:
    st.markdown("The same records went through both services. The answers were compared one by one, and the files to the byte.")
    rows(figures, "same")
    a = fx.report("acceptance")
    st.subheader("What the saved run checked")
    st.table(
        [
            {
                "Test": t["test"].removeprefix("test_").replace("_", " ").capitalize(),
                "Checks passed": f"{t['passed']} of {t['total']}",
            }
            for t in a["tests"]
        ]
    )
    st.caption(f"Run of {when(a['recorded_at'])}. 170 records and 12 members say nothing about speed or size. Synthetic · measured.")


def faults_tab(figures: list[fx.Figure]) -> None:
    st.markdown(
        "Six versions were made wrong on purpose: five planted mistakes, and one change that an AI model wrote. "
        "The figures count the records where the two services disagreed."
    )
    rows(figures, "faults")
    st.subheader("Open one version")
    run = fx.report("contract_run")
    versions = {g["candidate"]: g for g in run["gate_history"]}
    pick = st.selectbox(
        "Version",
        list(versions),
        index=list(versions).index("fault-half-up"),
        key="version",
        format_func=lambda k: f"{k}: {versions[k]['what']}",
    )
    batch = st.radio("Records", list(BATCHES), format_func=BATCHES.get, horizontal=True, key="batch")
    b = versions[pick]["batches"][batch]
    old, new = b["summary"]["old"], b["summary"]["new"]
    st.markdown(
        f"**{len(b['records'])} records with two answers.** "
        + (
            "Each service agrees with its own totals."
            if all(b["reconciled"].values())
            else "A service does not agree with its own totals."
        )
    )
    st.table(
        [
            {"Count": label, "Old service": f"{old[k]:,}", "New service": f"{new[k]:,}"}
            for k, label in (("posted", "Posted"), ("ignored", "Ignored as repeats"), ("rejected", "Rejected"), ("points_posted", "Points posted"))
        ]
    )
    if b["records"]:
        st.dataframe(
            [
                {
                    "Line": x["line"],
                    "Record": x["txn_id"],
                    "Member": x["member_id"] or "none",
                    "Old service": answer(x["old"]),
                    "New service": answer(x["new"]),
                }
                for x in b["records"]
            ],
            hide_index=True,
            width="stretch",
        )
    st.caption("Members are made-up numbers. There are no names. Synthetic · measured.")


def cost_tab(figures: list[fx.Figure]) -> None:
    rows(figures, "cost")
    b, w, r = fx.report("business_case"), fx.report("wave_plan"), fx.report("retirement")
    st.caption(f"Not in these figures: {', '.join(x[0].lower() + x[1:] for x in b['not_included'])}.")
    st.subheader("When members would move")
    st.table(
        [
            {
                "Capacity plan": p["plan_name"] + (" (current)" if p["active"] else ""),
                **{STEPS[s["step"]]: quarter(s["quarter"]) + (" (moved)" if s["moved"] else "") for s in p["steps"]},
                "Who moves this year": SCOPES[p["scope"]],
            }
            for p in w["plans"]
        ]
    )
    st.caption("If hiring stops, members move later, and fewer may move this year. The tests keep their quarter in every plan. Synthetic · projected.")
    st.subheader("May the old service be switched off?")
    st.markdown(f"**Not yet:** {len(r['open'])} of {len(r['criteria'])} conditions are open.")
    st.table([{"Condition": c["text"], "Status": "Shown" if c["met"] else "Open"} for c in r["criteria"]])


def evidence_tab(figures: list[fx.Figure]) -> None:
    text = st.text_input("Search the figures", key="search")
    shown = fx.search(figures, text)
    st.caption(f"Showing {len(shown)} of {len(figures)} figures.")
    st.dataframe(
        [{"Figure": f.label, "Value": fx.value(f), "Basis": fx.basis(f), "File": f.file} for f in shown],
        hide_index=True,
        width="stretch",
    )
    st.subheader("What is still open")
    st.table([{"Risk": x["what"], "Next step": x["next_step"], "Owner": x["owner"]} for x in fx.records("remaining_risks")])
    st.subheader("The evidence register")
    st.dataframe(
        [
            {"ID": e["evidence_id"], "Method": e["method"], "Status": e["status"], "Limits": e["limitations"], "File": e["artifact"]}
            for e in fx.records("evidence")
        ],
        hide_index=True,
        width="stretch",
    )
    m = fx.data(f"{fx.EXPORTS}/manifest.json")
    st.caption(f"Made by revision `{m['code_revision'][:7]}` of the private working repository.")


def main() -> None:
    st.set_page_config(page_title="Loyalty Migration Results Explorer", page_icon="🔁", layout="wide")
    st.title("Loyalty Migration Results Explorer")
    st.markdown(
        "When may a new Java 21 service take over loyalty points from an old Java 8 one? These are the **saved "
        "results**. Nothing runs here, and every headline figure has a **Source** button."
    )
    st.info(
        "**Fictional company, synthetic data. No AI model is called.** An AI model wrote both services and worked out the "
        "answers to the 50 extra records, so they could share a mistake. No independent person has reviewed this, and nothing is deployed."
    )
    figures = fx.load()
    tabs = st.tabs([*fx.GROUPS.values(), "Evidence"])
    for tab, show in zip(tabs, (decision_tab, same_tab, faults_tab, cost_tab, evidence_tab), strict=True):
        with tab:
            show(figures)
    st.divider()
    st.caption(
        f"[Case study]({CASE_STUDY}) · [Code and reports]({REPO}) · Read-only: no model, no key, no sign-in. Built by Vamsi Alla, AI-assisted."
    )


main()
