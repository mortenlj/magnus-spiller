"""Configuration loading and management."""

import logging
import tomllib
from dataclasses import dataclass
from pathlib import Path

from platformdirs import user_config_dir

logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """Raised when configuration cannot be loaded or parsed."""


@dataclass(frozen=True)
class BannedRule:
    """A rule that matches a process to be killed during a gaming session."""

    name: str
    cmdline_contains: str | None = None


@dataclass(frozen=True)
class Config:
    """In-memory representation of the user's magnus-spiller configuration."""

    banned: tuple[BannedRule, ...]
    audio_output: str | None = None


CONFIG_PATH: Path = (
    Path(user_config_dir("magnus-spiller", appauthor=False)) / "config.toml"
)

_DEFAULT_CONFIG = """\
# Magnus Spiller configuration
#
# Add entries to `banned` to declare processes that should be terminated
# while the gaming session is active. Each entry needs a `name` (matched
# against the process name) and may include an optional `cmdline_contains`
# substring for disambiguating Electron-style apps that share an executable.
#
# Examples:
#
# [[banned]]
# name = "slack"
#
# [[banned]]
# name = "electron"
# cmdline_contains = "teams-for-linux"

banned = []

# Optional: set the audio output sink on startup. The value is matched
# case-insensitively as a substring against the sink description.
# Requires `pactl` (PipeWire or PulseAudio).
# audio_output = "HDMI"
"""


def _parse_banned_rules(raw: object, path: Path) -> tuple[BannedRule, ...]:
    """Parse the ``banned`` key (a list of tables) into a tuple of BannedRule.

    Raises *ConfigError* on schema violations.
    """
    if not isinstance(raw, list):
        raise ConfigError(
            f"{path}: expected 'banned' to be a list, got {type(raw).__name__}"
        )

    rules: list[BannedRule] = []
    for i, entry in enumerate(raw):
        if not isinstance(entry, dict):
            raise ConfigError(
                f"{path}: [[banned]] entry #{i} must be a table, "
                f"got {type(entry).__name__}"
            )

        if "name" not in entry:
            raise ConfigError(
                f"{path}: [[banned]] entry #{i} is missing required 'name' field"
            )
        if not isinstance(entry["name"], str):
            raise ConfigError(
                f"{path}: [[banned]] entry #{i} 'name' must be a string, "
                f"got {type(entry['name']).__name__}"
            )

        cmdline = entry.get("cmdline_contains")
        if cmdline is not None and not isinstance(cmdline, str):
            raise ConfigError(
                f"{path}: [[banned]] entry #{i} 'cmdline_contains' must be a "
                f"string, got {type(cmdline).__name__}"
            )

        rules.append(BannedRule(name=entry["name"], cmdline_contains=cmdline))

    return tuple(rules)


def load_config(path: Path | None = None) -> Config:
    """Load config from *path* (default: *CONFIG_PATH*).

    If the file does not exist a default config is written and then parsed.
    """
    if path is None:
        path = CONFIG_PATH

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_DEFAULT_CONFIG, encoding="utf-8")
        logger.info("wrote default config to %s", path)

    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path}: invalid TOML — {exc}") from exc

    banned_raw = data.get("banned", [])
    banned = _parse_banned_rules(banned_raw, path)

    audio_output_raw = data.get("audio_output")
    audio_output: str | None
    if audio_output_raw is None:
        audio_output = None
    elif not isinstance(audio_output_raw, str):
        raise ConfigError(
            f"{path}: 'audio_output' must be a string, "
            f"got {type(audio_output_raw).__name__}"
        )
    elif audio_output_raw == "":
        audio_output = None
    else:
        audio_output = audio_output_raw

    return Config(banned=banned, audio_output=audio_output)
