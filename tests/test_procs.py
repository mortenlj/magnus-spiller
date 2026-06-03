"""Tests for the procs module — pure matcher and kill_banned behaviour."""

from unittest.mock import MagicMock, patch

import psutil

from ibidem.magnus_spiller.config import BannedRule
from ibidem.magnus_spiller.dryrun import is_dry_run
from ibidem.magnus_spiller.procs import Killed, kill_banned, matches


class TestMatches:
    """Behavioural tests for the pure matches() function."""

    def test_exact_name_match_no_cmdline_contains(self):
        """Exact name match with cmdline_contains=None → True."""
        rule = BannedRule(name="slack")
        assert matches(rule, name="slack", cmdline="/usr/bin/slack") is True

    def test_name_mismatch(self):
        """Name differs → False, regardless of cmdline."""
        rule = BannedRule(name="slack")
        assert matches(rule, name="Slack", cmdline="/usr/bin/Slack") is False

    def test_name_match_with_cmdline_contains_present(self):
        """Name match + cmdline_contains substring present → True."""
        rule = BannedRule(name="electron", cmdline_contains="teams")
        assert (
            matches(rule, name="electron", cmdline="electron --app=teams-for-linux")
            is True
        )

    def test_name_match_with_cmdline_contains_absent(self):
        """Name match + cmdline_contains substring absent → False."""
        rule = BannedRule(name="electron", cmdline_contains="discord")
        assert (
            matches(rule, name="electron", cmdline="electron --app=teams-for-linux")
            is False
        )

    def test_name_match_with_empty_cmdline_contains(self):
        """Name match + cmdline_contains="" → True (empty string is substring of
        everything)."""
        rule = BannedRule(name="slack", cmdline_contains="")
        assert matches(rule, name="slack", cmdline="/usr/bin/slack") is True

    def test_case_sensitivity(self):
        """Case mismatch between rule.name and name → False."""
        rule = BannedRule(name="Slack")
        assert matches(rule, name="slack", cmdline="/usr/bin/slack") is False

    def test_electron_cmdline_matches_when_name_included(self):
        """name="electron", cmdline_contains="teams", cmdline includes the
        Electron-style app argument."""
        rule = BannedRule(name="electron", cmdline_contains="teams")
        assert (
            matches(rule, name="electron", cmdline="electron --app=teams-for-linux")
            is True
        )


class TestKillBannedDryRun:
    """Tests for ``kill_banned`` when dry-run mode is active."""

    def _make_mock_proc(self, pid: int, name: str, cmdline: list[str]):
        proc = MagicMock(spec=psutil.Process)
        proc.info = {"pid": pid, "name": name, "cmdline": cmdline}
        return proc

    def test_returns_killed_without_calling_terminate(self, monkeypatch):
        """With dry-run on, kill_banned returns Killed entries but never calls
        terminate()."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "1")
        is_dry_run.cache_clear()

        mock_proc = self._make_mock_proc(9999, "slack", ["/usr/bin/slack"])

        with (
            patch("ibidem.magnus_spiller.procs.os.getpid", return_value=12345),
            patch("ibidem.magnus_spiller.procs.psutil.Process") as mock_process_cls,
            patch(
                "ibidem.magnus_spiller.procs.psutil.process_iter",
                return_value=[mock_proc],
            ),
        ):
            mock_process_cls.return_value.parents.return_value = []
            killed = kill_banned([BannedRule(name="slack")])

        assert len(killed) == 1
        assert killed[0] == Killed(pid=9999, name="slack", cmdline="/usr/bin/slack")
        mock_proc.terminate.assert_not_called()

    def test_dry_run_multiple_processes(self, monkeypatch):
        """Multiple matching processes all produce Killed entries."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "1")
        is_dry_run.cache_clear()

        procs = [
            self._make_mock_proc(1001, "slack", ["/usr/bin/slack"]),
            self._make_mock_proc(1002, "teams", ["/usr/bin/teams"]),
        ]

        with (
            patch("ibidem.magnus_spiller.procs.os.getpid", return_value=12345),
            patch("ibidem.magnus_spiller.procs.psutil.Process") as mock_process_cls,
            patch(
                "ibidem.magnus_spiller.procs.psutil.process_iter",
                return_value=procs,
            ),
        ):
            mock_process_cls.return_value.parents.return_value = []
            killed = kill_banned([BannedRule(name="slack"), BannedRule(name="teams")])

        assert len(killed) == 2
        for p in procs:
            p.terminate.assert_not_called()

    def test_skips_own_pids_even_in_dry_run(self, monkeypatch):
        """The current process and its parents are still skipped."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "1")
        is_dry_run.cache_clear()

        own_proc = self._make_mock_proc(12345, "magnus-spiller", ["magnus-spiller"])
        other_proc = self._make_mock_proc(9999, "slack", ["/usr/bin/slack"])

        with (
            patch("ibidem.magnus_spiller.procs.os.getpid", return_value=12345),
            patch("ibidem.magnus_spiller.procs.psutil.Process") as mock_process_cls,
            patch(
                "ibidem.magnus_spiller.procs.psutil.process_iter",
                return_value=[own_proc, other_proc],
            ),
        ):
            mock_process_cls.return_value.parents.return_value = []
            killed = kill_banned([BannedRule(name="slack")])

        assert len(killed) == 1
        assert killed[0].pid == 9999
