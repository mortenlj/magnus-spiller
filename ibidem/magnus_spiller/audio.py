"""Audio output management — switch default sink and unmute via ``pactl``.

Follows the existing codebase pattern: pure parsers/matchers separated from
I/O, custom domain exceptions, and module-level logger.
"""

import logging
import subprocess
from dataclasses import dataclass

from ibidem.magnus_spiller.dryrun import is_dry_run

logger = logging.getLogger(__name__)


class AudioError(Exception):
    """Raised when audio sink selection fails (no match, ambiguous match)."""


@dataclass(frozen=True)
class Sink:
    """A PulseAudio sink as reported by ``pactl list sinks``."""

    name: str
    description: str


def parse_sinks(pactl_list_output: str) -> tuple[Sink, ...]:
    """Parse the output of ``pactl list sinks`` into a tuple of *Sink*.

    The output consists of one or more blocks separated by blank lines, each
    starting with ``Sink #N``.  This function extracts the ``Name:`` and
    ``Description:`` fields from each block.  Blocks missing either field are
    silently skipped.

    Args:
        pactl_list_output: Raw stdout from ``pactl list sinks``.

    Returns:
        A tuple of parsed *Sink* instances (may be empty).
    """
    sinks: list[Sink] = []
    # Split on blank lines to get per-sink blocks.
    for block in pactl_list_output.split("\n\n"):
        block = block.strip()
        if not block or not block.startswith("Sink "):
            continue

        name: str | None = None
        description: str | None = None
        for line in block.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("Name:"):
                name = stripped[len("Name:") :].strip()
            elif stripped.startswith("Description:"):
                description = stripped[len("Description:") :].strip()

        if name is not None and description is not None:
            sinks.append(Sink(name=name, description=description))

    return tuple(sinks)


def select_sink(sinks: tuple[Sink, ...], query: str) -> Sink:
    """Find the single *Sink* whose description contains *query* (case-insensitive).

    Args:
        sinks: Available sinks from ``parse_sinks``.
        query: Case-insensitive substring to match against sink descriptions.

    Returns:
        The matching *Sink*.

    Raises:
        AudioError: If no sink matches, or if more than one sink matches (the
            message includes the candidate descriptions).
    """
    query_lower = query.lower()
    matches = [s for s in sinks if query_lower in s.description.lower()]

    if len(matches) == 0:
        raise AudioError(
            f"no audio sink matches '{query}' (available: "
            f"{[s.description for s in sinks]})"
        )

    if len(matches) > 1:
        raise AudioError(
            f"multiple audio sinks match '{query}': {[s.description for s in matches]}"
        )

    return matches[0]


def apply_audio_output(query: str) -> None:
    """Make the sink matching *query* the default and unmute it.

    This is the sole I/O entry point for the audio module.  It:

    1. Runs ``pactl list sinks`` and parses the output.
    2. Selects the sink whose description matches *query*.
    3. Runs ``pactl set-default-sink <name>``.
    4. Runs ``pactl set-sink-mute <name> 0``.

    Failures are logged at WARNING and swallowed — the caller (startup) must
    never abort because of audio setup.

    Args:
        query: Case-insensitive substring match against sink description.
    """
    try:
        result = subprocess.run(
            ["pactl", "list", "sinks"],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        logger.warning("pactl not found on PATH — skipping audio output setup")
        return
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or "").strip()
        logger.warning(
            "pactl list sinks failed (exit %d): %s — skipping audio output setup",
            exc.returncode,
            stderr or "(no stderr)",
        )
        return

    sinks = parse_sinks(result.stdout)

    try:
        sink = select_sink(sinks, query)
    except AudioError as exc:
        logger.warning(
            "audio sink selection failed: %s — skipping audio output setup", exc
        )
        return

    if is_dry_run():
        logger.info(
            "[dry-run] would set default sink to %s (description: %s)",
            sink.name,
            sink.description,
        )
        return

    logger.info(
        "setting audio output to sink %s (description: %s)",
        sink.name,
        sink.description,
    )

    try:
        subprocess.run(
            ["pactl", "set-default-sink", sink.name],
            check=True,
            capture_output=True,
            text=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        logger.warning(
            "pactl set-default-sink failed: %s — skipping unmute",
            exc,
        )
        return

    try:
        subprocess.run(
            ["pactl", "set-sink-mute", sink.name, "0"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        logger.warning(
            "pactl set-sink-mute failed: %s — audio may still be muted",
            exc,
        )
