import os
from unittest.mock import patch

import pytest

from keepalive.pinger import PingResult, load_config, ping


def test_load_config_reads_url_and_interval(monkeypatch):
    monkeypatch.setenv("TARGET_URL", "https://twelvetwo.onrender.com/")
    monkeypatch.setenv("INTERVAL_MINUTES", "12")

    config = load_config()

    assert config.urls == ("https://twelvetwo.onrender.com/",)
    assert config.interval_minutes == 12


def test_load_config_reads_a_comma_separated_list(monkeypatch):
    monkeypatch.setenv(
        "TARGET_URL",
        "https://twelvetwo.onrender.com/, https://local-calls.onrender.com/,",
    )

    config = load_config()

    assert config.urls == (
        "https://twelvetwo.onrender.com/",
        "https://local-calls.onrender.com/",
    )


def test_load_config_defaults_to_ten_minutes(monkeypatch):
    monkeypatch.setenv("TARGET_URL", "https://twelvetwo.onrender.com/")
    monkeypatch.delenv("INTERVAL_MINUTES", raising=False)

    config = load_config()

    assert config.interval_minutes == 10


def test_load_config_rejects_non_positive_interval(monkeypatch):
    monkeypatch.setenv("TARGET_URL", "https://twelvetwo.onrender.com/")
    monkeypatch.setenv("INTERVAL_MINUTES", "0")

    with pytest.raises(ValueError, match="INTERVAL_MINUTES"):
        load_config()


def test_load_config_requires_target_url(monkeypatch):
    monkeypatch.delenv("TARGET_URL", raising=False)

    with pytest.raises(ValueError, match="TARGET_URL"):
        load_config()


def test_ping_with_retries_retries_failures_then_gives_up():
    from keepalive.__main__ import ping_with_retries

    failed = PingResult(url="https://twelvetwo.onrender.com/", status=None, ok=False)
    sleeps = []
    with patch("keepalive.__main__.ping", return_value=failed) as pinged:
        result = ping_with_retries(
            "https://twelvetwo.onrender.com/",
            timeout_seconds=20,
            retries=3,
            delay_seconds=60,
            sleep=sleeps.append,
        )

    assert result == failed
    assert pinged.call_count == 4  # first try plus 3 retries
    assert sleeps == [60, 60, 60]


def test_ping_with_retries_stops_on_success():
    from keepalive.__main__ import ping_with_retries

    failed = PingResult(url="https://twelvetwo.onrender.com/", status=None, ok=False)
    good = PingResult(url="https://twelvetwo.onrender.com/", status=200, ok=True)
    sleeps = []
    with patch("keepalive.__main__.ping", side_effect=[failed, good]) as pinged:
        result = ping_with_retries(
            "https://twelvetwo.onrender.com/",
            timeout_seconds=20,
            sleep=sleeps.append,
        )

    assert result == good
    assert pinged.call_count == 2
    assert sleeps == [60]


def test_ping_returns_status_from_the_site():
    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"ok"

    with patch("keepalive.pinger.urlopen", return_value=FakeResponse()) as opened:
        result = ping("https://twelvetwo.onrender.com/", timeout_seconds=20)

    assert result == PingResult(url="https://twelvetwo.onrender.com/", status=200, ok=True)
    opened.assert_called_once()
    request = opened.call_args.args[0]
    assert request.full_url == "https://twelvetwo.onrender.com/"
    assert opened.call_args.kwargs["timeout"] == 20
