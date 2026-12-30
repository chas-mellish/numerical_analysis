"""Open the web learning tool in the user's browser once ``gerald-na serve`` answers."""

import os
import socket
import sys
import threading
import time
import webbrowser

__all__ = ["browser_available", "open_when_ready", "page_url", "port_answers"]

STARTUP_TIMEOUT_S = 60.0
POLL_INTERVAL_S = 0.1

# A server bound to every interface is reached through the loopback address.
_WILDCARD_HOSTS = {"": "127.0.0.1", "0.0.0.0": "127.0.0.1", "::": "::1"}  # noqa: S104


def _connect_host(host: str) -> str:
    return _WILDCARD_HOSTS.get(host, host)


def page_url(host: str, port: int, program_id: str = "") -> str:
    """Return the address of the home page, or of the page of ``program_id``."""
    name = _connect_host(host)
    if ":" in name:
        name = f"[{name}]"
    path = f"programs/{program_id}" if program_id else ""
    return f"http://{name}:{port}/{path}"


def port_answers(host: str, port: int) -> bool:
    """Whether something accepts connections on ``host``:``port``."""
    try:
        with socket.create_connection((_connect_host(host), port), timeout=1.0):
            return True
    except OSError:
        return False


def browser_available() -> bool:
    """Whether a graphical browser can be expected.

    Without a display, ``webbrowser`` falls back to text browsers (lynx, w3m), which would take
    over the terminal the server is running in. ``BROWSER`` is an explicit choice and is respected.
    """
    if sys.platform in ("win32", "darwin"):
        return True
    return any(os.environ.get(name) for name in ("BROWSER", "DISPLAY", "WAYLAND_DISPLAY"))


def _wait_and_open(host: str, port: int, url: str, timeout_s: float) -> None:
    deadline = time.monotonic() + timeout_s
    while not port_answers(host, port):
        if time.monotonic() >= deadline:
            return
        time.sleep(POLL_INTERVAL_S)
    if not webbrowser.open(url):
        print(f"No browser could be started; open {url} yourself.", file=sys.stderr)


def open_when_ready(
    host: str, port: int, url: str, *, timeout_s: float = STARTUP_TIMEOUT_S
) -> threading.Thread:
    """Open ``url`` from a background thread as soon as the server accepts connections."""
    thread = threading.Thread(
        target=_wait_and_open, args=(host, port, url, timeout_s), name="open-browser", daemon=True
    )
    thread.start()
    return thread
