Magnus Spiller
==============

Magnus Spiller is a mini application that helps my son "prepare" my laptop for his gaming sessions.

## What it does

- Kills banned processes (work VPN, mail, chat, coding tools, etc.) when a gaming session starts.
- Inhibits xscreensaver while the session is active.
- Detects xscreensaver lock and shuts down cleanly.

## Requirements

- Linux with X11
- `xscreensaver` running (provides `xscreensaver-command`)
- Python >= 3.14
- `uv` (recommended for install)

## Install

From a checkout:

    uv sync
    uv run magnus-spiller

Or via `python -m ibidem.magnus_spiller`.

Optional -- install as a user-wide command:

    uv tool install .

After that `magnus-spiller` is on PATH.

## Configure banned processes

On first run the app creates `~/.config/magnus-spiller/config.toml` with `banned = []` and commented examples. Edit it to add entries:

```toml
[[banned]]
name = "slack"

[[banned]]
name = "thunderbird"

[[banned]]
name = "electron"
cmdline_contains = "teams-for-linux"
```

`name` is a case-sensitive exact match on process name. `cmdline_contains` is an optional substring match on the full command line. When both are set, both must match.

## Desktop integration

Run `mise run install-desktop` after install to add a launcher entry.

## Logs

Rotating log file: `~/.cache/magnus-spiller/magnus-spiller.log`. Set `MAGNUS_SPILLER_LOG=debug` for verbose output.

## Quit / End session

- Press the on-screen button
- Press Esc
- Close the window (`[x]`)
- xscreensaver activates (lock or blank) -- app detects LOCK and shuts down

## Limitations

- X11 + xscreensaver only; no Wayland
- No GNOME/KDE lock-screen integration
- Sends SIGTERM only (no SIGKILL escalation)

## Development

    mise run ci

Runs tests, format check, and lint.

## AI tools

This application has been made with the help of AI.
