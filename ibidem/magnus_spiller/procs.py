"""Process management helpers.

Provides a pure matcher and an impure cycle function that enumerates
running processes and SIGTERMs anything matching banned rules.
"""

import logging
import os
from collections.abc import Iterable
from dataclasses import dataclass

import psutil

from ibidem.magnus_spiller.config import BannedRule
from ibidem.magnus_spiller.dryrun import is_dry_run

logger = logging.getLogger(__name__)

_MAX_CMDLINE_LENGTH = 200
_TRUNCATION_SUFFIX = "…"


@dataclass(frozen=True)
class Killed:
    pid: int
    name: str
    cmdline: str


def matches(rule: BannedRule, name: str, cmdline: str) -> bool:
    """Pure matcher.

    Returns *True* iff:
      - *name* equals *rule.name* (case-sensitive, exact), AND
      - *rule.cmdline_contains* is *None* OR *rule.cmdline_contains* as a
        substring is present in *cmdline*.
    """
    if rule.name != name:
        return False
    if rule.cmdline_contains is None:
        return True
    return rule.cmdline_contains in cmdline


def _truncate(text: str, max_length: int = _MAX_CMDLINE_LENGTH) -> str:
    """Truncate *text* to *max_length* chars, appending ``…`` if cut."""
    if len(text) > max_length:
        return text[:max_length] + _TRUNCATION_SUFFIX
    return text


def kill_banned(rules: Iterable[BannedRule]) -> list[Killed]:
    """Iterate all running processes; for each that matches any rule, send SIGTERM.

    Returns the list of processes that were sent SIGTERM this cycle
    (one *Killed* per process).

    Skips the current process and its parents (defensive: don't terminate
    ourselves).  Handles *psutil.NoSuchProcess*, *AccessDenied*, and
    *ZombieProcess* gracefully (log DEBUG, continue).  Logs each SIGTERM at
    INFO: ``terminated <name> pid=<pid> cmdline=<cmdline>``.

    Never raises on individual process errors; only propagates programming
    errors.
    """
    own_pids = {os.getpid()} | {p.pid for p in psutil.Process().parents()}
    killed: list[Killed] = []
    rules_list = list(rules)

    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        pid = proc.info["pid"]
        if pid in own_pids:
            continue

        name = proc.info["name"] or ""
        raw_cmdline = proc.info["cmdline"]
        cmdline = " ".join(raw_cmdline) if raw_cmdline else ""

        for rule in rules_list:
            if not matches(rule, name, cmdline):
                continue

            if is_dry_run():
                truncated = _truncate(cmdline)
                logger.info(
                    "[dry-run] would terminate %s pid=%d cmdline=%s",
                    name,
                    pid,
                    truncated,
                )
                killed.append(Killed(pid=pid, name=name, cmdline=truncated))
                break

            try:
                proc.terminate()
            except psutil.NoSuchProcess:
                logger.debug(
                    "process %s (pid=%d) vanished before terminate", name, pid
                )
                break
            except psutil.AccessDenied:
                logger.warning(
                    "can't kill %s (pid=%d): permission denied", name, pid
                )
                break

            truncated = _truncate(cmdline)
            logger.info("terminated %s pid=%d cmdline=%s", name, pid, truncated)
            killed.append(Killed(pid=pid, name=name, cmdline=truncated))
            break  # first-match-wins, move to next process

    return killed
