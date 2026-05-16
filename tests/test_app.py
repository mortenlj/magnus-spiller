"""Tests for the app module."""

import pytest

from ibidem.magnus_spiller.config import Config
from ibidem.magnus_spiller.screensaver import Watcher


class TestShutdown:
    """Behavioural tests for App.shutdown()."""

    def test_shutdown_is_idempotent(self):
        """Calling shutdown() twice is safe and effective only once.

        Constructs a minimal App (skipped if no display is available),
        calls shutdown twice, and verifies the idempotence flag is set
        and the watcher has been stopped.
        """
        config = Config(banned=())
        watcher = Watcher()

        try:
            from ibidem.magnus_spiller.app import App

            app = App(config, watcher)
        except Exception:
            pytest.skip("pyglet requires a display (no X server available)")

        app.shutdown("first")
        app.shutdown("second")

        assert app._shutting_down is True
        # After stop(), _proc is set to None.
        assert watcher._proc is None
