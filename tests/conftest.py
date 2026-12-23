"""pytest configuration for ws_core tests."""

import os
import sys

# Allow importing custom_components.ws_core without a full HA environment
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Home Assistant uses Unix socket controls on Linux. Only Windows needs
# the workaround for its ProactorEventLoop and missing os.fchmod.
if sys.platform == "win32":
    import pytest_socket

    if not hasattr(os, "fchmod"):
        os.fchmod = lambda *args, **kwargs: None
    pytest_socket.disable_socket = lambda *args, **kwargs: None


import asyncio  # noqa: E402

import pytest  # noqa: E402


def _ensure_event_loop() -> None:
    """Give the main thread a current event loop if it has none.

    asyncio.run() and pytest-asyncio's runner clear the current loop on exit.
    Home Assistant's event loop policy then raises from asyncio.get_event_loop(),
    which the HA pytest plugin calls in its autouse setup fixtures, breaking
    every later test.
    """
    try:
        asyncio.get_event_loop_policy().get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())


_original_asyncio_run = asyncio.run


def _asyncio_run_keeping_loop(*args, **kwargs):
    """asyncio.run() that leaves a current loop behind (also for module fixtures)."""
    try:
        return _original_asyncio_run(*args, **kwargs)
    finally:
        _ensure_event_loop()


asyncio.run = _asyncio_run_keeping_loop


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    _ensure_event_loop()
