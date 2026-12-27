from __future__ import annotations

import os
import threading

import pytest
from helpers import copy_db

pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import Error, sync_playwright
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Error as exc:
            if os.environ.get("CI"):
                raise
            pytest.skip(f"Chromium is not installed: {exc}")
        yield b
        b.close()


@pytest.fixture
def migration_site(demo26_run, tmp_path, monkeypatch):
    """After the demo: one release waits for the CTO."""
    from meridian.web import server
    monkeypatch.setenv("MERIDIAN_OUT", str(demo26_run[1]))
    s = server.make_server(copy_db(demo26_run[2], tmp_path / "migration.db"))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://localhost:{s.server_address[1]}"
    s.shutdown()
    s.server_close()
    s.RequestHandlerClass.app.db.close()


@pytest.fixture
def open_page(browser, migration_site):
    """Open a page as a persona. Any console error or failed request ends the test unless it is expected."""
    contexts, problems = [], []

    def go(path, user="u-cto-1", width=1280, dark=False, expect_errors=False):
        ctx = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce",
                                  color_scheme="dark" if dark else "light")
        ctx.add_cookies([{"name": "persona", "value": user, "url": migration_site}])
        page = ctx.new_page()
        if not expect_errors:
            page.on("console", lambda m: problems.append(f"{path}: {m.text}") if m.type == "error" else None)
            page.on("pageerror", lambda e: problems.append(f"{path}: {e}"))
            page.on("requestfailed", lambda r: problems.append(f"{path}: {r.url} failed"))
        page.goto(migration_site + path)
        contexts.append(ctx)
        return page
    yield go
    for c in contexts:
        c.close()
    assert problems == []
