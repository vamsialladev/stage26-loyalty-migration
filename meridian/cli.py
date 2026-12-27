"""Commands: setup, demo, scenarios, test, export, reset, serve, contract. All but `contract` run offline.

`contract` and `setup --services` need Docker. The first time, they fetch images and Java libraries."""

from __future__ import annotations

import argparse
import json
import subprocess  # noqa: S404
import sys

from meridian import __version__, paths
from meridian.core.db import NotSynthetic, reset
from meridian.stages import shared


def cmd_demo(_: argparse.Namespace) -> int:
    from meridian.stages import s26_pipeline
    try:
        reset(paths.db_path())
        out = s26_pipeline.demo()
    except RuntimeError as exc:  # also a database that is not ours
        print(f"Refused: {exc}")
        return 1
    r = out["results"]
    run, bc = r["run"], r["business_case"]
    first, stopped = run["gate_history"][0], [g for g in run["gate_history"] if g["verdict"] == "stopped"]
    total = first["batches"]["batch_120"]["summary"]["old"]["records"]
    print("Loyalty migration (fictional company, synthetic data, nothing is deployed)")
    print(f"  Recorded run of {run['recorded_at']}: {run['checks_passed']} of {run['checks_total']} checks. "
          "`contract` runs it again and needs Docker")
    print(f"  Old and new service: the same answer for {total - len(first['batches']['batch_120']['records'])} of "
          f"{total} records")
    print(f"  The gate stopped {len(stopped)} versions that were wrong on purpose")
    print(f"  {bc['summary']} (projected)")
    print(f"  Loyalty case: {r['case']['status']}")
    print(f"  Exports: {sum(f['count'] for f in out['manifest']['files'])} records in {paths.exports()}")
    return 0


def cmd_contract(_: argparse.Namespace) -> int:
    """Both loyalty services, for real, in containers."""
    from meridian.stages import s26_contract, s26_docker
    if not s26_docker.available():
        print("Docker does not answer. Start it and try again. `demo` shows the saved run without it.")
        return 1
    try:
        out = s26_contract.run()
    except s26_docker.LabError as exc:
        print(f"Stopped: {exc}")
        return 1
    for g in out["gate_history"]:
        named = sum(len(b["records"]) for b in g["batches"].values())
        print(f"  {g['candidate']}: {g['verdict']}{f', {named} records with two answers' if named else ''}")
    good = out["checks_passed"] == out["checks_total"]
    print(f"{out['checks_passed']} of {out['checks_total']} checks passed in {out['seconds']['run']} seconds. "
          f"{'Saved.' if good else 'Nothing was saved.'}")
    return 0 if good else 1


def cmd_setup(args: argparse.Namespace) -> int:
    if args.services:
        from meridian.stages import s26_docker
        try:
            if not s26_docker.available():
                raise s26_docker.LabError("Docker does not answer")
            print(f"{s26_docker.check_space():.0f} GB free. Building both loyalty services, first time a few minutes")
            print(f"  Built: {', '.join(s26_docker.build_all())}")
        except s26_docker.LabError as exc:
            print(f"Stopped: {exc}")
            return 1
    if sys.version_info < (3, 11):  # noqa: UP036
        print("Python 3.11 or newer is needed.")
        return 1
    shared.open_store().close()
    print(f"Ready. Loyalty migration {__version__}, database at {paths.db_path()}")
    return 0


def cmd_scenarios(_: argparse.Namespace) -> int:
    from meridian.stages import s26_scenarios
    out = s26_scenarios.run_all()
    shared.write_json(paths.reports() / "scenarios_observed.json", out)
    for r in out["results"]:
        print(f"  {r['scenario']} {r['name']}: "
              f"{'passed' if r['passed'] else 'FAILED ' + json.dumps(r['differences'])}")
    print(f"{out['passed']} of {out['total']} passed")
    return 0 if out["passed"] == out["total"] else 1


def cmd_test(args: argparse.Namespace) -> int:
    return subprocess.call([sys.executable, "-m", "pytest", *args.rest])  # noqa: S603


def cmd_export(_: argparse.Namespace) -> int:
    from meridian.web import snapshot
    folder = paths.exports()
    problems = shared.verify(folder) if (folder / "manifest.json").exists() else ["run `demo` first"]
    problems = problems or snapshot.write()
    for p in problems:
        print(f"  PROBLEM {p}")
    print("Export blocked." if problems else f"Snapshot written to {paths.snapshot()}. Hygiene scan clean.")
    return 1 if problems else 0


def cmd_reset(_: argparse.Namespace) -> int:
    try:
        print("Synthetic database removed." if reset(paths.db_path()) else "Nothing to reset.")
    except NotSynthetic as exc:
        print(f"Refused: {exc}")
        return 1
    from meridian.stages import s26_docker
    if s26_docker.WORK.exists() and s26_docker.available():  # only if Docker was ever used here
        print(f"{len(s26_docker.clean())} containers and networks of this project removed.")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from meridian.web import server
    return server.run(args.port)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m meridian", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn, text in (
            ("demo", cmd_demo, "rebuild everything from the saved run and write reports and exports"),
            ("contract", cmd_contract, "run both loyalty services in Docker, compare them and save the run"),
            ("scenarios", cmd_scenarios, "run every scenario fixture"),
            ("export", cmd_export, "write the read-only public snapshot after a hygiene scan"),
            ("reset", cmd_reset, "delete the synthetic database (refuses any other file)")):
        sub.add_parser(name, help=text).set_defaults(fn=fn)
    u = sub.add_parser("setup", help="check Python and create the local database")
    u.add_argument("--services", action="store_true", help="also build the loyalty services, which needs Docker")
    u.set_defaults(fn=cmd_setup)
    t = sub.add_parser("test", help="run pytest; extra arguments are passed on")
    t.add_argument("rest", nargs=argparse.REMAINDER)
    t.set_defaults(fn=cmd_test)
    s = sub.add_parser("serve", help="start the local app on localhost")
    s.add_argument("--port", type=int, default=8026)
    s.set_defaults(fn=cmd_serve)
    args, more = p.parse_known_args(argv)
    if args.cmd == "test":  # options such as -k belong to pytest
        args.rest = [*args.rest, *more]
    elif more:
        p.error(f"unrecognized arguments: {' '.join(more)}")
    return args.fn(args)
