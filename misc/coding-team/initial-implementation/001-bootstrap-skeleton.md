# Task 001 — Bootstrap project skeleton

## Context
Repo currently has a near-empty `ibidem/magnus_spiller/__main__.py` and no dependencies. We're starting a pyglet-based X11/xscreensaver helper. This task lays the structural foundation everything else fills in. No behavior yet.

Stack: Python 3.14, uv, mise. Package path is `ibidem.magnus_spiller` (note the `ibidem` namespace).

## Objective
Establish the package file layout, dependencies, and entry point so the project imports cleanly and `magnus-spiller` is runnable as a no-op stub.

## Scope
- `pyproject.toml`:
  - Add runtime deps: `pyglet`, `psutil`.
  - Add dev dep group with `pytest`.
  - Add `[project.scripts]` entry: `magnus-spiller = "ibidem.magnus_spiller.__main__:main"`.
  - Ensure package discovery includes `ibidem.magnus_spiller` and the `data/` directory as package data.
- Create empty (or minimal-stub) module files under `ibidem/magnus_spiller/`:
  - `app.py`
  - `config.py`
  - `procs.py`
  - `screensaver.py`
  - `singleinstance.py`
  - `logging_setup.py`
- Create `ibidem/magnus_spiller/data/` directory (placeholder `.gitkeep` is fine; actual `.desktop`/icon land in task 009).
- `__main__.py`: keep `main()` as the entry point. For this task it can still just print a stub line — but it must be importable and callable via both `python -m ibidem.magnus_spiller` and the new `magnus-spiller` script entry after `uv sync`.
- Create `tests/` directory with an `__init__.py` (or leave empty, whichever fits pytest discovery) and a trivial `test_smoke.py` that asserts `from ibidem.magnus_spiller import app, config, procs, screensaver, singleinstance, logging_setup` succeeds. This guards the layout.
- Run `uv sync` so `uv.lock` is updated and committed.

## Non-goals / Later
- No logging setup yet (task 002).
- No config loading, no process killing, no screensaver code, no pyglet window — these are stubs only.
- No `.desktop` file or icon yet (task 009).
- No README changes (task 010).

## Constraints / Caveats
- The stub modules must import without side effects (no top-level `pyglet` window creation, no subprocess calls). Import-time work is forbidden across the project; defer to functions/classes.
- Don't introduce any dependency not listed above. In particular, no `tomli` (use stdlib `tomllib`).
- `mise run ci` should pass after this task (test, fmt-check, lint). If lint/fmt complain about empty modules, add a module docstring rather than disabling rules.

## Commit
After reviewers approve: one commit on `main`, Conventional Commits style. Suggested subject: `chore: bootstrap project skeleton and dependencies`.
