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

    def test_idempotent(self, tmp_path):
        """Calling setup_logging twice must add exactly two handlers the first
        time and zero additional handlers the second time.
        """
        root = logging.getLogger()
        before = len(root.handlers)

        logging_setup.setup_logging(tmp_path)
        after_first = len(root.handlers)

        logging_setup.setup_logging(tmp_path)
        after_second = len(root.handlers)

        # First call adds 2 handlers (stderr + file).
        assert after_first - before == 2
        # Second call adds nothing (idempotent).
        assert after_second == after_first

    def test_default_level_is_info(self, tmp_path):
        """Without MAGNUS_SPILLER_LOG, root level should be INFO."""
        logging_setup.setup_logging(tmp_path)
        assert logging.getLogger().level == logging.INFO

    def test_debug_env_yields_debug_level(self, monkeypatch, tmp_path):
        """MAGNUS_SPILLER_LOG=debug sets root level to DEBUG."""
        monkeypatch.setenv("MAGNUS_SPILLER_LOG", "debug")
        logging_setup.setup_logging(tmp_path)
        assert logging.getLogger().level == logging.DEBUG

    def test_debug_env_case_insensitive(self, monkeypatch, tmp_path):
        """MAGNUS_SPILLER_LOG=DEBUG (uppercase) also sets root level to DEBUG."""
        monkeypatch.setenv("MAGNUS_SPILLER_LOG", "DEBUG")
        logging_setup.setup_logging(tmp_path)
        assert logging.getLogger().level == logging.DEBUG

    def test_other_env_value_yields_info(self, monkeypatch, tmp_path):
        """MAGNUS_SPILLER_LOG=something-else should default to INFO."""
        monkeypatch.setenv("MAGNUS_SPILLER_LOG", "something-else")
        logging_setup.setup_logging(tmp_path)
        assert logging.getLogger().level == logging.INFO

    def test_oserror_fallback(self, tmp_path):
        """When the log directory cannot be created, only a stderr handler is
        added and the file handler is silently skipped after a warning.
        """
        # Trick: create a regular file at ``tmp_path / "log"``, then ask
        # ``setup_logging`` to write to ``tmp_path / "log" / "magnus-spiller.log"``.
        # ``tmp_path / "log"`` exists as a file, so
        # ``(tmp_path / "log").mkdir(parents=True)`` raises ``NotADirectoryError``
        # (a subclass of ``OSError``).
        bogus_parent = tmp_path / "log"
        bogus_parent.write_text("i am a file, not a directory")

        root = logging.getLogger()
        before = len(root.handlers)

        logging_setup.setup_logging(tmp_path / "log")

        after = len(root.handlers)
        # Exactly 1 handler added (stderr only; file handler failed).
        assert after - before == 1
