"""Dulus Radio reads its news from dulus.ai and survives without it."""
from __future__ import annotations

import http.server
import threading
import time

import pytest

import dulus
import radio_feed

NEW = "- January 9, 2027 (**📻 v9.9.9 — on air**): **Live headline.** Live body."


@pytest.fixture
def serve(monkeypatch, tmp_path):
    state = {"status": 200, "body": NEW.encode(), "delay": 0.0, "agent": ""}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            state["agent"] = self.headers.get("User-Agent", "")
            time.sleep(state["delay"])
            try:
                self.send_response(state["status"])
                self.end_headers()
                self.wfile.write(state["body"])
            except OSError:
                pass

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("DULUS_RADIO_URL", f"http://127.0.0.1:{server.server_port}/radio.md")
    monkeypatch.setattr(radio_feed, "_cache_file", lambda: tmp_path / "cache" / "radio.md")
    state["reboot"] = lambda: (monkeypatch.setattr(radio_feed, "_worker", None),
                               monkeypatch.setattr(radio_feed, "_live", ""))
    state["reboot"]()
    yield state
    server.shutdown()


def test_live_news_leads_and_the_shipped_archive_follows(serve):
    entries = dulus._load_news_entries()
    assert entries[0] == NEW
    assert len(entries) > 100
    # Cloudflare turns away Python's default agent.
    assert serve["agent"].startswith("dulus-cli/")


def test_the_last_copy_airs_when_the_feed_is_down(serve):
    dulus._load_news_entries()
    serve["reboot"]()
    serve["status"] = 503
    assert dulus._load_news_entries()[0] == NEW


@pytest.mark.parametrize("status,body", [(503, b""), (200, b"<html>blocked</html>"),
                                         (200, b"- x\n" * 50_000)])
def test_a_bad_answer_leaves_the_shipped_news(serve, status, body):
    serve.update(status=status, body=body)
    assert "v9.9.9" not in dulus._load_news_entries()[0]


def test_a_slow_feed_does_not_hold_boot(serve):
    serve["delay"] = 3.0
    began = time.monotonic()
    assert dulus._load_news_entries()
    assert time.monotonic() - began < 2.5


def test_terminal_escapes_never_reach_the_board(serve):
    serve["body"] = (NEW + "\x1b[2J\x07\u202e").encode()
    assert dulus._load_news_entries()[0] == NEW + "[2J"


def test_a_dispatch_in_both_places_airs_once():
    edited = NEW.replace("Live body", "Edited body")
    assert radio_feed.merge([edited], [NEW, "- old"]) == [edited, "- old"]


def test_an_empty_url_turns_the_feed_off(monkeypatch):
    monkeypatch.setenv("DULUS_RADIO_URL", "")
    assert radio_feed.text() == ""


def test_the_next_source_covers_for_a_blocked_one(serve, monkeypatch):
    import os
    good = os.environ["DULUS_RADIO_URL"]
    monkeypatch.setattr(radio_feed, "feed_urls", lambda: ("http://127.0.0.1:9/blocked", good))
    assert dulus._load_news_entries()[0] == NEW
