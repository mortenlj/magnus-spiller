# Task 005 — Screensaver module

## Context

We interact with `xscreensaver-command` to do two things:

1. **Inhibit** the screensaver by periodically running `xscreensaver-command -deactivate` (every 30s in app cycle).
2. **Detect** when xscreensaver actually locks/blanks, by running `xscreensaver-command -watch` as a long-running subprocess and parsing its stdout.

Lock detection is the signal that the gaming session has effectively ended; the app shuts down when it fires.

## Objective

Implement `ibidem/magnus_spiller/screensaver.py` with:

- A preflight helper that hard-fails if `xscreensaver-command` is not on PATH.
- A pure line classifier for `-watch` output.
- A `deactivate()` function for the periodic inhibit ping.
- A `Watcher` class that runs `-watch` in a background thread and pushes classified events onto a `queue.Queue`.

## Scope

Files touched:

- `ibidem/magnus_spiller/screensaver.py` (implement)
- `tests/test_screensaver.py` (new)

### Public API

```python
import queue
import shutil
import subprocess
import threading
from dataclasses import dataclass
from enum import Enum

class XscreensaverMissingError(Exception):
    """Raised when xscreensaver-command is not on PATH."""

class Event(Enum):
    LOCK = "LOCK"
    BLANK = "BLANK"
    UNBLANK = "UNBLANK"
    RUN = "RUN"

def ensure_xscreensaver_available() -> None:
    """Raise XscreensaverMissingError if `xscreensaver-command` is not on PATH."""
    # Uses shutil.which("xscreensaver-command"); raises with a clear message.

def deactivate() -> None:
    """Run `xscreensaver-command -deactivate`. Log errors at WARNING, do not raise."""

def classify_line(line: str) -> Event | None:
    """Pure classifier for one line of `xscreensaver-command -watch` stdout.
    Returns the corresponding Event, or None if the line is empty/unrecognized.
    """

class Watcher:
    """Runs `xscreensaver-command -watch` in a daemon thread; pushes Events onto `events`."""
    events: queue.Queue[Event]

    def __init__(self) -> None: ...
    def start(self) -> None:
        """Spawn subprocess + reader thread. Safe to call once. Idempotent on subsequent calls (log + ignore)."""
    def stop(self) -> None:
        """Terminate the subprocess and join the thread. Idempotent."""
```

### Behavior details

#### `ensure_xscreensaver_available`

- `shutil.which("xscreensaver-command")` returns None → raise `XscreensaverMissingError("xscreensaver-command not found on PATH")`.
- Otherwise no return value, no logging.

#### `deactivate`

- Runs `subprocess.run(["xscreensaver-command", "-deactivate"], check=False, capture_output=True, timeout=5)`.
- On non-zero return code, `TimeoutExpired`, or `FileNotFoundError`: log at WARNING with the failure reason. Do not raise. (The cycle should be resilient — one failed ping isn't fatal.)
- No success log (would be noise every 30s).

#### `classify_line`

Pure function. `xscreensaver-command -watch` emits lines like:

```
LOCK 1700000000
BLANK 1700000000
UNBLANK 1700000000
RUN 1700000000
```

Rules:

- Strip leading/trailing whitespace.
- Empty → return None.
- Split on whitespace, take first token (uppercase it for safety).
- Match against `Event` values (`LOCK`, `BLANK`, `UNBLANK`, `RUN`). Return the matching enum member.
- Unknown token → return None.

#### `Watcher`

- `__init__`: create `self.events = queue.Queue[Event]()`, `self._proc: subprocess.Popen | None = None`, `self._thread: threading.Thread | None = None`, `self._stopping = threading.Event()`.
- `start()`:
  - If already started (thread is alive), log INFO `"watcher already running"` and return.
  - Spawn `subprocess.Popen(["xscreensaver-command", "-watch"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)`.
  - Start a daemon thread running `self._read_loop` which:
    - Reads stdout line by line.
    - For each line: call `classify_line`; if not None, `events.put(event)`. Log each classified event at DEBUG.
    - On EOF, exit the loop. Log INFO `"watcher subprocess ended"`. Do not auto-restart.
    - On any unexpected exception, log it (ERROR) and exit the loop.
  - Log INFO `"watcher started pid=<pid>"`.
- `stop()`:
  - If `self._proc` is None, return silently.
  - Set `self._stopping`.
  - Call `self._proc.terminate()`; on `ProcessLookupError`/already-exited, ignore.
  - Wait up to 2s with `self._proc.wait(timeout=2)`; on timeout, `self._proc.kill()`.
  - Join the thread with timeout=2s.
  - Log INFO `"watcher stopped"`.
  - Set `self._proc = None`, `self._thread = None` so a second `stop()` returns silently.

### Tests (`tests/test_screensaver.py`)

Cover only `classify_line` and `ensure_xscreensaver_available`.

1. `classify_line("LOCK 1700000000")` → `Event.LOCK`
2. `classify_line("BLANK 1700000000")` → `Event.BLANK`
3. `classify_line("UNBLANK 1700000000")` → `Event.UNBLANK`
4. `classify_line("RUN 1700000000")` → `Event.RUN`
5. `classify_line("")` → `None`
6. `classify_line("   ")` → `None`
7. `classify_line("garbage line")` → `None`
8. `classify_line("lock 123")` → `Event.LOCK` (case-insensitive token)
9. `classify_line("LOCK")` → `Event.LOCK` (no timestamp)
10. `ensure_xscreensaver_available()` when `shutil.which` returns None (monkeypatch) → raises `XscreensaverMissingError`.
11. `ensure_xscreensaver_available()` when `shutil.which` returns a path → no raise, no return value.

Do **not** test `Watcher`, `deactivate`, or anything that spawns subprocesses. Manual smoke in task 010 covers those.

## Caveats

- Use `subprocess.Popen` with `text=True, bufsize=1` for line-buffered reads. Note `bufsize=1` only takes effect when `text=True`.
- The reader thread is `daemon=True` so the process can exit cleanly even if `stop()` is somehow skipped.
- Don't try to handle stderr of the long-running `-watch`; pipe it but ignore (it's mostly empty).
- Don't pre-validate `xscreensaver-command` inside `Watcher.start` — the preflight is the caller's responsibility (done in `__main__`).

## Non-goals / Later

- No DBus integration.
- No `xscreensaver-systemd` handling.
- No auto-restart of the watcher.
- No multi-platform support.

## Verification

`mise run ci` must pass.
