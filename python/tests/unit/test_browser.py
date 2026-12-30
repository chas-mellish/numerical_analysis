"""Opening the browser for ``gerald-na serve --open``."""

import socket
import sys
import webbrowser

import pytest

from gerald_na import browser


@pytest.mark.parametrize(
    ("host", "program_id", "expected"),
    [
        ("127.0.0.1", "", "http://127.0.0.1:8000/"),
        ("127.0.0.1", "ch05_p01", "http://127.0.0.1:8000/programs/ch05_p01"),
        ("0.0.0.0", "", "http://127.0.0.1:8000/"),  # noqa: S104
        ("::", "", "http://[::1]:8000/"),
        ("localhost", "", "http://localhost:8000/"),
    ],
)
def test_page_url(host: str, program_id: str, expected: str) -> None:
    assert browser.page_url(host, 8000, program_id) == expected


def test_opens_only_after_the_server_listens(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []

    def fake_open(url: str) -> bool:
        opened.append(url)
        return True

    monkeypatch.setattr(webbrowser, "open", fake_open)
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        port: int = server.getsockname()[1]
        thread = browser.open_when_ready("127.0.0.1", port, "http://page/", timeout_s=20)
        thread.join(timeout=0.3)
        assert thread.is_alive()
        assert opened == []
        server.listen()
        thread.join(timeout=10)
    assert opened == ["http://page/"]


def test_gives_up_when_the_server_never_starts(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(webbrowser, "open", opened.append)
    monkeypatch.setattr(browser, "port_answers", lambda _host, _port: False)
    browser.open_when_ready("127.0.0.1", 1, "http://page/", timeout_s=0).join(timeout=5)
    assert opened == []


def test_browser_available_needs_a_display_on_linux(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    for name in ("BROWSER", "DISPLAY", "WAYLAND_DISPLAY"):
        monkeypatch.delenv(name, raising=False)
    assert not browser.browser_available()
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    assert browser.browser_available()
