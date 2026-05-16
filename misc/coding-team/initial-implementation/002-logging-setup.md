# Task 002 — Logging setup

## Context
The project skeleton is in place (task 001). `logging_setup.py` exists as a stub. This task implements it. Everything downstream (config, procs, screensaver, app) will call `logging.getLogger(__name__)` and rely on this module having been initialized once at startup.

## Objective
Provide a single function that initializes stdlib `logging` with a stderr handler and a rotating file handler. Idempotent — calling it twice does not duplicate handlers.

## Scope
- In `ibidem/magnus_spiller/logging_setup.py`, implement:
  - A single public function `setup_logging() -> None` (no args).
  - Reads env var `MAGNUS_SPILLER_LOG` (case-insensitive). If equals `debug`, root logger level is `DEBUG`; otherwise `INFO`.
  - Adds two handlers to the root logger:
    1. `StreamHandler` writing to `sys.stderr`.
    2. `RotatingFileHandler` writing to `~/.cache/magnus-spiller/magnus-spiller.log`, `maxBytes=1_048_576` (1 MB), `backupCount=3`, encoding `utf-8`.
  - Creates the parent directory `~/.cache/magnus-spiller/` if it doesn't exist (`Path.mkdir(parents=True, exist_ok=True)`).
  - Uses a shared formatter: `"%(asctime)s %(levelname)-7s %(name)s: %(message)s"`, default time format.
  - Idempotent: if called twice, does not add handlers a second time. Implement by checking a module-level `_initialized` flag.
- Wire it into `ibidem/magnus_spiller/__main__.py`:
  - `main()` calls `setup_logging()` as its first action.
  - Log a single INFO line `"magnus-spiller starting"` right after.
  - Leave the existing `print(...)` stub in place for now (later tasks replace it); the print is fine alongside the log line.
- Add a test `tests/test_logging_setup.py`:
  - Test that calling `setup_logging()` twice results in only two handlers on the root logger (not four). Reset the root logger handlers in a fixture before each test, and reset the module's `_initialized` flag between calls so the test is hermetic.
  - Test that `MAGNUS_SPILLER_LOG=debug` (set via `monkeypatch.setenv`) yields root level `DEBUG`; absence or other values yield `INFO`.
  - Do NOT test that files are actually written — that's filesystem coupling we don't need.

## Non-goals / Later
- No per-logger configuration. We set the root logger; modules use `getLogger(__name__)` and inherit.
- No log filtering of noisy third-party loggers (pyglet, etc.) — revisit if it becomes a problem.
- No structured/JSON logging.
- No log rotation on signal, no syslog, no journald.

## Constraints / Caveats
- Use `pathlib.Path.home()` / `Path("~").expanduser()` — don't hardcode `/home/...`.
- The function must not raise on a missing log directory; create it.
- If the rotating file handler fails to open (e.g. disk full, permission denied), the function should log a warning via the stderr handler and continue with stderr-only logging rather than crashing the app. (`StreamHandler` is added first; wrap the `RotatingFileHandler` construction in `try/except OSError` and log via the already-attached stderr handler.)
- Don't suppress propagation; we're configuring the root logger directly.

## Commit
Suggested subject: `feat: add logging setup with stderr and rotating file handlers`.
