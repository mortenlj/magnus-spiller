# 012 — Document `uv tool install` as desktop-launcher prerequisite

## Context

Smoke testing surfaced: after `mise run install-desktop`, the `.desktop` entry did not appear in the application launcher. Root cause: `.desktop` files launch with the login session's PATH, not the user's shell PATH. `uv run magnus-spiller` works in a terminal because `uv run` activates the project venv; the desktop launcher has no such mechanism. With `magnus-spiller` not on PATH, most desktop environments silently filter the broken entry out.

Resolution: the user must install the binary user-wide first via `uv tool install .`, which places `magnus-spiller` in `~/.local/bin/` (on most login PATHs by default). No code change is needed.

## Objective

Update docs so a fresh user doesn't hit the same dead end.

## Scope

Touches:
- `README.md` — clarify the Desktop integration section.
- `misc/coding-team/initial-implementation/010-smoke-checklist.md` — add the precondition to the desktop integration step.

No code, tests, or `.desktop` file changes.

## Required edits

### README — Desktop integration section

Replace the current one-line section with something like:

```
## Desktop integration

To get a launcher entry in your application menu:

1. Install the binary user-wide so the desktop session can find it:

       uv tool install .

   This places `magnus-spiller` in `~/.local/bin/`, which is on most login PATHs.

2. Install the `.desktop` file and icon:

       mise run install-desktop

If the entry doesn't appear, check that `~/.local/bin/` is on your login PATH and that `which magnus-spiller` returns a path.
```

Keep the rest of the README unchanged. Don't add new sections.

### Smoke checklist — Desktop integration section

Replace the existing "Desktop integration" bullets with:

```
### Desktop integration
- [ ] `uv tool install .` succeeds; `which magnus-spiller` returns a path on PATH.
- [ ] `mise run install-desktop` succeeds.
- [ ] The launcher entry shows up in your application menu and runs the app.
```

## Non-goals

- No template substitution into the `.desktop` file.
- No automatic detection of installed-vs-not in the `mise install-desktop` task.
- No alternative `Exec=` line.

## Caveats

- `~/.local/bin/` being on PATH at login time is distro/session dependent. On most modern systemd-based distros it is. If a user reports it isn't, the README's troubleshooting line ("If the entry doesn't appear...") is enough — we don't need to enumerate fixes per distro.
- `mise run ci` must still pass (no code touched, but verify anyway).
