# 010 — Smoke checklist

Manual walk-through. Run on an actual X11 + xscreensaver machine.

---

### Preflight

- [ ] `which xscreensaver-command` returns a path.
- [ ] `xscreensaver` is running (`pgrep xscreensaver`).
- [ ] `uv sync` completes cleanly.

### First launch (no config yet)

- [ ] Run `uv run magnus-spiller`. Window appears, 800x600, title "Magnus
  Spiller", deep-purple background, big "Avslutt spilløkt" button.
- [ ] `~/.config/magnus-spiller/config.toml` was created with `banned = []` and
  commented examples.
- [ ] Status line reads "Alt klart!" in green.
- [ ] Timer increments every second.
- [ ] Log file appears at `~/.cache/magnus-spiller/magnus-spiller.log` with
  startup lines.
- [ ] Close via the button -- window closes, process exits 0, PID file is gone.

### With a banned process configured

- [ ] Add a `[[banned]]` entry for something safe to kill (e.g. `xeyes` or a
  throwaway `sleep 9999` wrapped in a renamed binary, or your real target).
- [ ] Launch that banned process, then launch the app.
- [ ] Within ~2 seconds the banned process is killed.
- [ ] Status line shows "Lukker: <name>" in orange while the process is being
  killed.
- [ ] Log records the termination at INFO with pid + cmdline.
- [ ] Status returns to "Alt klart!" once nothing matches.

### Screensaver

- [ ] With the app running, leave the laptop idle past xscreensaver's idle
  timeout. The screen should NOT blank/lock.
- [ ] While the app is running, manually lock via
  `xscreensaver-command -lock`. The app should detect the LOCK event and shut
  down cleanly (log: "shutting down: lock_detected").

### Single-instance

- [ ] With one instance running, launch a second `uv run magnus-spiller`.
  Second instance exits with code 3 and logs "another instance is running
  (pid=...)". First instance unaffected.

### Esc and window-close

- [ ] Launch, press Esc. Window closes cleanly, log shows "shutting down:
  esc".
- [ ] Launch, click `[x]`. Window closes cleanly, log shows "shutting down:
  window_closed".

### Stale PID handling

- [ ] Forcibly kill the app with `kill -9 $(cat
  ~/.cache/magnus-spiller/magnus-spiller.pid)` so the PID file is left behind.
  Relaunch -- should succeed and log "stale pid file".

### Missing xscreensaver

- [ ] Temporarily move `xscreensaver-command` off PATH (e.g. `PATH= uv run
  magnus-spiller`). App exits with code 2 and logs "xscreensaver-command not
  found on PATH; aborting".

### Desktop integration
- [ ] `uv tool install .` succeeds; `which magnus-spiller` returns a path on PATH.
- [ ] `mise run install-desktop` succeeds.
- [ ] The launcher entry shows up in your application menu and runs the app.
