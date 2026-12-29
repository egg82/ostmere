"""The page the visitor is served (ashfall_app/web/page.py): what it loads, and the small documents beside it."""

import re
from pathlib import Path
from urllib.parse import urlparse

from fastapi.testclient import TestClient

from ashfall_app.page_config import page_config
from ashfall_app.web import app as web
from ashfall_app.web import og

UMAMI = "https://stats.example/script.js"
FOREIGN = re.compile(r"(?:https?:)?//([\w-]+(?:\.[\w-]+)+)")   # an absolute or protocol-relative address: its host


def foreign_origins(text: str, allowed: set[str]) -> set[str]:
    """Every host the text names that is not in `allowed`; the visitor's browser would send it their address."""
    return {host for host in FOREIGN.findall(text) if host not in allowed}


def test_the_origin_probe_sees_a_foreign_host_and_lets_the_configured_one_pass():
    html = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=X"><img src="//cdn.example/a.png">'
    assert foreign_origins(html, set()) == {"fonts.googleapis.com", "cdn.example"}
    assert foreign_origins(html, {"cdn.example"}) == {"fonts.googleapis.com"}
    assert foreign_origins("<a href='/privacy'>x</a> // a comment", set()) == set()


def test_the_shell_names_no_origin_but_its_own_and_the_configured_tracker():
    """Fonts, scripts and styles come from this app: a third-party address in the page tells that host every visitor's
    IP. The tracker's script is added by the page from page-config.json (telemetry.ts), never written into the shell."""
    config = page_config({"ASHFALL_UMAMI_SCRIPT_URL": UMAMI, "ASHFALL_UMAMI_WEBSITE_ID": "site"})
    assert config.umami is not None
    allowed = {urlparse(config.umami.script_url).hostname or "", urlparse(og.SITE_URL).hostname or ""}   # the preview tags name the site itself
    shell = TestClient(web.create_app()).get("/")
    assert shell.status_code == 200 and "<title>The Breaking of Ostmere</title>" in shell.text
    assert foreign_origins(shell.text, allowed) == set()


PAGES = ["/", "/privacy"]
FONT_FILES = re.findall(r"url\(([\w.-]+)\)", (Path(__file__).parent.parent.parent / "ashfall_app" / "static" / "fonts" / "fonts.css").read_text())


def test_the_fonts_every_page_uses_are_served_by_the_app():
    client = TestClient(web.create_app())
    for page in PAGES:
        text = client.get(page).text
        assert "/fonts/fonts.css" not in text and text.count("@font-face") == 4, page   # inline: no request blocks the paint
        assert re.findall(r"url\((/fonts/[\w.-]+)\)", text) == [f"/fonts/{n}" for n in FONT_FILES], page
    css = client.get("/fonts/fonts.css")
    assert css.status_code == 200 and css.headers["content-type"].startswith("text/css")
    declared = re.findall(r"url\(([\w.-]+)\)", css.text)
    assert declared == FONT_FILES   # Alegreya Sans (two), IM Fell English SC and the journal's hand
    for name in declared:
        got = client.get(f"/fonts/{name}")
        assert got.status_code == 200 and got.headers["content-type"] == "font/woff2" and got.content[:4] == b"wOF2", name


def test_the_privacy_page_is_html_in_the_games_look_and_names_no_foreign_origin():
    got = TestClient(web.create_app()).get("/privacy")
    assert got.status_code == 200 and got.headers["content-type"].startswith("text/html")
    assert "<title>Privacy · The Breaking of Ostmere</title>" in got.text and "__Host-ashfall_session" in got.text
    assert "IM Fell English SC" in got.text and "#0d0e10" in got.text
    assert foreign_origins(got.text, set()) == set()
