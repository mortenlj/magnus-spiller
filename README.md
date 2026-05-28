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

On first run the app creates a default `config.toml` with `banned = []` and commented examples. Edit it to add entries.

Paths follow platform conventions (XDG on Linux). The default locations are:

- Config: `~/.config/magnus-spiller/config.toml`
- Log: `~/.local/state/magnus-spiller/log/magnus-spiller.log`
- PID: `$XDG_RUNTIME_DIR/magnus-spiller/magnus-spiller.pid` (typically `/run/user/<uid>/...`)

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

## Configure audio output

Optionally set the audio output sink at startup:

```toml
audio_output = "HDMI"
```

The value is a case-insensitive substring match against the sink description (e.g. ``"HDMI"`` matches ``"HDA Intel PCH HDMI Stereo"``). 
Requires ``pactl`` (PipeWire or PulseAudio) on PATH. 
The sink is set as default and unmuted. 
Failures are logged as warnings — the app always continues.

## Desktop integration

To get a launcher entry in your application menu:

1. Install the binary user-wide so the desktop session can find it:

       uv tool install .

   This places `magnus-spiller` in `~/.local/bin/`, which is on most login PATHs.

2. Install the `.desktop` file and icon:

       mise run install-desktop

If the entry doesn't appear, check that `~/.local/bin/` is on your login PATH and that `which magnus-spiller` returns a path.

## Logs

Rotating log file at the platform log directory (Linux: `~/.local/state/magnus-spiller/log/magnus-spiller.log`). Set `MAGNUS_SPILLER_LOG=debug` for verbose output.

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
