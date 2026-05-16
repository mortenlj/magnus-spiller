# Task 004 — Banned-process module

## Context

Config is in place (task 003). Now we implement the matcher + killer that runs each cycle. Uses `psutil` (already a dep). The pure matcher must be testable without `psutil`.

## Objective

Implement `ibidem/magnus_spiller/procs.py` with:

- A pure matcher function (testable in isolation).
- An impure cycle function that enumerates running processes and SIGTERMs anything matching.

## Scope

Files touched:

- `ibidem/magnus_spiller/procs.py` (implement)
- `tests/test_procs.py` (new)

### Public API

```python
from ibidem.magnus_spiller.config import BannedRule

@dataclass(frozen=True)
class Killed:
    pid: int
    name: str
    cmdline: str  # joined with spaces, possibly truncated to a reasonable length for logs

def matches(rule: BannedRule, name: str, cmdline: str) -> bool:
    """Pure matcher.
    Returns True iff:
      - name equals rule.name (case-sensitive, exact), AND
      - rule.cmdline_contains is None OR (rule.cmdline_contains as a substring is in cmdline).
    """

def kill_banned(rules: Iterable[BannedRule]) -> list[Killed]:
    """Iterate all running processes; for each that matches any rule, send SIGTERM.
    Returns the list of processes that were sent SIGTERM this cycle (one Killed per process).
    Skips: the current process and its parents (defensive: don't terminate ourselves).
    Handles psutil.NoSuchProcess / AccessDenied / ZombieProcess gracefully (log DEBUG, continue).
    Logs each SIGTERM at INFO: 'terminated <name> pid=<pid> cmdline=<cmdline>'.
    Never raises on individual process errors; only propagates programming errors.
    """
```

### Implementation notes

- Use `psutil.process_iter(['pid', 'name', 'cmdline'])` so attribute access is cheap and pre-fetched.
- `name` for matching: use `proc.info['name']` (this is `comm` on Linux; basename of executable). Do not strip extensions.
- `cmdline` for matching: `" ".join(proc.info['cmdline'] or [])`. If `cmdline` is empty (kernel threads etc.), pass `""` to the matcher.
- "Skip current process and its parents": compute `own = {os.getpid()} | set(p.pid for p in psutil.Process().parents())` once at function entry. Skip any pid in `own`.
- SIGTERM via `proc.terminate()`. Wrap each terminate call in `try/except (psutil.NoSuchProcess, psutil.AccessDenied)`. On `AccessDenied`, log WARNING (the user might care: "can't kill X"). On `NoSuchProcess`, log DEBUG (race, expected).
- Truncate cmdline in `Killed.cmdline` and the log message to 200 chars (append `…` if truncated).
- Match against ANY rule (first-match-wins is fine; once matched, send SIGTERM, record `Killed`, move to next process).

### Tests (`tests/test_procs.py`)

Cover only `matches()` (pure). No mocking of psutil.

1. Exact name match, no `cmdline_contains` → True
2. Name mismatch → False (regardless of cmdline)
3. Name match + `cmdline_contains` substring present → True
4. Name match + `cmdline_contains` substring absent → False
5. Name match + `cmdline_contains` is empty string `""` → True (empty string is substring of everything)
6. Case sensitivity: `"Slack"` vs `"slack"` → False (case-sensitive by design)
7. `cmdline_contains` matches when `name` is also part of an Electron-style cmdline (e.g. `name="electron"`, `cmdline_contains="teams"`, given `cmdline="electron --app=teams-for-linux"`) → True

## Caveats

- Do not test `kill_banned()` end-to-end. That's deferred to manual smoke testing in task 010. Mocking psutil here would mostly verify the mock.
- The "skip own process + parents" set is computed once per call. That's fine — a cycle is short-lived.
- Do not retry, escalate to SIGKILL, or wait for termination. Just SIGTERM and return.
- Do not log per-cycle "no banned procs found" noise — only log when something is actually terminated, or on errors.

## Non-goals / Later

- No SIGKILL escalation.
- No regex matching.
- No path matching.
- No async / concurrency inside the cycle (it's fast enough; pyglet clock drives it).

## Verification

`mise run ci` must pass.
