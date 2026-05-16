"""Tests for the logging setup module."""

import logging

import pytest

from ibidem.magnus_spiller import logging_setup


@pytest.fixture(autouse=True)
def reset_logging_state():
    """Remove all handlers from the root logger and reset the module flag
    before each test so tests are hermetic.
    """
    root = logging.getLogger()
    # Remove any handlers added by previous tests.
    for handler in list(root.handlers):
        root.removeHandler(handler)
    # Reset the idempotency guard.
    logging_setup._initialized = False
    yield


class TestSetupLogging:
    """Behavioural tests for setup_logging()."""

    def test_idempotent(self):
        """Calling setup_logging twice must add exactly two handlers the first
        time and zero additional handlers the second time.
        """
        root = logging.getLogger()
        before = len(root.handlers)

        logging_setup.setup_logging()
        after_first = len(root.handlers)

        logging_setup.setup_logging()
        after_second = len(root.handlers)

        # First call adds 2 handlers (stderr + file).
        assert after_first - before == 2
        # Second call adds nothing (idempotent).
        assert after_second == after_first

    def test_default_level_is_info(self):
        """Without MAGNUS_SPILLER_LOG, root level should be INFO."""
        logging_setup.setup_logging()
        assert logging.getLogger().level == logging.INFO

    def test_debug_env_yields_debug_level(self, monkeypatch):
        """MAGNUS_SPILLER_LOG=debug sets root level to DEBUG."""
        monkeypatch.setenv("MAGNUS_SPILLER_LOG", "debug")
        logging_setup.setup_logging()
        assert logging.getLogger().level == logging.DEBUG

    def test_debug_env_case_insensitive(self, monkeypatch):
        """MAGNUS_SPILLER_LOG=DEBUG (uppercase) also sets root level to DEBUG."""
        monkeypatch.setenv("MAGNUS_SPILLER_LOG", "DEBUG")
        logging_setup.setup_logging()
        assert logging.getLogger().level == logging.DEBUG

    def test_other_env_value_yields_info(self, monkeypatch):
        """MAGNUS_SPILLER_LOG=something-else should default to INFO."""
        monkeypatch.setenv("MAGNUS_SPILLER_LOG", "something-else")
        logging_setup.setup_logging()
        assert logging.getLogger().level == logging.INFO
