# 008 — Entry wiring

## Context

All modules are now implemented. `__main__.py` currently logs a startup line and prints "Hello". This task replaces that body with full orchestration so `python -m ibidem.magnus_spiller` (and the `magnus-spiller` console script) becomes a usable app.

## Objective

`main()` orchestrates startup, runs the app, and ensures clean shutdown on all exit paths.

## Scope

Touches:
- `ibidem/magnus_spiller/__main__.py` — full rewrite of `main()`.

No new tests. This is glue.

## Required flow inside `main()`

1. **`setup_logging()`** — first thing, so subsequent steps log properly.
2. **Preflight: `ensure_xscreensaver_available()`** — wrap in `try/except XscreensaverMissingError`; on failure log ERROR `"xscreensaver-command not found on PATH; aborting"` then `sys.exit(2)`.
3. **Single-instance: `acquire()`** — wrap in `try/except AlreadyRunningError as e`; on failure log ERROR `"another instance is running (pid=%d); aborting", e.pid` then `sys.exit(3)`. On success, register `atexit.register(release)` so the PID file is always cleaned up.
4. **Load config: `config = load_config()`** — wrap in `try/except ConfigError as e`; on failure log ERROR `"failed to load config: %s", e` then `sys.exit(4)`. (`acquire`'s atexit handler will still run.)
5. **Construct `watcher = Watcher()`** and **`watcher.start()`** — no try/except; if Popen fails it's an environment problem worth surfacing.
6. **Construct `app = App(config, watcher)`**.
7. **Register a final cleanup via `atexit`**: a small inline function that calls `app.shutdown("atexit")`. This is belt-and-suspenders for `KeyboardInterrupt` and unexpected exits. Order matters: register this AFTER `release` is registered, so the cleanup chain on exit is: app.shutdown → release.
8. **Run: `app.run()`** — blocking. When it returns, the event loop is already exited cleanly by `App.shutdown`.
9. **Normal return** — atexit handlers fire; process exits 0.

## Imports

Add to the top of `__main__.py`:

```python
import atexit
import logging
import sys

from ibidem.magnus_spiller.app import App
from ibidem.magnus_spiller.config import ConfigError, load_config
from ibidem.magnus_spiller.logging_setup import setup_logging
from ibidem.magnus_spiller.screensaver import (
    Watcher,
    XscreensaverMissingError,
    ensure_xscreensaver_available,
)
from ibidem.magnus_spiller.singleinstance import (
    AlreadyRunningError,
    acquire,
    release,
)
```

## Exit codes

| Code | Reason |
|------|--------|
| 0    | Normal exit (button / Esc / [x] / lock-detected) |
| 1    | (Reserved — uncaught exception, Python default) |
| 2    | xscreensaver-command not found |
| 3    | Another instance already running |
| 4    | Config error |

Don't catch `KeyboardInterrupt` — let it propagate; the atexit handlers will still run.

## Logging

- INFO at the top: `"magnus-spiller starting"` (already present, keep it).
- INFO after each successful preflight stage (single line each):
  - `"xscreensaver-command available"`
  - `"single-instance lock acquired"`
  - `"config loaded: %d banned rules", len(config.banned)`
  - `"watcher started"` is already logged by `Watcher.start()`; don't double-log.
- The existing `print("Hello from magnus-spiller!")` line is removed.

## Non-goals / Later

- No CLI argument parsing (no `argparse`). `MAGNUS_SPILLER_LOG` env var is the only knob.
- No `--config` flag, no `--dry-run`, no `--version`.
- No reload-on-SIGHUP.
- No subcommands.
- No tests — this is straight glue and would just mock-test the same control flow.

## Caveats

- `release()` is idempotent and never raises (per task 006), so registering it via `atexit` is safe even if `acquire()` itself isn't the last thing to succeed.
- `App.shutdown` is idempotent, so registering it via `atexit` is safe even when `app.run()` returns normally (its own `shutdown` ran first).
- The `atexit.register(release)` MUST be inside the `acquire()` success branch — don't register it before `acquire()` succeeds, or you'll wipe a PID file you don't own.
