"""Keep the test suite away from the developer's real ~/.dulus and from Sentry.

config.py resolves its directory once, at import, from $DULUS_CONFIG_DIR or
~/.dulus, and several modules write under ``Path.home() / ".dulus"`` directly.
Without this, running pytest rewrote the real config.json (test_voice saves
voice_lang through cmd_voice) and left scratch files next to it. This runs
before any test module is imported, so every import-time path lands here.

Importing dulus also armed Sentry with the production DSN, so every pytest run,
CI included, filed the errors tests provoke on purpose as production issues.
"""
import atexit
import os
import shutil
import tempfile
from unittest.mock import patch

import pytest

_SANDBOX = tempfile.mkdtemp(prefix="dulus-tests-")
atexit.register(shutil.rmtree, _SANDBOX, ignore_errors=True)

os.environ["HOME"] = _SANDBOX            # POSIX Path.home()
os.environ["USERPROFILE"] = _SANDBOX     # Windows Path.home()
os.environ["DULUS_CONFIG_DIR"] = os.path.join(_SANDBOX, ".dulus")
os.environ["DULUS_HOME"] = os.path.join(_SANDBOX, ".dulus")
os.environ["DULUS_NO_SENTRY"] = "1"
os.environ.pop("DULUS_API_KEY", None)  # Never verify a developer's account in the suite.


@pytest.fixture
def dulus_session(tmp_path, monkeypatch):
    """Exercise normal account checks in tests that need an authenticated runtime."""
    import dulus_account

    monkeypatch.setattr(dulus_account, "_store_path", lambda: tmp_path / "account.json")
    monkeypatch.setattr(dulus_account, "_confirmation", None)
    monkeypatch.delenv("DULUS_API_KEY", raising=False)
    with patch("requests.post") as post:
        post.return_value.status_code = 200
        post.return_value.json.return_value = {
            "access_token": "test-access", "refresh_token": "test-refresh", "expires_in": 3600,
        }
        assert dulus_account.refresh("test-refresh") is not None
        assert post.call_args.args == ("https://control.dulus.ai/v1/oauth/token",)
    assert dulus_account.session_status(renew=False) == "active"
