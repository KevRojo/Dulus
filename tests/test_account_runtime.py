"""Exercise account enforcement outside the launcher and after a session has ended."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import agent
import dulus
import dulus_account
import login_gate
import providers
import tool_registry


@pytest.fixture(autouse=True)
def account(tmp_path, monkeypatch):
    monkeypatch.setenv("DULUS_HOME", str(tmp_path))
    monkeypatch.setenv("CI", "true")
    monkeypatch.delenv("DULUS_API_KEY", raising=False)
    monkeypatch.setattr(login_gate, "_renewal_owner", None)
    monkeypatch.setattr(dulus_account, "_confirmation", None)
    monkeypatch.setattr("requests.post", lambda *a, **k: pytest.fail("unexpected sign-in"))
    monkeypatch.setattr("requests.get", lambda *a, **k: pytest.fail("unexpected account read"))


def test_agent_rejects_work_before_consuming_the_prompt_or_attachments(monkeypatch):
    state = agent.AgentState(messages=[{"role": "user", "content": "earlier"}], last_reply="old")
    config = {"model": "ollama/local", "_pending_image": "image", "permission_mode": "accept-all"}
    monkeypatch.setattr(agent, "maybe_compact", lambda *a: pytest.fail("compacted history"))
    monkeypatch.setattr(agent, "stream", lambda **k: pytest.fail("called provider"))

    events = list(agent.run("hello", state, config, "system", depth=1))
    assert len(events) == 1 and isinstance(events[0], agent.TextChunk)
    assert "Dulus account" in state.last_error and state.last_reply is None
    assert state.turn_count == 0 and len(state.messages) == 1
    assert config["_pending_image"] == "image"


@pytest.mark.parametrize("model", ["ollama/local", "custom/m", "openai/gpt-4o", "dulus/dulus-a-9b"])
def test_provider_entry_point_requires_an_account_before_provider_credentials(model, monkeypatch):
    monkeypatch.setattr(providers, "get_api_key", lambda *a: pytest.fail("read provider key"))
    events = list(providers.stream(model, "system", [], [], {"openai_api_key": "provider"}))
    assert isinstance(events[-1], providers.AssistantTurn)
    assert events[-1].error and "Dulus account" in events[-1].text


def test_no_tool_or_slash_command_side_effects_after_sign_out(monkeypatch, dulus_session):
    callback = Mock(return_value="ok")
    tool = tool_registry.ToolDef("TestDispatch", {}, callback)
    monkeypatch.setitem(tool_registry._registry, tool.name, tool)
    monkeypatch.setitem(dulus.COMMANDS, "test-dispatch", callback)

    assert not login_gate.account_error()
    dulus_account.clear_store()
    result = tool_registry.execute_tool(tool.name, {}, {"permission_mode": "accept-all"})
    assert result.startswith("Error:") and "Dulus account" in result
    assert dulus.handle_slash("/test-dispatch", agent.AgentState(), {})
    callback.assert_not_called()


def test_hosted_inference_keeps_account_credentials_on_the_official_origin(
    monkeypatch, dulus_session,
):
    monkeypatch.delenv("DULUS_BASE_URL", raising=False)
    send = Mock(return_value=iter([providers.AssistantTurn("ok", [], 1, 1)]))
    monkeypatch.setattr(providers, "stream_openai_compat", send)
    messages = [{"role": "user", "content": "hello"}]
    events = list(providers.stream("dulus/dulus-a-9b", "system", messages, [], {}))
    assert events[-1].text == "ok"
    assert send.call_args.args[:2] == ("test-access", "https://control.dulus.ai/v1")
    assert send.call_args.args[3:5] == ("system", messages)

    send.reset_mock()
    for config in ({"dulus_base_url": "https://example.org/v1"}, {}):
        if not config:
            monkeypatch.setenv("DULUS_BASE_URL", "https://example.org/v1")
        events = list(providers.stream("dulus/dulus-a-9b", "system", messages, [], config))
        assert events[-1].error
    send.assert_not_called()


@pytest.mark.parametrize("module", ["webchat", "webchat_server"])
def test_web_requests_require_the_servers_account_even_with_local_auth_off(
    module, dulus_session, monkeypatch,
):
    monkeypatch.setenv("DULUS_WEBCHAT_AUTH", "off")
    web = __import__(module)
    client = web.create_app().test_client()
    assert client.get("/state").status_code == 200
    dulus_account.clear_store()
    for response in (client.get("/state"), client.post("/clear"), client.post("/chat")):
        assert response.status_code == 403
        assert "Dulus account" in response.get_json()["error"]
    if module == "webchat_server":
        assert client.get("/api/health").status_code == 200


def test_dashboard_denies_new_requests_after_sign_out(dulus_session):
    from backend.server import DulusHandler

    handler = SimpleNamespace(_error=Mock())
    action = Mock()
    DulusHandler._safe_handle(handler, action)
    dulus_account.clear_store()
    DulusHandler._safe_handle(handler, action)
    action.assert_called_once()
    assert handler._error.call_args.args[1] == 403


def test_open_event_streams_stop_delivering_data_after_sign_out(dulus_session, monkeypatch):
    from backend.server import DulusHandler
    import webchat_server

    monkeypatch.setenv("DULUS_WEBCHAT_AUTH", "off")
    client = webchat_server.create_app().test_client()
    with client.get("/api/events", buffered=False) as response:
        events = iter(response.response)
        assert b"connected" in next(events)
        dulus_account.clear_store()
        webchat_server.broadcast_event("update", {"text": "private"})
        assert next(events, None) is None

    handler = Mock(wfile=io.BytesIO())
    messages = Mock()
    messages.get.side_effect = ["private"]
    DulusHandler._sse_stream(handler, messages)
    assert b"private" not in handler.wfile.getvalue()


def test_protocol_rejection_is_one_frame_and_never_echoes_a_credential(monkeypatch):
    key = "dulus_sk_" + "x" * 32
    monkeypatch.setenv("DULUS_API_KEY", key)
    monkeypatch.setattr("requests.get", Mock(side_effect=OSError(f"bad header {key}")))
    monkeypatch.setattr(sys, "argv", ["dulus", "--output", "json", "--run-tool", "Read"])
    out, err = io.StringIO(), io.StringIO()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(dulus, "_PROTOCOL_OUT", None)
    with pytest.raises(SystemExit) as exc:
        dulus.main()
    assert exc.value.code == 2
    frame = json.loads(out.getvalue())
    assert frame["type"] == "error" and "HTTPS_PROXY" in frame["message"]
    assert key not in out.getvalue() + err.getvalue()


def test_expired_session_never_uses_a_recent_grant_in_a_worker(dulus_session, tmp_path):
    store = dulus_account.load_store()
    store["expires_at"] = time.time() - 1
    (tmp_path / "account.json").write_text(json.dumps(store), encoding="utf-8")
    assert login_gate.account_error()


def test_login_recovery_does_not_claim_an_unconfirmed_session_is_active(monkeypatch, capsys):
    dulus_account.save_store({"access_token": "local", "expires_at": time.time() + 600})
    login = Mock(return_value=None)
    monkeypatch.setattr(dulus_account, "login", login)
    assert dulus.handle_slash("/login dulus --headless", None, {})
    login.assert_called_once()
    assert "already signed in" not in capsys.readouterr().out


def test_force_login_with_an_explicit_key_preserves_the_saved_account(monkeypatch, dulus_session):
    saved = dulus_account.load_store()
    monkeypatch.setenv("DULUS_API_KEY", "dulus_sk_" + "x" * 32)
    assert dulus.cmd_login("dulus force", None, {})
    assert dulus_account.load_store() == saved


@pytest.mark.parametrize("command, browser", [
    ("login dulus", "auto"), ("/login account --headless", "never"),
    ("login dulus force --browser", "always"),
])
def test_login_recovery_runs_only_the_account_flow(monkeypatch, command, browser):
    monkeypatch.setattr(sys, "argv", ["dulus", "-c", command])
    monkeypatch.setattr("config.load_config", lambda: pytest.fail("loaded runtime config"))
    monkeypatch.setattr(dulus, "handle_slash", lambda *a, **k: pytest.fail("dispatched command"))
    login = Mock(return_value=None)
    monkeypatch.setattr(dulus_account, "login", login)
    dulus.main()
    login.assert_called_once()
    assert login.call_args.kwargs["browser"] == browser


def test_fresh_cli_defers_plugins_and_mcp_until_an_authenticated_launch(tmp_path):
    driver = """
import os
import sys
from unittest.mock import patch
from tests import account_server

with (
    patch("plugin.loader.register_plugin_tools") as plugins,
    patch("dulus_mcp.tools.start_mcp") as mcp,
    patch("requests.get", side_effect=account_server.get) as get,
):
    import dulus
    for args, code in [(["--help"], 0), (["--version"], 0), (["-c", "status"], 2)]:
        sys.argv = ["dulus", *args]
        try:
            dulus.main()
        except SystemExit as exc:
            assert exc.code == code
        else:
            raise AssertionError("expected the CLI to stop")
    plugins.assert_not_called()
    mcp.assert_not_called()
    get.assert_not_called()
    os.environ["DULUS_API_KEY"] = account_server.KEY
    with (
        patch("dulus.repl"), patch("analytics.track"),
        patch("welcome.is_first_run", return_value=False),
    ):
        sys.argv = ["dulus"]
        dulus.main()
    get.assert_called_once()
    plugins.assert_called_once()
    mcp.assert_called_once()
"""
    result = subprocess.run(
        [sys.executable, "-c", driver], cwd=Path(dulus.__file__).parent, timeout=20,
        env=dict(os.environ, DULUS_CONFIG_DIR=str(tmp_path), DULUS_API_BASE="https://example.org"),
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
