"""Shared HTML helpers, icon loading and the stylesheet loader."""
import re
from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import quote

from moods import MOODS

_HERE = Path(__file__).parent
_CSS = (_HERE / "style.css").read_text(encoding="utf-8")

# Sidebar page -> icon file. Keys are the page URL paths used in app.py.
NAV_ICONS = {
    "/": "house",
    "/similar": "paint-board-brush",
    "/mood": "thought",
    "/dna": "dna",
    "/insights": "chart-bar-vertical",
}


def mood_key(name):
    """CSS-safe key for a mood's card container (used for st.container(key=...))."""
    return f"mood_card_{name.lower()}"


@lru_cache(maxsize=None)
def icon_svg(name):
    """Inline markup for icons/<name>.svg. Size and colour come from CSS (currentColor)."""
    raw = (_HERE / "icons" / f"{name}.svg").read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", raw).strip()


def _mood_css():
    """Background and text colour for each mood card."""
    rules = []
    for name, m in MOODS.items():
        k = mood_key(name)
        rules.append(
            f".st-key-{k} {{ background: {m['color']} !important; border-color: {m['color']} !important; }}"
            f" .st-key-{k} h3, .st-key-{k} [data-testid='stCaptionContainer'],"
            f" .st-key-{k} [data-testid='stCaptionContainer'] p {{ color: {m['text']} !important; }}"
            f" .st-key-{k} [data-testid='stCaptionContainer'] {{ opacity: 1 !important; }}"
            # The mood's own button colour (contrasts with its card), filled text, and a ring on the selected one.
            f" .st-key-{k} [data-testid^='stBaseButton-'] {{ background: {m['button']} !important; border-color: {m['button']} !important; color: {m['button_text']} !important; }}"
            f" .st-key-{k} [data-testid^='stBaseButton-'] * {{ color: inherit !important; }}"
            f" .st-key-{k} [data-testid^='stBaseButton-']:hover {{ filter: brightness(1.12); background: {m['button']} !important; }}"
            f" .st-key-{k} [data-testid='stBaseButton-primary'] {{ outline: 2px solid #FFF7EE; outline-offset: 2px; }}"
        )
    return " ".join(rules)


def _nav_icon_css():
    """Replace each sidebar page's emoji with its SVG, drawn as a mask so it takes the link's text colour."""
    rules = []
    for path, name in NAV_ICONS.items():
        href = f'[href$="{path}"]'   # hrefs are absolute URLs, so match the end of the path
        sel = f'a[data-testid="stSidebarNavLink"]{href} [data-testid="stIconEmoji"]'
        url = "url(\"data:image/svg+xml," + quote(icon_svg(name)) + "\")"
        rules.append(
            f"{sel} {{ display: inline-block !important; width: 1.25rem; height: 1.25rem; font-size: 0 !important;"
            f" line-height: 0; background: currentColor; -webkit-mask: {url} center / contain no-repeat;"
            f" mask: {url} center / contain no-repeat; }}"
        )
    return " ".join(rules)


def css():
    """Minified <style> block. Inject it with st.markdown(..., unsafe_allow_html=True)."""
    flat = re.sub(r"/\*.*?\*/", "", _CSS, flags=re.S)
    flat = re.sub(r"\s+", " ", flat).strip()
    return f"<style>{flat} {_mood_css()} {_nav_icon_css()}</style>"


def _link(r):
    return escape(r["met_url"])


def strip(rows):
    imgs = "".join(
        f'<a class="as-frame" href="{_link(r)}" target="_blank" rel="noopener noreferrer">'
        f'<img loading="lazy" src="{escape(r["image"])}" alt="{escape(r["title"])}"></a>'
        for _, r in rows.iterrows())
    return f'<div class="as-strip">{imgs}</div>'
