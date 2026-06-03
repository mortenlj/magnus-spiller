"""X11 screensaver inhibition and lock detection via xscreensaver-command.

Provides:
- ``ensure_xscreensaver_available`` — preflight check.
- ``deactivate`` — periodic inhibit ping.
- ``classify_line`` — pure parser for ``-watch`` output.
- ``Watcher`` — background thread that runs ``-watch`` and pushes events.
"""

import logging
import queue
import shutil
import subprocess
import threading
from enum import Enum

from ibidem.magnus_spiller.dryrun import is_dry_run

logger = logging.getLogger(__name__)


class XscreensaverMissingError(Exception):
    """Raised when xscreensaver-command is not on PATH."""


class Event(Enum):
    LOCK = "LOCK"
    BLANK = "BLANK"
    UNBLANK = "UNBLANK"
    RUN = "RUN"


def ensure_xscreensaver_available() -> None:
    """Raise *XscreensaverMissingError* if ``xscreensaver-command`` is not on PATH."""
    if shutil.which("xscreensaver-command") is None:
        raise XscreensaverMissingError("xscreensaver-command not found on PATH")


def deactivate() -> None:
    """Run ``xscreensaver-command -deactivate``.

    Log errors at WARNING, do not raise.  Intended to be called periodically
    (every ~30 s) so one failure is not fatal.
    """
    if is_dry_run():
        logger.debug("[dry-run] skipping xscreensaver-command -deactivate")
        return

    try:
        result = subprocess.run(
            ["xscreensaver-command", "-deactivate"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode != 0:
            logger.warning(
                "xscreensaver-command -deactivate returned %d: %s",
                result.returncode,
                result.stderr.strip() or "(no stderr)",
            )
    except FileNotFoundError:
        logger.warning("xscreensaver-command not found (deactivate failed)")
    except subprocess.TimeoutExpired:
        logger.warning("xscreensaver-command -deactivate timed out")


def classify_line(line: str) -> Event | None:
    """Classify a single line of ``xscreensaver-command -watch`` output.

    Returns the corresponding *Event*, or ``None`` if the line is empty or
    unrecognised.
    """
    stripped = line.strip()
    if not stripped:
        return None

    token = stripped.split(maxsplit=1)[0].upper()

    try:
        return Event(token)
    except ValueError:
        return None


class Watcher:
    """Run ``xscreensaver-command -watch`` in a daemon thread and push events.

    Typical usage::

        watcher = Watcher()
        watcher.start()
        ...
        watcher.stop()
    """

    events: queue.Queue[Event]

    def __init__(self) -> None:
        self.events = queue.Queue[Event]()
        self._proc: subprocess.Popen | None = None
        self._thread: threading.Thread | None = None
        self._stopping = threading.Event()

    def start(self) -> None:
        """Start the watcher subprocess and reader thread.

        Idempotent — subsequent calls log an INFO message and return.
        """
        if self._thread is not None and self._thread.is_alive():
            logger.info("watcher already running")
            return

        self._proc = subprocess.Popen(
            ["xscreensaver-command", "-watch"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()
        logger.info("watcher started pid=%d", self._proc.pid)

    def stop(self) -> None:
        """Stop the watcher subprocess and join the reader thread. Idempotent."""
        if self._proc is None:
            return

        self._stopping.set()

        try:
            self._proc.terminate()
        except ProcessLookupError:
            pass  # already exited

        try:
            self._proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait()

        if self._thread is not None:
            self._thread.join(timeout=2)

        logger.info("watcher stopped")
        self._proc = None
        self._thread = None

    def _read_loop(self) -> None:
        """Reader thread target: read stdout line by line, classify, push events."""
        assert self._proc is not None and self._proc.stdout is not None
        try:
            for line in self._proc.stdout:
                event = classify_line(line)
                if event is not None:
                    logger.debug("classified event: %s", event.value)
                    self.events.put(event)
        except Exception:
            logger.exception("unexpected error in watcher read loop")
        finally:
            logger.info("watcher subprocess ended")
