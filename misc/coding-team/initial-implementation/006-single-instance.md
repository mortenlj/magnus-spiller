# Task 006 — Single-instance module

## Context

Two simultaneous app instances would each kill the same procs (harmless) and each open a confusing window. We prevent this with a PID-file lock. Path is fixed: `~/.cache/magnus-spiller/magnus-spiller.pid`.

## Objective

Implement `ibidem/magnus_spiller/singleinstance.py` providing acquire/release semantics with stale-PID detection.

## Scope

Files touched:

- `ibidem/magnus_spiller/singleinstance.py` (implement)
- No tests (this is fundamentally OS-side state; tests would be mostly mock theatre).

### Public API

```python
from pathlib import Path

PID_PATH: Path  # = Path.home() / ".cache/magnus-spiller/magnus-spiller.pid"

class AlreadyRunningError(Exception):
    """Raised when another instance holds the PID file and is alive."""
    def __init__(self, pid: int) -> None:
        super().__init__(f"another instance is running (pid={pid})")
        self.pid = pid

def acquire(path: Path | None = None) -> None:
    """Acquire the PID lock by writing the current PID atomically.

    If the file exists and the PID inside refers to a live process,
    raise AlreadyRunningError(pid).

    If the file exists but the PID is dead (or unparseable), treat it
    as stale, log INFO, overwrite it.

    Ensures parent directory exists. Writes PID + newline via an atomic
    rename of a temp file in the same directory.
    """

def release(path: Path | None = None) -> None:
    """Best-effort delete of the PID file.

    Only removes the file if its content matches our own PID (so we don't
    nuke a file owned by a concurrent instance that overtook us).
    On any error, log DEBUG and continue. Never raises.
    """
```

### Behavior details

#### Liveness check

Use `os.kill(pid, 0)` — sends signal 0 (no-op), raises `ProcessLookupError` if pid is dead, `PermissionError` if pid exists but isn't ours. Treat `PermissionError` as "alive" (defensive: pid is in use by some process; don't blow past it).

Wrap in try/except:

```python
def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
```

#### Atomic write

```python
def _write_pid_atomic(path: Path, pid: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(f"{pid}\n", encoding="utf-8")
    tmp.replace(path)
```

#### `acquire` flow

1. Default `path` to `PID_PATH` if None.
2. If `path` exists:
   - Read content, parse as int (strip whitespace).
   - On parse failure: treat as stale, log INFO `"stale pid file (unparseable): <path>"`, fall through to write.
   - Else, if `_pid_alive(existing_pid)`: raise `AlreadyRunningError(existing_pid)`.
   - Else: log INFO `"stale pid file (pid <existing_pid> not alive): <path>"`, fall through to write.
3. Write our PID atomically.
4. Log INFO `"acquired single-instance lock pid=<our_pid> path=<path>"`.

#### `release` flow

1. Default `path` to `PID_PATH` if None.
2. Try to read the file. If missing: return silently.
3. Try to parse as int; if matches `os.getpid()`, `path.unlink()`.
4. If parse fails or PID doesn't match: log DEBUG, don't unlink, return.
5. Any unexpected exception: log DEBUG and continue. Never raise.

## Caveats

- No filesystem locking primitives (fcntl/flock). PID file with liveness check is sufficient for this use case (single user, single machine).
- TOCTOU race between checking liveness and writing is possible but cosmetically irrelevant for a personal-use app launched by hand.
- Don't shell out, don't read `/proc/<pid>/status` — `os.kill(pid, 0)` is the canonical posix idiom.

## Non-goals / Later

- No file-lock primitives.
- No multi-user / system-wide single instance.
- No fancy registration with the desktop / dbus.
- No tests — see Caveats above.

## Verification

`mise run ci` must pass (the smoke test already imports the module).
