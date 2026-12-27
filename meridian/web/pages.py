"""The shell of every page. The live app and the read-only snapshot use it; `static=True` leaves out every form."""

from __future__ import annotations

from html import escape
from typing import Any

from meridian.core.approvals import Identity
from meridian.stages.shared import identities


def esc(x: Any) -> str:
    return escape(str(x), quote=True)


def words(x: str) -> str:
    return esc(x.replace("_", " "))


def when(ts: str) -> str:
    return ts.replace("T", " ").removesuffix(":00Z").rstrip("Z") + " UTC"


def table(label: str, head: list[tuple[str, bool]], rows: str, caption: str = "", stack: bool = True,
          ident: str = "") -> str:
    cols = "".join(f'<th scope="col"{" class=num" if num else ""}>{escape(h)}</th>' for h, num in head)
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="{esc(label)}">'
            f'<table{" id=" + ident if ident else ""}{" class=stack" if stack else ""}>'
            + (f"<caption>{caption}</caption>" if caption else "")
            + f"<thead><tr>{cols}</tr></thead><tbody>{rows}</tbody></table></div>")


class Site:
    brand = ""
    nav: tuple[tuple[str, str], ...] = ()
    root = "/"

    def __init__(self, static: bool = False):
        self.static = static

    def url(self, page: str) -> str:
        if self.static:
            return "index.html" if page == "home" else f"{page.replace('/', '-')}.html"
        return self.root if page == "home" else f"{self.root}/{page}"

    def asset(self, name: str) -> str:
        return name if self.static else f"/static/{name}"

    def notice(self) -> str:
        raise NotImplementedError

    def page(self, title: str, body: str, *, current: str = "", who: Identity | None = None) -> str:
        links = "".join(
            f'<li><a href="{self.url(k)}"{" aria-current=page" if k == current else ""}>{esc(v)}</a></li>'
            for k, v in self.nav)
        persona = "" if self.static else self._persona(who)
        return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{esc(title)} · {self.brand}</title>
<link rel="stylesheet" href="{self.asset('app.css')}">
<link rel="icon" href="data:,">
<script src="{self.asset('app.js')}" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="notice"><div class="wrap"><p>{self.notice()}</p></div></div><div class="wrap"><div class="bar"><a class="brand" href="{self.url('home')}">{self.brand}</a><nav aria-label="Main"><ul>{links}</ul></nav>{persona}</div></div></header>
<main id="main"><div class="wrap">
{body}
</div></main>
</body>
</html>
"""

    @staticmethod
    def _persona(who: Identity | None) -> str:
        opts = "".join(f'<option value="{i.user_id}"{" selected" if who and i.user_id == who.user_id else ""}>'
                       f'{esc(i.name)} ({esc(words(i.role))})</option>' for i in identities().values())
        return ('<form class="inline" method="post" action="/session"><div><label for="persona">Viewing as</label>'
                f'<select id="persona" name="user_id">{opts}</select></div><button class="quiet">Switch</button></form>')

    @staticmethod
    def reason_field(ident: str, label: str = "Reason (kept on record)") -> str:
        return (f'<label for="{ident}">{esc(label)}</label><textarea id="{ident}" name="reason" rows="2" minlength="5" '
                'maxlength="500" required></textarea><p></p>')

    @staticmethod
    def hidden(**fields: Any) -> str:
        return "".join(f'<input type="hidden" name="{k}" value="{esc(v)}"{" data-scale=1" if isinstance(v, int) else ""}>'
                       for k, v in fields.items())

    def error(self, code: int, message: str, who: Identity | None = None, path: str = "") -> str:
        title = {403: "You cannot open this", 404: "We could not find that"}.get(code, "That did not work")
        return self.page(title, f'<h1>{title}</h1><p>{esc(message)}</p><p><a href="{self.root}">Go to the decision page</a>, '
                                'or switch who you are viewing as at the top.</p>', who=who)
