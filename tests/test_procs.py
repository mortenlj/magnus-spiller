"""Tests for the procs module — pure matcher only."""

from ibidem.magnus_spiller.config import BannedRule
from ibidem.magnus_spiller.procs import matches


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
