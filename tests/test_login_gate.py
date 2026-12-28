"""Dulus runs on a Dulus account: the session check and the launch gate."""
from __future__ import annotations

import os
import sys
import time
import types
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest

import dulus
import dulus_account
import login_gate

KEY = "dulus_sk_" + "a" * 32


class _Resp:
    def __init__(self, status_code: int, payload: dict | None = None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


class _Pipe:
    def isatty(self):
        return False


@pytest.fixture()
def store(tmp_path, monkeypatch):
    path = tmp_path / "account.json"
    monkeypatch.setattr(dulus_account, "_store_path", lambda: path)
    monkeypatch.setattr(dulus_account, "_confirmation", None)
    monkeypatch.setattr(login_gate, "_renewal_owner", None)
    monkeypatch.delenv("DULUS_API_KEY", raising=False)
    return path


def _fake_post(monkeypatch, result):
    import requests

    calls = []

    def post(url, json=None, timeout=None, **_):
        calls.append((url, json))
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr(requests, "post", post)
    return calls


def _expired_session():
    dulus_account.save_store({"access_token": "old", "refresh_token": "r1", "expires_at": time.time() - 60})


# ── session_status ──────────────────────────────────────────────────────────

def test_account_key_needs_confirmation_even_with_an_existing_session(store, monkeypatch):
    import requests

    dulus_account.save_store({"access_token": "oauth", "lease_token": "other-account",
                              "expires_at": time.time() + 600})
    monkeypatch.setenv("DULUS_API_KEY", KEY)
    get = Mock(side_effect=[_Resp(401), _Resp(403), _Resp(200, {"availableUnits": 0})])
    monkeypatch.setattr(requests, "get", get)
    assert dulus_account.session_status() == "invalid_key"
    assert dulus_account.session_status(renew=False) == "invalid_key"
    assert dulus_account.session_status(renew=False) == "active"
    assert get.call_count == 3
    for call in get.call_args_list:
        assert call.args == ("https://control.dulus.ai/v1/fuel",)
        assert call.kwargs["headers"] == {"Authorization": f"Bearer {KEY}"}
        assert call.kwargs["allow_redirects"] is False
        assert 0 < call.kwargs["timeout"] <= 10


@pytest.mark.parametrize("key", ["sk-proj-not-a-dulus-key-at-all", "dulus_sk_short",
                                 KEY + "\ninvalid", KEY + " " + KEY])
def test_foreign_or_broken_key_is_rejected(store, monkeypatch, key):
    monkeypatch.setattr("requests.get", lambda *a, **k: pytest.fail("sent a malformed key"))
    monkeypatch.setenv("DULUS_API_KEY", key)
    assert dulus_account.session_status() == "invalid_key"


def test_no_session_means_none(store):
    assert dulus_account.session_status() == "none"


def test_local_metadata_cannot_confirm_a_session(store, monkeypatch):
    calls = _fake_post(monkeypatch, AssertionError("a worker must not rotate tokens"))
    dulus_account.save_store({"access_token": "t", "refresh_token": "r",
                              "expires_at": time.time() + 600, "verified": True})
    assert dulus_account.session_status(renew=False) == "none"
    get = Mock(return_value=_Resp(401))
    monkeypatch.setattr("requests.get", get)
    dulus_account.save_store({**dulus_account.load_store(), "lease_token": "unconfirmed"})
    assert dulus_account.session_status(renew=False) == "none"
    assert get.call_args.kwargs["headers"] == {"X-Dulus-Lease": "unconfirmed"}
    assert calls == []


@pytest.mark.parametrize("payload", [
    {}, [], {"active": True}, {"availableUnits": True}, {"availableUnits": None},
    {"availableUnits": 0, "error": "denied"}, {"availableUnits": "invalid"},
])
def test_ambiguous_success_does_not_grant_access(store, monkeypatch, payload):
    monkeypatch.setenv("DULUS_API_KEY", KEY)
    monkeypatch.setattr("requests.get", Mock(return_value=_Resp(200, payload)))
    assert dulus_account.session_status() == "offline"


@pytest.mark.parametrize("result", [
    _Resp(302, {"availableUnits": 1}), _Resp(429), _Resp(503), OSError("network down"),
])
def test_failed_verification_never_admits_or_erases_the_account(store, monkeypatch, result):
    dulus_account.save_store({"access_token": "t", "lease_token": "lease", "refresh_token": "r",
                              "expires_at": time.time() + 600})
    get = Mock(side_effect=[result, _Resp(200, {"availableUnits": "0"})])
    monkeypatch.setattr("requests.get", get)
    monkeypatch.setattr("requests.post", lambda *a, **k: pytest.fail("unnecessary refresh"))
    assert dulus_account.session_status() == "offline"
    assert dulus_account.load_store()["refresh_token"] == "r"
    assert dulus_account.session_status() == "active"


def test_concurrent_calls_share_only_a_recent_confirmation_for_this_key(store, monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(dulus_account, "time", clock)
    monkeypatch.setenv("DULUS_API_KEY", KEY)
    get = Mock(side_effect=[_Resp(200, {"availableUnits": 100}), _Resp(401), _Resp(403)])
    monkeypatch.setattr("requests.get", get)
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(dulus_account.session_status, [False] * 16)) == ["active"] * 16
    assert get.call_count == 1
    clock.sleep(dulus_account._CHECK_INTERVAL)
    assert dulus_account.session_status() == "invalid_key"
    monkeypatch.setenv("DULUS_API_KEY", KEY + "changed")
    assert dulus_account.session_status() == "invalid_key"
    assert get.call_count == 3


def test_session_change_and_logout_take_effect_before_recheck(store, monkeypatch):
    import json

    saved = {"access_token": "one", "lease_token": "first", "expires_at": time.time() + 600}
    dulus_account.save_store(saved)
    get = Mock(side_effect=[_Resp(200, {"availableUnits": 0}), _Resp(401)])
    monkeypatch.setattr("requests.get", get)
    assert dulus_account.session_status() == "active"
    assert dulus_account.session_status(renew=False) == "active"
    store.write_text(json.dumps({**saved, "lease_token": "second"}), encoding="utf-8")
    assert dulus_account.session_status() == "none"
    assert get.call_count == 2
    dulus_account.clear_store()
    assert dulus_account.session_status() == "none"


def test_confirmation_does_not_cross_processes(store, monkeypatch):
    monkeypatch.setenv("DULUS_API_KEY", KEY)
    get = Mock(side_effect=[_Resp(200, {"availableUnits": 0}), _Resp(401)])
    monkeypatch.setattr("requests.get", get)
    assert dulus_account.session_status() == "active"
    child = os.getpid() + 1
    monkeypatch.setattr(os, "getpid", lambda: child)
    assert dulus_account.session_status(renew=False) == "invalid_key"
    assert get.call_count == 2


def test_lease_expiry_ends_a_recent_confirmation_in_a_worker(store, monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(dulus_account, "time", clock)
    dulus_account.save_store({
        "access_token": "token", "expires_at": clock.time() + 600, "refresh_token": "r",
        "lease_token": "lease", "lease_expires_at": clock.time() + 10,
    })
    get = Mock(return_value=_Resp(200, {"availableUnits": 0}))
    monkeypatch.setattr("requests.get", get)
    monkeypatch.setattr("requests.post", lambda *a, **k: pytest.fail("worker tried to renew"))
    assert dulus_account.session_status(renew=False) == "active"
    clock.sleep(10)
    assert dulus_account.session_status(renew=False) == "none"
    get.assert_called_once()


def test_expired_token_renews(store, monkeypatch):
    _expired_session()
    dulus_account.save_store({**dulus_account.load_store(), "lease_token": "lease"})
    calls = _fake_post(monkeypatch, _Resp(200, {"access_token": "new", "refresh_token": "r2", "expires_in": 3600}))
    assert dulus_account.session_status() == "active"
    assert calls and calls[0][1]["refresh_token"] == "r1"
    saved = dulus_account.load_store()
    assert saved["access_token"] == "new" and saved["refresh_token"] == "r2"
    assert saved["lease_token"] == "lease"
    assert dulus_account.session_status(renew=False) == "active"


def test_a_late_refresh_cannot_restore_a_signed_out_session(store, monkeypatch):
    _expired_session()

    def reply(*args, **kwargs):
        store.unlink()
        return _Resp(200, {"access_token": "new", "refresh_token": "r2"})

    monkeypatch.setattr("requests.post", reply)
    assert dulus_account.session_status() == "none"
    assert not store.exists()


def test_a_late_account_read_cannot_authorize_after_sign_out(store, monkeypatch):
    dulus_account.save_store({
        "access_token": "access", "lease_token": "lease", "expires_at": time.time() + 600,
    })

    def reply(*args, **kwargs):
        store.unlink()
        return _Resp(200, {"availableUnits": 0})

    monkeypatch.setattr("requests.get", reply)
    assert dulus_account.session_status(renew=False) == "none"
    assert not store.exists()


def test_a_late_account_read_cannot_authorize_a_different_key(store, monkeypatch):
    monkeypatch.setenv("DULUS_API_KEY", KEY)

    def reply(*args, **kwargs):
        monkeypatch.setenv("DULUS_API_KEY", KEY + "other")
        return _Resp(200, {"availableUnits": 0})

    monkeypatch.setattr("requests.get", reply)
    assert dulus_account.session_status(renew=False) == "invalid_key"


@pytest.mark.parametrize("payload", [
    {"access_token": "token", "error": "invalid_grant"},
    {"access_token": "not a header"}, {"access_token": ["token"]},
    {"access_token": "token", "token_type": "other"},
    {"access_token": "token", "expires_in": 0},
])
def test_malformed_refresh_never_establishes_a_session(store, monkeypatch, payload):
    _expired_session()
    _fake_post(monkeypatch, _Resp(200, payload))
    assert dulus_account.session_status() == "offline"
    assert dulus_account.session_status(renew=False) == "none"
    assert dulus_account.load_store()["access_token"] == "old"


def test_refused_renewal_means_sign_in_again(store, monkeypatch):
    _expired_session()
    _fake_post(monkeypatch, _Resp(401, {"error": "invalid_grant"}))
    assert dulus_account.session_status() == "none"


def test_unreachable_renewal_reports_offline(store, monkeypatch):
    _expired_session()
    _fake_post(monkeypatch, OSError("no route to host"))
    assert dulus_account.session_status() == "offline"
    _fake_post(monkeypatch, _Resp(503))
    assert dulus_account.session_status() == "offline"


def test_without_renew_an_expired_session_is_signed_out(store, monkeypatch):
    _expired_session()
    calls = _fake_post(monkeypatch, AssertionError("no network expected"))
    assert dulus_account.session_status(renew=False) == "none"
    assert calls == []


def test_refresh_keeps_old_refresh_token_when_none_issued(store, monkeypatch):
    _expired_session()
    _fake_post(monkeypatch, _Resp(200, {"access_token": "new", "expires_in": 3600}))
    assert dulus_account.refresh("r1")["refresh_token"] == "r1"


def test_refresh_returns_none_when_refused(store, monkeypatch):
    _fake_post(monkeypatch, _Resp(400, {"error": "invalid_grant"}))
    assert dulus_account.refresh("r1") is None


# ── sign_in over a long or filtered route ───────────────────────────────────

_DEVICE = f"https://{dulus_account._AUTH0_DOMAIN}/oauth/device/code"
_POLL = f"https://{dulus_account._AUTH0_DOMAIN}/oauth/token"
_LEASE = f"{dulus_account.DULUS_API_BASE}/api/entitlements"
_AUTHORIZE = f"{dulus_account.DULUS_API_BASE}/v1/oauth/authorize"
_EXCHANGE = f"{dulus_account.DULUS_API_BASE}/v1/oauth/token"


class _Page(_Resp):
    """What a Wi-Fi login page or a filtering proxy sends back: not JSON."""

    def json(self):
        raise ValueError("Expecting value: line 1 column 1 (char 0)")


class _Clock:
    """Virtual time, so retries and the wait for approval cost the suite nothing."""

    def __init__(self):
        self.now = 1_000_000.0

    def time(self):
        return self.now

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


@pytest.fixture()
def network(store, monkeypatch):
    """Answer each sign-in URL from its own script of replies; the last one repeats."""
    import requests

    script: dict = {}
    calls: list = []

    def send(url, **kwargs):
        assert kwargs["allow_redirects"] is False
        calls.append(url)
        replies = script[url]
        reply = replies.pop(0) if len(replies) > 1 else replies[0]
        if isinstance(reply, BaseException):
            raise reply
        return reply

    monkeypatch.setattr(requests, "post", send)
    monkeypatch.setattr(requests, "get", send)
    monkeypatch.setattr(dulus_account, "time", _Clock())
    monkeypatch.setattr(dulus_account, "_browser_openers", lambda url, mode="auto": [])
    return script, calls


def _a_clean_sign_in():
    return {
        _DEVICE: [_Resp(200, {"device_code": "dc", "user_code": "ABCD-EFGH",
                              "verification_uri": "https://login.test/activate"})],
        _POLL: [_Resp(400, {"error": "authorization_pending"}), _Resp(200, {"access_token": "a0"})],
        _LEASE: [_Resp(200, {"leaseToken": "lease"})],
        _AUTHORIZE: [_Resp(200, {"code": "c0"})],
        _EXCHANGE: [_Resp(200, {"access_token": "cli", "refresh_token": "r0", "expires_in": 3600})],
    }


def test_sign_in_rides_out_a_lossy_route(network):
    """Every step can lose a request on the way and the sign-in still lands."""
    import requests

    script, calls = network
    script.update(_a_clean_sign_in())
    script[_DEVICE].insert(0, requests.ConnectionError("connection reset by peer"))
    script[_POLL].insert(0, requests.ReadTimeout("read timed out"))
    script[_LEASE].insert(0, _Resp(503))
    script[_AUTHORIZE].insert(0, requests.ConnectTimeout("connect timed out"))
    script[_EXCHANGE].insert(0, _Resp(502))

    assert dulus_account.sign_in(notify=lambda m: None) == ("ok", "cli")
    assert calls.count(_DEVICE) == 2 and calls.count(_LEASE) == 2
    assert dulus_account.load_store()["lease_token"] == "lease"


def test_login_still_hands_back_just_the_token(network):
    script, _ = network
    script.update(_a_clean_sign_in())
    assert dulus_account.login(notify=lambda m: None) == "cli"


@pytest.mark.parametrize("url, body", [
    (_POLL, {"access_token": "a0", "error": "access_denied"}),
    (_LEASE, {"leaseToken": "lease", "error": "denied"}),
    (_AUTHORIZE, {"code": "c0", "state": "unexpected"}),
    (_AUTHORIZE, {"code": "c0", "error": "access_denied"}),
    (_EXCHANGE, {"access_token": "cli", "error": "invalid_grant"}),
])
def test_inconsistent_grants_are_refused(network, url, body):
    script, calls = network
    script.update(_a_clean_sign_in())
    script[url] = [_Resp(200, body)]
    assert dulus_account.sign_in(notify=lambda _: None) == ("refused", None)
    assert calls[-1] == url
    assert dulus_account.session_status(renew=False) == "none"


def test_a_login_server_that_never_answers_is_unreachable(network):
    import requests

    script, calls = network
    script[_DEVICE] = [requests.ConnectionError("connection reset by peer")]
    said: list = []

    assert dulus_account.sign_in(notify=said.append) == ("unreachable", None)
    assert calls == [_DEVICE] * 3
    # Name what didn't answer, then the two ways through: a proxy, or a key
    # minted on a machine that can reach Dulus.
    text = "\n".join(said)
    assert dulus_account._AUTH0_DOMAIN in text
    assert "HTTPS_PROXY" in text and "DULUS_API_KEY" in text


def test_a_wifi_login_page_is_not_an_answer(network):
    script, _ = network
    script[_DEVICE] = [_Page(200)]
    assert dulus_account.sign_in(notify=lambda m: None) == ("unreachable", None)


def test_polls_that_never_get_through_are_unreachable(network):
    import requests

    script, _ = network
    script.update(_a_clean_sign_in())
    script[_POLL] = [requests.ConnectTimeout("connect timed out")]
    assert dulus_account.sign_in(notify=lambda m: None) == ("unreachable", None)


def test_dulus_api_out_of_reach_after_approval_is_unreachable(network):
    script, _ = network
    script.update(_a_clean_sign_in())
    script[_LEASE] = [_Resp(503)]
    assert dulus_account.sign_in(notify=lambda m: None) == ("unreachable", None)


@pytest.mark.parametrize("url, reply", [
    (_DEVICE, _Resp(403, {"error": "unauthorized_client"})),
    (_POLL, _Resp(403, {"error": "access_denied"})),
    (_POLL, _Resp(400, {"error": "authorization_pending"})),  # the code ran out unapproved
    (_LEASE, _Resp(401, {"detail": "invalid token"})),
])
def test_a_real_no_is_refused_not_unreachable(network, url, reply):
    script, _ = network
    script.update(_a_clean_sign_in())
    script[url] = [reply]
    assert dulus_account.sign_in(notify=lambda m: None) == ("refused", None)


def test_a_quiet_sign_in_says_nothing_when_the_login_server_never_answers(network):
    import requests

    script, _ = network
    script[_DEVICE] = [requests.ConnectionError("connection reset by peer")]
    said: list = []

    assert dulus_account.sign_in(notify=said.append, quiet=True) == ("unreachable", None)
    assert said == []


@pytest.mark.parametrize("url", [_POLL, _LEASE])
def test_a_quiet_sign_in_never_explains_a_network_that_stops_answering(network, url):
    import requests

    script, _ = network
    script.update(_a_clean_sign_in())
    script[url] = [requests.ConnectionError("connection reset by peer")]
    said: list = []

    assert dulus_account.sign_in(notify=said.append, quiet=True) == ("unreachable", None)
    text = "\n".join(said)
    assert "ABCD-EFGH" in text  # the sign-in itself was shown
    for explanation in ("never answered", "Could not reach", "HTTPS_PROXY", "DULUS_API_KEY"):
        assert explanation not in text


def test_a_quiet_sign_in_still_shows_the_link_and_code(network):
    script, _ = network
    script.update(_a_clean_sign_in())
    said: list = []
    assert dulus_account.sign_in(notify=said.append, quiet=True) == ("ok", "cli")
    assert any("https://login.test/activate" in m for m in said)
    assert any("ABCD-EFGH" in m for m in said)


# ── the launch gate ─────────────────────────────────────────────────────────

def _args(**over):
    base = dict(run_tool=None, job_id=None, job_path=None, exec_cmd=None)
    base.update(over)
    return types.SimpleNamespace(**base)


@pytest.fixture()
def gate(monkeypatch):
    seen: dict = {}

    def status(renew=True):
        seen["renew"] = renew
        return seen.get("answer", "none")

    def sign_in(notify=print, **options):
        seen["login_options"] = options
        seen["answer"] = "active"
        return seen.setdefault("login", ("ok", "token"))

    monkeypatch.setattr(dulus_account, "session_status", status)
    monkeypatch.setattr(dulus_account, "sign_in", sign_in)
    monkeypatch.setattr(dulus, "_protocol_enabled", lambda: False)
    monkeypatch.delenv("CI", raising=False)
    terminal = login_gate._login_gate_stream
    monkeypatch.setattr(login_gate, "_login_gate_stream", lambda: terminal() or sys.stdout)
    return seen


def test_gate_lets_a_signed_in_person_through(gate):
    gate["answer"] = "active"
    dulus._require_dulus_login(_args())
    assert gate["renew"] is True


def test_gate_stops_when_an_expired_session_cannot_be_renewed(gate, capsys):
    gate["answer"] = "offline"
    with pytest.raises(SystemExit) as exc:
        dulus._require_dulus_login(_args())
    assert exc.value.code == 2
    assert "HTTPS_PROXY" in capsys.readouterr().err
    assert "login" not in gate


def test_gate_stops_when_the_session_check_fails(monkeypatch, capsys):
    def boom(renew=True):
        raise ModuleNotFoundError("No module named 'requests'")

    monkeypatch.setattr(dulus_account, "session_status", boom)
    monkeypatch.setattr(dulus, "_protocol_enabled", lambda: False)
    with pytest.raises(SystemExit) as exc:
        dulus._require_dulus_login(_args())
    assert exc.value.code == 2
    assert "Couldn't check your Dulus sign-in" in capsys.readouterr().err


def test_gate_signs_you_in(gate):
    dulus._require_dulus_login(_args())
    assert gate["login"] == ("ok", "token")


def test_gate_stops_if_a_sign_in_did_not_establish_a_session(gate, monkeypatch):
    monkeypatch.setattr(dulus_account, "sign_in", lambda **kw: ("ok", "token"))
    with pytest.raises(SystemExit) as exc:
        dulus._require_dulus_login(_args())
    assert exc.value.code == 2


def test_gate_stops_when_sign_in_does_not_finish(gate):
    gate["login"] = ("refused", None)
    with pytest.raises(SystemExit) as exc:
        dulus._require_dulus_login(_args())
    assert exc.value.code == 1


def test_gate_stops_on_ctrl_c_during_sign_in(gate, monkeypatch):
    def interrupted(notify=print, **options):
        raise KeyboardInterrupt

    monkeypatch.setattr(dulus_account, "sign_in", interrupted)
    with pytest.raises(SystemExit) as exc:
        dulus._require_dulus_login(_args())
    assert exc.value.code == 1


@pytest.mark.parametrize("returning", [False, True])
def test_unreachable_sign_in_stops_before_setup_or_repl(network, tmp_path, monkeypatch,
                                                        capsys, returning):
    import config
    import welcome

    script, _ = network
    script[_DEVICE] = [ConnectionError("offline")]
    config_file = tmp_path / "config.json"
    if returning:
        config_file.write_text('{"model": "ollama/gemma3"}', encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_FILE", config_file)
    monkeypatch.setattr(sys, "argv", ["dulus", "--model", "ollama/gemma3"])
    monkeypatch.setattr(login_gate, "_login_gate_stream", lambda: sys.stdout)
    monkeypatch.setenv("OPENAI_API_KEY", "provider-key")
    monkeypatch.setattr(welcome, "run_welcome_wizard", lambda *_: pytest.fail("started setup"))
    monkeypatch.setattr(dulus, "repl", lambda *a, **k: pytest.fail("started REPL"))

    with pytest.raises(SystemExit) as exc:
        dulus.main()

    assert exc.value.code == 1
    assert config_file.exists() == returning
    output = capsys.readouterr().out
    assert "create a free Dulus account" in output
    assert "HTTPS_PROXY" in output and "DULUS_API_KEY" in output


class _Screen:
    """A terminal stand-in that records what reached the person, and when it was flushed."""

    def __init__(self, tty: bool):
        self.tty = tty
        self.text = ""
        self.flushed = ""

    def isatty(self):
        return self.tty

    def write(self, data):
        self.text += data
        return len(data)

    def flush(self):
        self.flushed = self.text


def test_the_sign_in_link_goes_to_the_terminal_even_with_stdout_redirected(gate, monkeypatch):
    # `dulus -p … > out.txt` on a server: the person only sees stderr. The link
    # used to land in out.txt while Dulus sat waiting for an approval that
    # could never come.
    stdout, stderr = _Screen(tty=False), _Screen(tty=True)
    monkeypatch.setattr(sys, "stdout", stdout)
    monkeypatch.setattr(sys, "stderr", stderr)
    monkeypatch.delenv("CI", raising=False)
    shown_while_waiting = []

    def sign_in(notify=print, **options):
        notify("https://dulus.us.auth0.com/activate?user_code=ABCD-EFGH")
        shown_while_waiting.append(stderr.flushed)  # what's on screen while polling
        assert options["out"] is stderr  # the QR goes there too
        gate["answer"] = "active"
        return "ok", "token"

    monkeypatch.setattr(dulus_account, "sign_in", sign_in)
    dulus._require_dulus_login(_args())

    assert "user_code=ABCD-EFGH" in shown_while_waiting[0]
    assert "user_code" not in stdout.text and "free Dulus account" not in stdout.text
    assert "welcome aboard" in stderr.text


def test_the_sign_in_link_is_flushed_through_a_git_bash_pipe(gate, monkeypatch):
    # mintty hands Dulus a pipe, which Python buffers: unflushed, the link only
    # showed up after the sign-in it was needed for had finished.
    pipe = _Screen(tty=False)
    monkeypatch.setattr(sys, "stdout", pipe)
    monkeypatch.setattr(sys, "stderr", _Screen(tty=False))
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(login_gate, "_attached_to_msys_pty", lambda stream: stream is pipe)
    shown_while_waiting = []

    def sign_in(notify=print, **options):
        notify("https://dulus.us.auth0.com/activate?user_code=ABCD-EFGH")
        shown_while_waiting.append(pipe.flushed)
        gate["answer"] = "active"
        return "ok", "token"

    monkeypatch.setattr(dulus_account, "sign_in", sign_in)
    dulus._require_dulus_login(_args())

    assert "user_code=ABCD-EFGH" in shown_while_waiting[0]


def test_sign_in_errors_do_not_echo_exception_contents(gate, monkeypatch, capsys):
    def sign_in(notify=print, **options):
        raise RuntimeError("proxy ate the reply")

    monkeypatch.setattr(dulus_account, "sign_in", sign_in)
    with pytest.raises(SystemExit) as exc:
        dulus._require_dulus_login(_args())

    assert exc.value.code == 1
    text = capsys.readouterr().out
    assert "Sign-in failed (RuntimeError)" in text
    assert "proxy ate the reply" not in text


def test_gate_without_a_person_explains_and_exits(gate, monkeypatch, capsys):
    monkeypatch.setattr(login_gate, "_login_gate_stream", lambda: None)
    with pytest.raises(SystemExit) as exc:
        dulus._require_dulus_login(_args())
    assert exc.value.code == 2
    assert "DULUS_API_KEY" in capsys.readouterr().err
    assert gate["renew"] is False
    assert "login" not in gate


def test_gate_names_a_bad_key(gate, capsys):
    gate["answer"] = "invalid_key"
    with pytest.raises(SystemExit):
        dulus._require_dulus_login(_args())
    assert "isn't a valid Dulus account key" in capsys.readouterr().err


def test_gate_protocol_mode_reports_through_the_protocol(gate, monkeypatch):
    monkeypatch.setattr(dulus, "_protocol_enabled", lambda: True)
    sent = []
    monkeypatch.setattr(dulus, "_emit_error", lambda message, *a, **k: sent.append(message))
    with pytest.raises(SystemExit):
        dulus._require_dulus_login(_args())
    assert sent and "DULUS_API_KEY" in sent[0]
    assert "login" not in gate


@pytest.mark.parametrize("options", [{"exec_cmd": ["status"]}, {"run_tool": "Read"}])
def test_signed_in_scripts_and_workers_never_renew(gate, options):
    gate["answer"] = "active"
    dulus._require_dulus_login(_args(**options))
    assert gate["renew"] is False
    assert "login" not in gate


@pytest.mark.parametrize("over", [
    {"exec_cmd": ["login", "dulus"]},
    {"exec_cmd": ["/login account --headless"]},
    {"exec_cmd": ['"login dulus"']},
])
def test_gate_keeps_dulus_account_recovery_available(gate, over):
    dulus._require_dulus_login(_args(**over))
    assert "renew" not in gate


@pytest.mark.parametrize("over", [
    {"run_tool": "Read", "job_id": "abc", "job_path": "job.json"},
    {"job_id": "abc"},
    {"job_path": "job.json", "exec_cmd": ["status"]},
    {"exec_cmd": ["login", "claude"]},
    {"exec_cmd": ["login", "dulus", "key"]},
    {"exec_cmd": ["login", "dulus", "unknown"]},
    {"exec_cmd": ["login", "dulus"], "run_tool": "Read"},
    {"exec_cmd": ["login", "account"], "daemon": True},
    {"exec_cmd": ["login"], "job_path": "job.json"},
    {"exec_cmd": ["/logout"]},
])
def test_operational_commands_and_job_flags_require_an_account(gate, monkeypatch, over):
    monkeypatch.setattr(login_gate, "_login_gate_stream", lambda: None)
    with pytest.raises(SystemExit) as exc:
        dulus._require_dulus_login(_args(**over))
    assert exc.value.code == 2
    assert "login" not in gate


def test_standalone_setup_and_server_launchers_require_an_account(store, monkeypatch):
    from backend import server
    import webchat
    import webchat_server
    import welcome

    monkeypatch.setenv("CI", "true")
    monkeypatch.setattr(welcome, "_offer_dulus_app", lambda: pytest.fail("offered app"))
    monkeypatch.setattr(webchat, "Flask", lambda *_: pytest.fail("created WebChat"))
    monkeypatch.setattr(webchat_server, "Flask", lambda *_: pytest.fail("created WebChat"))
    monkeypatch.setattr(server, "start_watcher", lambda *_: pytest.fail("started dashboard"))

    for launch in (lambda: welcome.run_welcome_wizard({}), webchat.create_app,
                   webchat_server.create_app, server.run_server):
        with pytest.raises(SystemExit) as exc:
            launch()
        assert exc.value.code == 2


def test_ci_never_prompts(monkeypatch):
    monkeypatch.setenv("CI", "true")
    assert login_gate._login_gate_stream() is None


def test_the_person_is_on_stderr_when_stdout_is_redirected(monkeypatch):
    monkeypatch.delenv("CI", raising=False)
    stderr = _Screen(tty=True)
    monkeypatch.setattr(sys, "stdout", _Pipe())
    monkeypatch.setattr(sys, "stderr", stderr)
    assert login_gate._login_gate_stream() is stderr


def test_plain_pipes_are_nobody_even_under_git_bash(monkeypatch):
    # MSYSTEM leaks into every child of a Git Bash shell — scripts and
    # scheduled jobs included — so it must never count as a person.
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("MSYSTEM", "MINGW64")
    monkeypatch.setattr(sys, "stdout", _Pipe())
    monkeypatch.setattr(sys, "stderr", _Pipe())
    assert login_gate._login_gate_stream() is None


def test_mintty_terminal_counts_as_a_person(monkeypatch):
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(sys, "stdout", _Pipe())
    monkeypatch.setattr(sys, "stderr", _Pipe())
    monkeypatch.setattr(login_gate, "_attached_to_msys_pty", lambda stream: True)
    assert login_gate._login_gate_stream() is sys.stdout


def test_ordinary_pipe_is_not_a_mintty_terminal():
    read_fd, write_fd = os.pipe()
    with open(read_fd, "rb") as reader, open(write_fd, "wb") as writer:
        assert login_gate._attached_to_msys_pty(writer) is False
        assert login_gate._attached_to_msys_pty(reader) is False


@pytest.mark.parametrize("pipe_name, expected", [
    ("msys-{tag}-pty3-to-master", True),
    ("cygwin-{tag}-pty0-from-master", True),
    ("cygwin-{TAG}-pty1-to-master-nat", True),  # newer Cygwin, upper-case key
    ("dulus-test-{tag}", False),
])
def test_mintty_pipe_is_recognised_by_name(pipe_name, expected):
    if sys.platform != "win32":
        pytest.skip("mintty ptys are a Windows thing")
    import ctypes
    import msvcrt
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                                          wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID]
    kernel32.CreateNamedPipeW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                     wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    invalid = wintypes.HANDLE(-1).value

    path = "\\\\.\\pipe\\" + pipe_name.format(tag=(t := os.urandom(8).hex()), TAG=t.upper())
    server = kernel32.CreateNamedPipeW(path, 0x3, 0, 1, 4096, 4096, 0, None)  # PIPE_ACCESS_DUPLEX
    assert server not in (None, invalid)
    try:
        client = kernel32.CreateFileW(path, 0xC0000000, 0, None, 3, 0, None)  # read|write, OPEN_EXISTING
        assert client not in (None, invalid)
        with open(msvcrt.open_osfhandle(client, 0), "wb") as stream:
            assert login_gate._attached_to_msys_pty(stream) is expected
    finally:
        kernel32.CloseHandle(server)
