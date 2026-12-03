"""A fresh install has no MemPalace palace yet: Dulus must not search it noisily.

mempalace logs ``No palace found at <path>`` at ERROR level when asked to
search a palace that does not exist, and Python's last-resort handler printed
that straight into the REPL on the first run after ``pip install``.
"""
import logging

from memory.mempalace_bridge import prepare_palace_search


def test_missing_palace_is_not_searchable(tmp_path):
    assert prepare_palace_search(str(tmp_path / "no-palace-here")) is False
    assert prepare_palace_search("") is False
    assert prepare_palace_search(None) is False


def test_existing_palace_is_searchable(tmp_path):
    assert prepare_palace_search(str(tmp_path)) is True


def test_no_palace_log_is_dropped_other_errors_kept(tmp_path, caplog):
    prepare_palace_search(str(tmp_path))
    log = logging.getLogger("mempalace.searcher")
    with caplog.at_level(logging.ERROR, logger="mempalace.searcher"):
        log.error("No palace found at %s: %s", tmp_path, "missing")
        log.error("Backend error opening palace at %s: %s", tmp_path, "boom")
    messages = [r.getMessage() for r in caplog.records]
    assert not any(m.startswith("No palace found at") for m in messages)
    assert any(m.startswith("Backend error opening palace") for m in messages)


def test_filter_is_installed_once(tmp_path):
    for _ in range(3):
        prepare_palace_search(str(tmp_path))
    log = logging.getLogger("mempalace.searcher")
    assert sum(type(f).__name__ == "_NoPalaceYetFilter" for f in log.filters) == 1
