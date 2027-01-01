"""Exercise CLI warning filters before the first dependency import."""

import subprocess
import sys
from pathlib import Path

import pytest


def test_startup_filters_only_pyopenssl_dsa_deprecation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A fresh interpreter and a stand-in for requests.exceptions make import order
    # observable even when the machine has no pyOpenSSL installed.
    requests = tmp_path / "requests"
    requests.mkdir()
    (requests / "__init__.py").touch()
    (requests / "exceptions.py").write_text(
        """\
import warnings

class RequestsDependencyWarning(Warning):
    pass

class CryptographyDeprecationWarning(UserWarning):
    pass

dsa = ("DSA is deprecated and support will be removed in a future release. "
       "Use a more modern signature algorithm.")

def emit(message, line):
    warnings.warn_explicit(message, CryptographyDeprecationWarning,
                           "crypto.py", line, module="OpenSSL.crypto")

emit(dsa, 87)
emit(dsa, 94)
emit("Unrelated deprecation", 95)
warnings.warn(dsa, CryptographyDeprecationWarning)
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    result = subprocess.run(
        [sys.executable, "-W", "always", "-m", "dulus", "--version"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True, check=True, timeout=30,
    )
    assert result.stdout.startswith("dulus v")
    assert "crypto.py:87:" not in result.stderr
    assert "crypto.py:94:" not in result.stderr
    assert "CryptographyDeprecationWarning: Unrelated deprecation" in result.stderr
    assert result.stderr.count("CryptographyDeprecationWarning: DSA is deprecated") == 1
