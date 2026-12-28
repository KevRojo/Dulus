"""An HTTP response for CLI subprocess tests. No real account or network access."""
from unittest.mock import Mock

KEY = "dulus_sk_" + "0" * 32


def get(url: str, *, headers: dict, timeout: float, allow_redirects: bool) -> Mock:
    assert url == "https://control.dulus.ai/v1/fuel"
    assert headers == {"Authorization": f"Bearer {KEY}"}
    assert not allow_redirects and 0 < timeout <= 10
    return Mock(status_code=200, json=Mock(return_value={"availableUnits": 0}))
