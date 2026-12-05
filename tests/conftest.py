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
