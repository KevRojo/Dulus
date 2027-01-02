"""Live feed behind Dulus Radio.

News used to need a release. The boot board and /news now read the public feed
at dulus.ai, and fall back to the last copy seen and then to the docs/news.md
that shipped with the package, so being offline never costs more than a moment.

`DULUS_RADIO_URL` overrides the source; setting it empty turns the feed off.
"""
from __future__ import annotations

import os
import re
import threading
from pathlib import Path

# The same feed twice. dulus.ai sits behind Cloudflare's browser check, which
# turns Python clients away, so the Worker's own address goes first.
DEFAULT_URLS = (
    "https://dulus-radio.dulus.workers.dev/dulus-public-radio.md",
    "https://dulus.ai/dulus-public-radio.md",
)
_TIMEOUT = 4.0
_MAX_BYTES = 128 * 1024
_MAX_ENTRY = 4000
# The text comes from the network and goes to a terminal: no escape sequences,
# no bidi overrides.
_CONTROL = re.compile(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
_VERSION = re.compile(r"\bv(\d+\.\d+\.\d+)")

_lock = threading.Lock()
_worker: threading.Thread | None = None
_live = ""


def feed_urls() -> tuple[str, ...]:
    raw = os.environ.get("DULUS_RADIO_URL")
    if raw is None:
        return DEFAULT_URLS
    return (raw.strip(),) if raw.strip() else ()


def _cache_file() -> Path:
    from config import CONFIG_DIR
    return Path(CONFIG_DIR) / "cache" / "dulus-radio.md"


def clean(text: str) -> str:
    """Terminal-safe text, or "" when it holds no dispatches."""
    text = _CONTROL.sub("", text.replace("\r\n", "\n").replace("\r", "\n")).strip()
    return text if re.search(r"^- \S", text, re.M) else ""


def _fetch(url: str) -> str:
    """One source's dispatches, or "" when it doesn't serve them."""
    import requests
    from importlib.metadata import version

    try:
        agent = f"dulus-cli/{version('dulus')}"
    except Exception:
        agent = "dulus-cli/dev"
    with requests.get(url, headers={"User-Agent": agent}, timeout=_TIMEOUT,
                      stream=True, allow_redirects=False) as res:
        if res.status_code != 200:
            return ""
        raw = b""
        for chunk in res.iter_content(8192):
            raw += chunk
            if len(raw) > _MAX_BYTES:
                return ""
    return clean(raw.decode("utf-8", "replace"))


def _download() -> None:
    global _live
    for url in feed_urls():
        try:
            found = _fetch(url)
        except Exception:
            continue
        if found:
            _live = found
            break
    else:
        return
    try:
        path = _cache_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(found, encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        pass


def start() -> None:
    """Begin fetching in the background; boot calls this before its banner."""
    global _worker
    if not feed_urls():
        return
    with _lock:
        if _worker is None:
            _worker = threading.Thread(target=_download, name="dulus-radio", daemon=True)
            _worker.start()


def text(wait: float = 1.5) -> str:
    """The feed: fresh if it arrives within `wait` seconds, else the last copy."""
    if not feed_urls():
        return ""
    start()
    worker = _worker
    if worker is not None:
        worker.join(wait)
    if _live:
        return _live
    try:
        return clean(_cache_file().read_text(encoding="utf-8"))
    except Exception:
        return ""


def merge(live: list[str], bundled: list[str]) -> list[str]:
    """Live dispatches first, then the shipped ones they don't already cover."""
    def key(entry: str) -> str:
        m = _VERSION.search(entry[:200])
        return m.group(1) if m else entry[:80]

    live = [entry[:_MAX_ENTRY] for entry in live]
    seen = {key(entry) for entry in live}
    return live + [entry for entry in bundled if key(entry) not in seen]
