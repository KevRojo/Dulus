"""A typo in a command argument is the user's mistake, not a Dulus bug.

err() forwards the exception in flight to Sentry, and argument parsing reads
``except ValueError: err("... must be a number")``, so every typo filed a
production issue: ``/config max_tokens=8k`` became "ValueError: could not
convert string to float: '8k'". Those calls pass report=False; a command that
really crashes still has to reach Sentry.
"""
from __future__ import annotations

import os
import shutil
import ssl
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import common
import config as cfgmod

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(not shutil.which("node"), reason="browser SDK checks require Node.js")
def test_browser_sentry_filter() -> None:
    subprocess.run(["node", "tests/test_sentry_browser.js"], cwd=ROOT, check=True, timeout=10)


@pytest.fixture
def reported(monkeypatch) -> list:
    """What err() hands to Sentry (conftest keeps the real client off)."""
    sentry_sdk = pytest.importorskip("sentry_sdk")
    seen: list = []
    monkeypatch.setattr(sentry_sdk, "capture_exception",
                        lambda error=None, **_: seen.append(error or sys.exc_info()[1]))
    return seen


def test_err_inside_except_reports_the_exception(reported) -> None:
    try:
        raise RuntimeError("simulated bug")
    except RuntimeError:
        common.err("Something broke")
    assert [str(e) for e in reported] == ["simulated bug"]


def test_report_false_still_shows_and_records_the_error(reported, capsys) -> None:
    try:
        int("lots")
    except ValueError:
        common.err("Amount must be an integer", report=False)
    out = capsys.readouterr()
    assert reported == []
    assert "Amount must be an integer" in out.out + out.err
    assert common.last_error() == "Amount must be an integer"


@pytest.mark.parametrize("line, message", [
    ("/config max_tokens=lots", "max_tokens must be a whole number"),
    ("/budget warn abc", "warn must be a fraction"),
    ("/budget tokens lots", "Amount must be an integer"),
    ("/proactive 5x", "Invalid duration: '5x'"),
    ("/wake threshold loud", "Threshold must be a number"),
    ("/checkpoint nope", "Unknown subcommand: nope"),
])
def test_a_typo_in_a_command_is_not_a_sentry_event(line, message, reported, capsys,
                                                   monkeypatch, dulus_session) -> None:
    dulus = pytest.importorskip("dulus")
    monkeypatch.setattr(cfgmod, "save_config", lambda c: None)
    conf = dict(cfgmod.DEFAULTS, _session_id="test")

    assert dulus.handle_slash(line, object(), conf) is True
    out = capsys.readouterr()
    assert message in out.out + out.err
    assert reported == []


def test_cwd_accepts_a_pasted_command_and_a_quoted_home_path(tmp_path, monkeypatch, dulus_session) -> None:
    import dulus

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    target = tmp_path / "my project"
    target.mkdir()
    assert dulus.handle_slash('/cwd /cwd "~/my project"', None, {})
    assert Path.cwd() == target.resolve()


def test_one_shot_cwd_keeps_quotes_around_the_argument(tmp_path, monkeypatch, dulus_session) -> None:
    import analytics
    import dulus

    monkeypatch.chdir(tmp_path)
    (tmp_path / "my project").mkdir()
    monkeypatch.setattr(sys, "argv", ["dulus", "--cmd", 'cwd "my project"'])
    monkeypatch.setattr(dulus, "_require_dulus_login", lambda args: None)
    monkeypatch.setattr(cfgmod, "load_config", dict)
    monkeypatch.setattr(analytics, "_distinct_id", None)
    monkeypatch.setattr(analytics, "init_telemetry", lambda *a, **kw: None)
    with pytest.raises(SystemExit) as exit_code:
        dulus.main()
    assert exit_code.value.code == 0
    assert Path.cwd() == (tmp_path / "my project").resolve()


@pytest.mark.parametrize("path", [r"C:\Users\Example User\repo", "/cwd/project"])
def test_cwd_preserves_backslashes_and_path_components(path, monkeypatch, dulus_session) -> None:
    import dulus

    paths = []
    monkeypatch.setattr(os, "chdir", paths.append)
    assert dulus.handle_slash(f"/cwd '{path}'", None, {})
    assert paths == [path]


def test_cwd_shows_a_bad_path_without_reporting_it(tmp_path, monkeypatch, reported, capsys, dulus_session) -> None:
    import dulus

    monkeypatch.chdir(tmp_path)
    assert dulus.handle_slash("/cwd missing", None, {})
    assert Path.cwd() == tmp_path.resolve()
    assert "missing" in capsys.readouterr().err
    assert reported == []


def test_model_question_mark_lists_models_without_saving(monkeypatch, capsys, dulus_session) -> None:
    import dulus

    conf = {"model": "deepseek/deepseek-chat"}
    monkeypatch.setattr(cfgmod, "save_config", lambda _: pytest.fail("saved a help request"))
    assert dulus.handle_slash("/model ?  ", None, conf)
    out = capsys.readouterr().out
    assert "Available models by provider" in out
    assert "deepseek/deepseek-chat" in out
    assert conf == {"model": "deepseek/deepseek-chat"}


def test_a_crashing_command_still_reaches_sentry(reported, monkeypatch, dulus_session) -> None:
    dulus = pytest.importorskip("dulus")

    def broken(args, state, config):
        raise ValueError("simulated command bug")

    monkeypatch.setitem(dulus.COMMANDS, "zz_broken", broken)
    assert dulus.handle_slash("/zz_broken", object(), {}) is True
    assert [str(e) for e in reported] == ["simulated command bug"]


def test_the_suite_never_reports_to_production() -> None:
    dulus = pytest.importorskip("dulus")
    assert dulus._SENTRY is False


def _armed_env() -> dict:
    """A child env that arms Sentry: no opt-out, no pytest markers, a dead-end DSN."""
    drop = ("DULUS_NO_SENTRY", "SENTRY_RELEASE", "PYTEST_CURRENT_TEST", "PYTEST_VERSION")
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env["SENTRY_DSN"] = "http://public@127.0.0.1:9/1"  # armed, but never production
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(ROOT), env.get("PYTHONPATH")]))
    return env


def _probe(code: str, env: dict, cwd) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", code], cwd=cwd, env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=300)


def test_events_carry_the_dulus_version_not_the_cwd_commit(tmp_path) -> None:
    """Left unset, sentry-sdk takes `git rev-parse HEAD` of the cwd as the release."""
    dulus = pytest.importorskip("dulus")
    pytest.importorskip("sentry_sdk")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    try:
        subprocess.run(git + ["init", "-q"], cwd=tmp_path, check=True)
        subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "a user project"],
                       cwd=tmp_path, check=True)
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git is not available")
    probe = ("import dulus, sentry_sdk; opts = sentry_sdk.get_client().options; "
             "print('release=%s' % opts['release']); "
             "print('filtered=%s' % (opts['before_send'] is dulus._sentry_before_send))")

    proc = _probe(probe, _armed_env(), tmp_path)
    out = proc.stdout + proc.stderr
    assert f"release=dulus@{dulus.VERSION}" in proc.stdout, out[-4000:]
    assert "filtered=True" in proc.stdout, out[-4000:]


@pytest.mark.parametrize("setup", [
    "import os; os.environ['PYTEST_CURRENT_TEST'] = 'tests/test_x.py::test_y (call)'",
    "import os; os.environ['PYTEST_VERSION'] = '9.0'",
    "import _pytest",
], ids=["child of a test", "child of a session", "pytest process"])
def test_a_test_run_never_arms_sentry_even_without_the_opt_out(tmp_path, setup) -> None:
    """A branch without the conftest, or a child with a hand-built env, used to
    file the suite's deliberate failures (test_app_installer, test_repl_resilience)."""
    pytest.importorskip("dulus")
    pytest.importorskip("sentry_sdk")

    proc = _probe(f"{setup}; import dulus; print('armed=%s' % dulus._SENTRY)",
                  _armed_env(), tmp_path)
    assert "armed=False" in proc.stdout, (proc.stdout + proc.stderr)[-4000:]


class _ProviderError(Exception):
    """Shaped like openai/anthropic/litellm APIStatusError."""

    def __init__(self, status_code: int | str) -> None:
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


def _send(exc: BaseException):
    dulus = pytest.importorskip("dulus")
    event = {"exception": {"values": [{"type": type(exc).__name__}]}}
    return dulus._sentry_before_send(event, {"exc_info": (type(exc), exc, None)})


@pytest.mark.parametrize("exc", [KeyboardInterrupt(), _ProviderError(401), _ProviderError(403)],
                         ids=["ctrl-c", "bad key", "account not allowed"])
def test_the_users_own_actions_and_setup_never_reach_sentry(exc) -> None:
    assert _send(exc) is None


def test_bedrock_unauthorized_can_arrive_as_text() -> None:
    import dulus

    message = "litellm.AuthenticationError: BedrockException - HTTP 401 Unauthorized"
    assert _send(RuntimeError(message)) is None
    assert dulus._sentry_before_send({"message": message}, {}) is None
    assert _send(_ProviderError("401")) is None
    assert _send(RuntimeError("Bedrock: HTTPStatusCode=401")) is None
    assert _send(RuntimeError('Bedrock: {"code": 401}')) is None
    assert _send(RuntimeError("401 Client Error for https://bedrock-runtime.example")) is None
    assert _send(RuntimeError("BedrockException - HTTP 500")) is not None
    assert _send(ValueError("invalid Bedrock response on line 401")) is not None
    assert _send(ValueError("Bedrock model version 4012")) is not None


def test_only_deepseek_ssl_disconnects_are_filtered() -> None:
    eof = "[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol"
    assert _send(ssl.SSLEOFError(f"api.deepseek.com: {eof}")) is None
    assert _send(ssl.SSLEOFError(f"example.com: {eof}")) is not None
    assert _send(ssl.SSLError("api.deepseek.com: CERTIFICATE_VERIFY_FAILED")) is not None


def test_wrapped_deepseek_disconnect_keeps_the_endpoint_on_the_request() -> None:
    import dulus

    exc = RuntimeError("Connection error.")
    exc.request = SimpleNamespace(url=SimpleNamespace(host="api.deepseek.com"))
    event = {"exception": {"values": [
        {"type": "SSLEOFError", "value": "EOF occurred in violation of protocol"},
        {"type": "APIConnectionError", "value": str(exc)},
    ]}}
    hint = {"exc_info": (type(exc), exc, None)}
    assert dulus._sentry_before_send(event, hint) is None
    exc.request.url.host = "example.com"
    assert dulus._sentry_before_send(event, hint) is event


@pytest.mark.parametrize("exc", [ValueError("a bug"), _ProviderError(400), _ProviderError(404),
                                 _ProviderError(429), _ProviderError(500)],
                         ids=["bug", "bad request", "model gone", "quota", "provider down"])
def test_everything_else_still_does(exc) -> None:
    assert _send(exc) is not None


def test_a_message_event_without_an_exception_passes() -> None:
    dulus = pytest.importorskip("dulus")
    event = {"message": "hello"}
    assert dulus._sentry_before_send(event, {}) is event
    assert dulus._sentry_before_send(event, None) is event
