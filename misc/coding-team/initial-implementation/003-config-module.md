# Task 003 — Config module

## Context

We need a place for the user to declare which processes are "banned" during a gaming session. Logging is already wired (task 002). Python 3.14 ships `tomllib` (read-only) in stdlib; we do **not** add a TOML write dependency.

## Objective

Implement `ibidem/magnus_spiller/config.py` that:

- Defines the in-memory config types.
- Loads the user's config from `~/.config/magnus-spiller/config.toml`.
- Writes a default config file on first run if missing.

## Scope

Files touched:

- `ibidem/magnus_spiller/config.py` (implement)
- `tests/test_config.py` (new)

### Public API

```python
@dataclass(frozen=True)
class BannedRule:
    name: str                          # required, matched against process name (comm / basename of exe)
    cmdline_contains: str | None = None  # optional substring match against joined cmdline

@dataclass(frozen=True)
class Config:
    banned: tuple[BannedRule, ...]

CONFIG_PATH: Path  # = Path.home() / ".config/magnus-spiller/config.toml"

def load_config() -> Config:
    """Load config from CONFIG_PATH. If missing, write the default file and return its parsed content."""
```

### Behavior

- `load_config()`:
  - If `CONFIG_PATH` does not exist: ensure parent dir exists (`mkdir(parents=True, exist_ok=True)`), write the default template (see below), log INFO `"wrote default config to <path>"`, then continue to parse it.
  - Read file as bytes, parse with `tomllib.loads(...)` (or `tomllib.load(open(..., "rb"))`).
  - Expect a top-level key `banned` that is a list of tables. Each table requires `name` (str). Optional `cmdline_contains` (str).
  - Unknown keys in a `[[banned]]` table: ignore silently (forward-compat).
  - Missing `banned` key: treat as empty list (do not crash).
  - On `tomllib.TOMLDecodeError` or schema violation (e.g. `name` missing/not str, `cmdline_contains` not str): raise `ConfigError` (define it in the module, inherits `Exception`) with a clear message including the path and the offending entry/reason. Do **not** fall back to defaults — surfacing the error is more useful.
  - Return a `Config` with `banned` as a tuple of `BannedRule`.

### Default config template

Use a manually-written string constant. Include a commented example so the user can fill it in. Example contents (keep it short, Norwegian comments are fine since the rest of the UI is Norwegian — but English here is also fine; pick one and be consistent):

```toml
# Magnus Spiller configuration
#
# Add entries to `banned` to declare processes that should be terminated
# while the gaming session is active. Each entry needs a `name` (matched
# against the process name) and may include an optional `cmdline_contains`
# substring for disambiguating Electron-style apps that share an executable.
#
# Examples:
#
# [[banned]]
# name = "slack"
#
# [[banned]]
# name = "electron"
# cmdline_contains = "teams-for-linux"

banned = []
```

The file must be valid TOML as-is (so `tomllib` can re-parse it). The commented examples must remain commented; `banned = []` is the only active value.

### Tests (`tests/test_config.py`)

Use a `tmp_path` fixture plus monkeypatch of `config.CONFIG_PATH` (or accept a path argument internally if you prefer — see Caveats). Cover:

1. **Default-write on missing**: `CONFIG_PATH` does not exist → `load_config()` creates it, returns `Config(banned=())`, and the file is valid TOML.
2. **Parse existing valid file** with two `[[banned]]` entries (one with only `name`, one with `name` + `cmdline_contains`) → returns a `Config` with two correctly-populated `BannedRule`s.
3. **Missing `banned` key** in an otherwise-valid TOML file → returns `Config(banned=())`.
4. **Invalid TOML** → raises `ConfigError`.
5. **Schema violation** (e.g. `[[banned]]` entry where `name` is an int) → raises `ConfigError`.

## Caveats

- **Patching `CONFIG_PATH`**: prefer making `load_config()` take an optional `path: Path | None = None` parameter that defaults to `CONFIG_PATH`. This keeps tests trivial without monkeypatching module globals. The default-write path uses the supplied path's parent.
- Do **not** add a TOML writer dependency. The default template is a hardcoded string.
- Do **not** validate that `name` is non-empty or that `cmdline_contains` is non-empty — defer that policy to the matcher in task 004 if needed. Only validate types.
- Do **not** log anything except the one-time "wrote default config" INFO line. The matcher will log per-kill in task 004.

## Non-goals / Later

- No JSON/YAML alternate formats.
- No environment-variable overrides.
- No schema migration.
- No watch/reload — config is read once at startup.
- No GUI editor.

## Verification

`mise run ci` should pass.
