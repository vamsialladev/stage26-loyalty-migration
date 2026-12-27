from __future__ import annotations

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.browser
AXE = Path(os.environ.get("AXE_PATH", Path(__file__).parents[2] / "node_modules/axe-core/axe.min.js"))
LEAD, CTO, OWNER = "u-platform-1", "u-cto-1", "u-loyalty-1"
READY, STOPPED = "REL-260008", "REL-260002"
PAGES = [("/modernization", CTO), ("/modernization/releases", LEAD), ("/modernization/waves", CTO),
         ("/modernization/proof", OWNER), (f"/modernization/release/{STOPPED}", LEAD),
         (f"/modernization/release/{READY}", CTO), (f"/modernization/release/{READY}", OWNER),
         ("/modernization/release/REL-260001", LEAD)]


def test_keyboard_only_release(migration_site, open_page):
    """No mouse: open the waiting release from the list, give a reason, approve, read the answer."""
    page = open_page("/modernization/releases", CTO)

    def tab_to(selector):
        for _ in range(90):
            page.keyboard.press("Tab")
            if page.evaluate("s => document.activeElement.matches(s)", selector):
                assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none"
                return
        raise AssertionError(f"Tab never reached {selector}")
    tab_to(f"a[href$='{READY}']")
    page.keyboard.press("Enter")
    page.wait_for_url(f"**/modernization/release/{READY}")
    tab_to("#approve-reason")
    page.keyboard.type("Same answers in both services")
    tab_to("form[data-api$=approve] button")
    page.keyboard.press("Enter")
    expect(page.locator("form[data-api$=approve] [role=status]")).to_have_text("Approved.")
    assert page.evaluate("document.activeElement.matches('[data-reload]')")
    page.keyboard.press("Enter")
    expect(page.locator(".lead")).to_contain_text("Status: Approved")
    assert "Chief Technology Officer" in page.inner_text("main")


def test_appeal_in_the_browser(migration_site, open_page):
    page = open_page(f"/modernization/release/{READY}", OWNER)
    page.fill("#appeal-reason", "Support staff are not trained yet")
    page.click("form[data-api$=appeal] button")
    expect(page.locator("form[data-api$=appeal] [role=status]")).to_have_text("Appealed.")
    page = open_page(f"/modernization/release/{READY}", CTO)
    assert "Status: Appealed" in page.inner_text(".lead") and page.locator("form[data-api$=approve]").count() == 0


def test_a_stopped_release_names_the_records(migration_site, open_page):
    page = open_page(f"/modernization/release/{STOPPED}", CTO)
    assert "Stopped by the gate" in page.inner_text(".lead") and "Nobody can approve it" in page.inner_text("main")
    assert page.locator("form[data-api$=approve]").count() == 0
    rows = page.get_by_role("region", name="Differences, The 120 fixed records").locator("tbody tr")
    assert rows.count() == 14
    assert "Only the comparison names the wrong records" in page.inner_text("main")


def test_release_filter_and_empty_state(migration_site, open_page):
    page = open_page("/modernization/releases", CTO)
    for state, n in (("stopped", 6), ("awaiting_approval", 1), ("ready", 1), ("declined", 0), ("", 8)):
        page.select_option("#state", state)
        assert int(page.inner_text("#shown")) == page.locator("#releases tbody tr:visible").count() == n
        assert page.locator("#none").is_visible() == (n == 0)


@pytest.mark.parametrize("width", [375, 1280])
def test_migration_pages_at_two_widths_without_errors(migration_site, open_page, width):
    for path, user in PAGES:
        page = open_page(path, user, width)
        assert page.evaluate("document.documentElement.scrollWidth") <= width, f"{path} scrolls sideways at {width}"
        assert page.locator("h1").count() == 1, path
        if width == 375:
            cut = "[...document.querySelectorAll('main .scroll')].filter(e => e.scrollWidth > e.clientWidth + 1).length"
            assert page.evaluate(cut) == 0, path


@pytest.mark.parametrize("dark", [False, True])
def test_migration_pages_pass_axe(migration_site, open_page, dark):
    if not AXE.exists():
        pytest.skip("axe-core is not installed; set AXE_PATH")
    for path, user in PAGES:
        page = open_page(path, user, dark=dark)
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        page.evaluate(AXE.read_text(encoding="utf-8"))
        assert page.evaluate("axe.run().then(r => r.violations.map(v => v.id + ': ' + v.nodes[0].html))") == [], path


def test_error_page_says_what_to_do(migration_site, open_page):
    page = open_page("/modernization/waves", "u-analyst-1", expect_errors=True)
    assert page.inner_text("h1") == "You cannot open this"
