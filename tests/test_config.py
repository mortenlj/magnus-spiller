"""Tests for the config module."""

import tomllib
from pathlib import Path

import pytest

from ibidem.magnus_spiller.config import (
    CONFIG_PATH,
    BannedRule,
    Config,
    ConfigError,
    load_config,
)


class TestLoadConfig:
    """Behavioural tests for load_config()."""

    def test_default_write_on_missing(self, tmp_path):
        """Missing file → default written, Config(banned=()) returned,
        and the written content is valid TOML.
        """
        config_path = tmp_path / "config.toml"
        assert not config_path.exists()

        result = load_config(config_path)

        assert result == Config(banned=())
        assert config_path.exists()

        # Verify the written file is valid TOML and parseable.
        data = tomllib.loads(config_path.read_text(encoding="utf-8"))
        assert data == {"banned": []}

    def test_parse_existing_valid_file(self, tmp_path):
        """A file with two [[banned]] entries returns the correct Config."""
        config_path = tmp_path / "config.toml"
        config_path.write_text(
            """\
[[banned]]
name = "slack"

[[banned]]
name = "electron"
cmdline_contains = "teams-for-linux"
""",
            encoding="utf-8",
        )

        result = load_config(config_path)

        assert result == Config(
            banned=(
                BannedRule(name="slack"),
                BannedRule(name="electron", cmdline_contains="teams-for-linux"),
            )
        )

    def test_missing_banned_key(self, tmp_path):
        """Omitting the 'banned' key entirely returns Config(banned=())."""
        config_path = tmp_path / "config.toml"
        config_path.write_text("other_key = 1\n", encoding="utf-8")

        result = load_config(config_path)

        assert result == Config(banned=())

    def test_invalid_toml_raises_config_error(self, tmp_path):
        """Malformed TOML raises ConfigError."""
        config_path = tmp_path / "config.toml"
        config_path.write_text("this is not valid toml = [===\n", encoding="utf-8")

        with pytest.raises(ConfigError):
            load_config(config_path)

    def test_schema_violation_raises_config_error(self, tmp_path):
        """A [[banned]] entry where 'name' is not a string raises ConfigError."""
        config_path = tmp_path / "config.toml"
        config_path.write_text(
            """\
[[banned]]
name = 42
""",
            encoding="utf-8",
        )

        with pytest.raises(ConfigError):
            load_config(config_path)

    def test_unknown_keys_ignored(self, tmp_path):
        """Unknown keys in a [[banned]] entry are silently ignored."""
        config_path = tmp_path / "config.toml"
        config_path.write_text(
            """\
[[banned]]
name = "slack"
future_key = "should be ignored"
""",
            encoding="utf-8",
        )

        result = load_config(config_path)

        assert result == Config(banned=(BannedRule(name="slack"),))

    def test_default_path_is_expected(self):
        """CONFIG_PATH points to the expected location."""
        assert CONFIG_PATH == (
            Path.home() / ".config" / "magnus-spiller" / "config.toml"
        )
