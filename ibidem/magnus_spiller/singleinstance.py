"""Single-instance enforcement via PID-file lock.

Provides acquire/release semantics with stale-PID detection so that a
second instance of the app can be prevented from starting.
"""

import logging
import os
from pathlib import Path

from platformdirs import user_runtime_dir

logger = logging.getLogger(__name__)

PID_PATH: Path = (
    Path(user_runtime_dir("magnus-spiller", appauthor=False)) / "magnus-spiller.pid"
)


class AlreadyRunningError(Exception):
    """Raised when another instance holds the PID file and is alive."""

    def __init__(self, pid: int) -> None:
        super().__init__(f"another instance is running (pid={pid})")
        self.pid = pid


def _pid_alive(pid: int) -> bool:
    """Check whether *pid* refers to a live process via ``os.kill(pid, 0)``.

    Returns *True* if the process exists (including if we lack permission to
    signal it), *False* if the pid is definitely dead.
    """
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _write_pid_atomic(path: Path, pid: int) -> None:
    """Atomically write *pid* to *path* via a temp-file + rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(f"{pid}\n", encoding="utf-8")
    tmp.replace(path)


def acquire(path: Path | None = None) -> None:
    """Acquire the PID lock by writing the current PID atomically.

    If the file exists and the PID inside refers to a live process,
    raise *AlreadyRunningError(pid)*.

    If the file exists but the PID is dead (or unparseable), treat it
    as stale, log INFO, overwrite it.

    Ensures parent directory exists.  Writes PID + newline via an atomic
    rename of a temp file in the same directory.
    """
    if path is None:
        path = PID_PATH

    if path.exists():
        raw = path.read_text(encoding="utf-8").strip()
        try:
            existing_pid = int(raw)
        except ValueError:
            logger.info("stale pid file (unparseable): %s", path)
        else:
            if _pid_alive(existing_pid):
                raise AlreadyRunningError(existing_pid)
            logger.info("stale pid file (pid %s not alive): %s", existing_pid, path)

    our_pid = os.getpid()
    _write_pid_atomic(path, our_pid)
    logger.info("acquired single-instance lock pid=%d path=%s", our_pid, path)


def release(path: Path | None = None) -> None:
    """Best-effort delete of the PID file.

    Only removes the file if its content matches our own PID (so we don't
    nuke a file owned by a concurrent instance that overtook us).

    On any error, log DEBUG and continue.  Never raises.
    """
    if path is None:
        path = PID_PATH

    try:
        try:
            raw = path.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return

        try:
            pid = int(raw)
        except ValueError:
            logger.debug("pid file content unparseable, not removing: %s", path)
            return

        if pid == os.getpid():
            path.unlink()
        else:
            logger.debug(
                "pid file owned by %s (we are %s), not removing: %s",
                pid,
                os.getpid(),
                path,
            )
    except Exception:
        logger.debug("failed to release single-instance lock: %s", path, exc_info=True)
