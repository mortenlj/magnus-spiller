"""Tests for the screensaver module — pure functions only.

Covers ``classify_line`` and ``ensure_xscreensaver_available``.
Does **not** test ``Watcher`` or ``deactivate`` (those spawn subprocesses).
"""

import logging
from unittest.mock import patch

import pytest

from ibidem.magnus_spiller.dryrun import is_dry_run
from ibidem.magnus_spiller.screensaver import (
    Event,
    XscreensaverMissingError,
    classify_line,
    deactivate,
    ensure_xscreensaver_available,
)


class TestClassifyLine:
    """Behavioural tests for the pure ``classify_line`` function."""

    def test_lock_with_timestamp(self):
        """LOCK with a timestamp → Event.LOCK."""
        assert classify_line("LOCK 1700000000") is Event.LOCK

    def test_blank_with_timestamp(self):
        """BLANK with a timestamp → Event.BLANK."""
        assert classify_line("BLANK 1700000000") is Event.BLANK

    def test_unblank_with_timestamp(self):
        """UNBLANK with a timestamp → Event.UNBLANK."""
        assert classify_line("UNBLANK 1700000000") is Event.UNBLANK

    def test_run_with_timestamp(self):
        """RUN with a timestamp → Event.RUN."""
        assert classify_line("RUN 1700000000") is Event.RUN

    def test_empty_string(self):
        """Empty string → None."""
        assert classify_line("") is None

    def test_whitespace_only(self):
        """Whitespace-only string → None."""
        assert classify_line("   ") is None

    def test_garbage_line(self):
        """Unrecognised token → None."""
        assert classify_line("garbage line") is None

    def test_lowercase_token(self):
        """Lowercase token is matched case-insensitively."""
        assert classify_line("lock 123") is Event.LOCK

    def test_lock_no_timestamp(self):
        """LOCK without a timestamp → Event.LOCK."""
        assert classify_line("LOCK") is Event.LOCK


class TestEnsureXscreensaverAvailable:
    """Tests for the ``ensure_xscreensaver_available`` preflight."""

    def test_raises_when_not_found(self):
        """``shutil.which`` returns None → raise XscreensaverMissingError."""
        with patch("ibidem.magnus_spiller.screensaver.shutil.which", return_value=None):
            with pytest.raises(XscreensaverMissingError, match="not found on PATH"):
                ensure_xscreensaver_available()

    def test_succeeds_when_found(self):
        """``shutil.which`` returns a path → no exception."""
        with patch(
            "ibidem.magnus_spiller.screensaver.shutil.which",
            return_value="/usr/bin/xscreensaver-command",
        ):
            ensure_xscreensaver_available()  # should not raise


class TestDeactivateDryRun:
    """Tests for ``deactivate`` when dry-run mode is active."""

    def test_skips_subprocess_call(self, monkeypatch):
        """With dry-run on, ``deactivate()`` does not invoke subprocess."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "1")
        is_dry_run.cache_clear()

        with patch("ibidem.magnus_spiller.screensaver.subprocess.run") as mock_run:
            deactivate()

        mock_run.assert_not_called()

    def test_logs_debug_message(self, monkeypatch, caplog):
        """With dry-run on, a DEBUG log with [dry-run] is emitted."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "1")
        is_dry_run.cache_clear()

        with patch("ibidem.magnus_spiller.screensaver.subprocess.run"):
            with caplog.at_level(logging.DEBUG):
                deactivate()

        assert any("[dry-run]" in rec.message for rec in caplog.records)
        assert any("skipping xscreensaver" in rec.message for rec in caplog.records)
