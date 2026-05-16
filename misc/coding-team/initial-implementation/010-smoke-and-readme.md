# 010 — Smoke checklist + README update

## Context

Final task. All code shipped. This task produces:
1. A short manual smoke-test checklist the user runs once on their actual machine.
2. An updated `README.md` reflecting actual usage (install, run, config, install-desktop).

There is no code to write — only a doc update and a checklist file.

## Scope

Touches:
- `README.md` — replace contents with a usage-focused doc.
- `misc/coding-team/initial-implementation/010-smoke-checklist.md` — new file containing the manual checklist (separate from this brief).

Do NOT touch `pyproject.toml`, source code, or tests.

## README content

Replace the existing README with the structure below. Keep it concise; no marketing fluff. Use the existing intent paragraphs (the "what is this" part is already good) and add concrete usage.

Required sections, in order:

1. **Title + one-line tagline** (keep existing).
2. **What it does** — short bullets, ported from the existing description.
3. **Requirements** — explicit:
   - Linux with X11
   - `xscreensaver` running (provides `xscreensaver-command`)
   - Python ≥ 3.14
   - `uv` (recommended for install)
4. **Install** — two paths:
   - From a checkout: `uv sync` then run via `uv run magnus-spiller` or `python -m ibidem.magnus_spiller`.
   - Optional: `uv tool install .` for a user-wide `magnus-spiller` script on PATH.
5. **Configure banned processes** — explain that the config is auto-created at `~/.config/magnus-spiller/config.toml` on first run, and how to add entries. Include a short, copy-pasteable example:

   ```toml
   [[banned]]
   name = "slack"

   [[banned]]
   name = "thunderbird"

   [[banned]]
   name = "electron"
   cmdline_contains = "teams-for-linux"
   ```

   Mention: case-sensitive exact match on process name, optional substring on full cmdline, both must match.

6. **Desktop integration** — one line: run `mise run install-desktop` after install to add a launcher.
7. **Logs** — log file at `~/.cache/magnus-spiller/magnus-spiller.log` (rotating). `MAGNUS_SPILLER_LOG=debug` for verbose.
8. **Quit / End session** — the four exit paths: button, Esc, window `[x]`, xscreensaver lock/blank.
9. **Limitations** — short list: X11 + xscreensaver only; no Wayland; no GNOME/KDE lock screen support; SIGTERM only (no SIGKILL escalation).
10. **Development** — one-liner: `mise run ci` (test + fmt-check + lint).
11. **AI tools** — keep the existing one-liner ("This application has been made with the help of AI.").

Keep the whole document under ~80 lines. No emojis. Norwegian only inside the app UI; README is English.

## Smoke checklist content

Write a file at `misc/coding-team/initial-implementation/010-smoke-checklist.md` containing a checklist the user can manually walk through on their actual X11+xscreensaver machine. The architect / user runs this; the developer agent just writes the checklist file.

Use a simple GFM checkbox list. Each item should be a single action + expected outcome. Group into sections:

### Preflight
- [ ] `which xscreensaver-command` returns a path.
- [ ] `xscreensaver` is running (`pgrep xscreensaver`).
- [ ] `uv sync` completes cleanly.

### First launch (no config yet)
- [ ] Run `uv run magnus-spiller`. Window appears, 800×600, title "Magnus Spiller", deep-purple background, big "Avslutt spilløkt" button.
- [ ] `~/.config/magnus-spiller/config.toml` was created with `banned = []` and commented examples.
- [ ] Status line reads "Alt klart!" in green.
- [ ] Timer increments every second.
- [ ] Log file appears at `~/.cache/magnus-spiller/magnus-spiller.log` with startup lines.
- [ ] Close via the button — window closes, process exits 0, PID file is gone.

### With a banned process configured
- [ ] Add a `[[banned]]` entry for something safe to kill (e.g. `xeyes` or a throwaway `sleep 9999` wrapped in a renamed binary, or your real target).
- [ ] Launch that banned process, then launch the app.
- [ ] Within ~2 seconds the banned process is killed.
- [ ] Status line shows "Lukker: <name>" in orange while the process is being killed.
- [ ] Log records the termination at INFO with pid + cmdline.
- [ ] Status returns to "Alt klart!" once nothing matches.

### Screensaver
- [ ] With the app running, leave the laptop idle past xscreensaver's idle timeout. The screen should NOT blank/lock.
- [ ] While the app is running, manually lock via `xscreensaver-command -lock`. The app should detect the LOCK event and shut down cleanly (log: "shutting down: lock_detected").

### Single-instance
- [ ] With one instance running, launch a second `uv run magnus-spiller`. Second instance exits with code 3 and logs `"another instance is running (pid=...)"`. First instance unaffected.

### Esc and window-close
- [ ] Launch, press Esc. Window closes cleanly, log shows "shutting down: esc".
- [ ] Launch, click `[x]`. Window closes cleanly, log shows "shutting down: window_closed".

### Stale PID handling
- [ ] Forcibly kill the app with `kill -9 $(cat ~/.cache/magnus-spiller/magnus-spiller.pid)` so the PID file is left behind. Relaunch — should succeed and log `"stale pid file"`.

### Missing xscreensaver
- [ ] Temporarily move `xscreensaver-command` off PATH (e.g. `PATH= uv run magnus-spiller`). App exits with code 2 and logs `"xscreensaver-command not found on PATH; aborting"`.

### Desktop integration
- [ ] `mise run install-desktop` succeeds.
- [ ] The launcher entry shows up in your application menu and runs the app.

That's the checklist. The user runs it on their box; this brief just ensures the file exists.

## Non-goals / Later

- No automated end-to-end tests.
- No screenshots in the README.
- No `man` page, no website, no AUR/PKGBUILD, no Flatpak.
- No CHANGELOG / release notes.

## Caveats

- The README replaces the existing one; the old "## Design" section can be dropped (it's now redundant with the actual code).
- The smoke checklist is informational, not enforceable. It's there so the user can systematically check everything works on first install.
- After this task, `git status` should be clean. `mise run ci` must still pass (it should — no source changes).
