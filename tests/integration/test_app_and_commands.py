"""The server's own rules and the commands."""

from __future__ import annotations

import http.client
import json
import sqlite3
import threading

import pytest
from helpers import copy_db

from meridian import cli, paths
from meridian.stages import s26_docker
from meridian.web import pages26, server, snapshot

V = "/api/v1/stage26"


@pytest.fixture
def app(demo26_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo26_run[1]))
    s = server.make_server(copy_db(demo26_run[2], tmp_path / "a.db"))
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def call(path, user=None, method="GET", body=None, **headers):
        con = http.client.HTTPConnection("127.0.0.1", s.server_address[1], timeout=30)
        try:
            who = {"X-Meridian-User": user, "Cookie": f"persona={user}"} if user else {}
            con.request(method, path, body, {**who, **{k.replace("_", "-"): v for k, v in headers.items()}})
            r = con.getresponse()
            return r.status, r.read().decode("utf-8"), dict(r.getheaders())
        finally:
            con.close()
    yield call
    s.shutdown()
    s.server_close()
    s.RequestHandlerClass.app.db.close()


def test_unknown_identity_is_401(app):
    assert app(f"{V}/releases")[0] == 401
    assert app(f"{V}/releases", "u-nobody")[0] == 401
    assert app("/modernization", "u-nobody")[0] == 401


def test_the_first_page_and_unknown_addresses(app):
    status, text, headers = app("/")
    assert status == 200 and "Move in two waves" in text and "default-src 'none'" in headers["Content-Security-Policy"]
    for path in ("/agents", "/compare", "/static/../server.py", "/modernization/none"):
        assert app(path)[0] == 404, path


def test_health(app):
    status, text, _ = app("/api/v1/health")
    body = json.loads(text)
    assert status == 200 and body["status"] == "ok" and body["version"] == "1.0.0" and body["release_events"] > 0


def test_only_this_computer(app):
    """Another website cannot drive the app: other hosts, other origins and form posts are refused."""
    path = f"{V}/releases/REL-260008/approve"
    assert app("/", Host="example.org")[0] == 403
    assert app(path, "u-cto-1", "POST", "{}", Origin="http://example.org", Content_Type="application/json")[0] == 403
    assert app(path, "u-cto-1", "POST", "a=1", Content_Type="application/x-www-form-urlencoded")[0] == 400
    status, _, headers = app("/session", None, "POST", "user_id=u-loyalty-1")
    assert status == 303 and "SameSite=Strict" in headers["Set-Cookie"] and headers["Location"] == "/modernization"


def test_text_that_people_type_is_escaped(app, demo26_run):
    gate = next(r["gate_hash"] for r in json.loads(app(f"{V}/releases", "u-cto-1")[1])["releases"]
                if r["release_id"] == "REL-260008")
    body = json.dumps({"action_key": "web:script", "reason": "<script>alert(1)</script>", "gate_hash": gate})
    assert app(f"{V}/releases/REL-260008/decline", "u-cto-1", "POST", body, Content_Type="application/json")[0] == 201
    text = app("/modernization/release/REL-260008", "u-cto-1")[1]
    assert "&lt;script&gt;alert(1)" in text and "<script>alert" not in text


def test_an_error_page_hides_the_details(app, monkeypatch):
    monkeypatch.setattr("meridian.web.stage26.page", lambda *a: 1 / 0)
    status, text, _ = app("/modernization")
    assert status == 500 and "Something went wrong here" in text
    assert "Traceback" not in text and "ZeroDivision" not in text


def test_commands_in_order(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(s26_docker, "available", lambda: False)  # `reset` would also remove containers of this project
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    monkeypatch.setenv("MERIDIAN_DB", str(tmp_path / "x.db"))
    assert cli.main(["export"]) == 1 and "run `demo` first" in capsys.readouterr().out
    assert cli.main(["serve", "--port", "0"]) == 1 and "No data yet" in capsys.readouterr().out
    for command in ("setup", "demo", "demo", "scenarios", "export", "reset"):
        assert cli.main([command]) == 0, command
    text = capsys.readouterr().out
    assert "150 of 150 checks" in text and "120 of 120 records" in text and "3 of 3 passed" in text
    assert "Hygiene scan clean" in text
    assert (paths.snapshot() / "index.html").exists() and not (tmp_path / "x.db").exists()


def test_demo_refuses_a_database_that_is_not_ours(tmp_path, monkeypatch, capsys):
    other = tmp_path / "payroll.db"
    c = sqlite3.connect(other)
    c.execute("CREATE TABLE people (n)")
    c.commit()
    c.close()
    before = other.read_bytes()
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    monkeypatch.setenv("MERIDIAN_DB", str(other))
    assert cli.main(["demo"]) == 1 and cli.main(["reset"]) == 1
    assert "Refused" in capsys.readouterr().out and other.read_bytes() == before


@pytest.mark.parametrize("bad", ["C:\\Users\\someone\\x", "I managed a team of 40", "ghp_" + "a" * 30])
def test_hygiene_scan_blocks_and_writes_nothing(tmp_path, monkeypatch, bad):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    monkeypatch.setattr(pages26, "build", lambda _: {"data/x.json": json.dumps({"note": bad})})
    assert snapshot.write() != []
    assert not paths.snapshot().exists()
