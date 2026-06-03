"""Tests for the dryrun module — truthy/falsy env-var parsing and caching."""

import pytest

from ibidem.magnus_spiller.dryrun import is_dry_run


class TestIsDryRun:
    """Behavioural tests for the ``is_dry_run()`` function."""

    # ── truthy values ──────────────────────────────────────────────

    @pytest.mark.parametrize(
        "value",
        [
            "1",
            "true",
            "True",
            "TRUE",
            "yes",
            "Yes",
            "YES",
            " yes ",
            "\ttrue\n",
        ],
    )
    def test_truthy_values(self, value, monkeypatch):
        """Value in {1, true, yes} (case-insensitive, stripped) → True."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", value)
        is_dry_run.cache_clear()
        assert is_dry_run() is True

    # ── falsy values ───────────────────────────────────────────────

    @pytest.mark.parametrize(
        "value",
        [
            "0",
            "false",
            "False",
            "FALSE",
            "no",
            "No",
            "NO",
            "",
            "on",
            "enabled",
            "2",
            "disable",
            "tru",
            "ye",
        ],
    )
    def test_falsy_values(self, value, monkeypatch):
        """Values outside {1, true, yes} → False."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", value)
        is_dry_run.cache_clear()
        assert is_dry_run() is False

    def test_unset_env_var(self, monkeypatch):
        """Env var not set → False."""
        monkeypatch.delenv("MAGNUS_SPILLER_DRY_RUN", raising=False)
        is_dry_run.cache_clear()
        assert is_dry_run() is False

    # ── caching ────────────────────────────────────────────────────

    def test_cache_clear_resets_state(self, monkeypatch):
        """After changing the env var, cache_clear forces re-read."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "1")
        is_dry_run.cache_clear()
        assert is_dry_run() is True  # cache populated with True

        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "0")
        # Without clear, still cached True.
        assert is_dry_run() is True

        # After clear, reads env again.
        is_dry_run.cache_clear()
        assert is_dry_run() is False
