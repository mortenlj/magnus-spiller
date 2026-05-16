# 009 — Desktop integration

## Context

Ship a `.desktop` launcher file and a placeholder icon under `ibidem/magnus_spiller/data/`, plus a `mise` task that installs them into the user's XDG locations. The package already has `data/` configured as package-data in `pyproject.toml` (task 001).

## Objective

After `mise run install-desktop`, the app appears in the user's application launcher (GNOME Activities, KDE Krunner, rofi, etc.) with an icon and launches via the `magnus-spiller` console script.

## Scope

Creates/touches:
- `ibidem/magnus_spiller/data/magnus-spiller.desktop` — XDG desktop entry file.
- `ibidem/magnus_spiller/data/magnus-spiller.png` — 256×256 placeholder PNG icon.
- `mise.toml` — add a new `install-desktop` task.
- Removes `ibidem/magnus_spiller/data/.gitkeep` (no longer needed once real files exist).

## `.desktop` file content

Write a minimal, spec-compliant XDG Desktop Entry:

```ini
[Desktop Entry]
Type=Application
Name=Magnus Spiller
Comment=Prepare laptop for a gaming session
Exec=magnus-spiller
Icon=magnus-spiller
Terminal=false
Categories=Utility;Game;
StartupNotify=false
```

Notes:
- `Exec=magnus-spiller` relies on the `[project.scripts]` entry point being on PATH. That's the user's responsibility (they install via uv/pipx).
- `Icon=magnus-spiller` references the icon by name; XDG resolves it from `~/.local/share/icons/hicolor/256x256/apps/magnus-spiller.png` after install.
- `Terminal=false` — pyglet window, no terminal needed.
- `Categories=Utility;Game;` — two reasonable categories; the trailing semicolon is required by the spec.

## Placeholder icon

A 256×256 PNG. It needs to be a real, decodable PNG file (not a zero-byte stub or text file), but it does not need to be pretty. Acceptable approaches:

- Generate a solid-coloured square with Python's `PIL`/`Pillow` in a one-off script run from the shell (don't add Pillow as a project dep — invoke it via `uvx pillow` or generate it any other way).
- Or use ImageMagick: `convert -size 256x256 xc:'#140e26' ibidem/magnus_spiller/data/magnus-spiller.png` if available.
- Or use Python stdlib with a hand-written minimal PNG header — fine too.

Pick whatever's easiest. The colour should be the same deep-purple `(20, 14, 38)` as the app's background. Optionally add a single letter "M" in white in the centre using PIL — nice to have, not required. **Document in the brief reply how you generated it** so the user can regenerate later if needed.

## `mise install-desktop` task

Add to `mise.toml`:

```toml
[tasks.install-desktop]
description = "Install .desktop file and icon to XDG user locations"
run = """
set -euo pipefail
DESKTOP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"
mkdir -p "$DESKTOP_DIR" "$ICON_DIR"
cp ibidem/magnus_spiller/data/magnus-spiller.desktop "$DESKTOP_DIR/"
cp ibidem/magnus_spiller/data/magnus-spiller.png "$ICON_DIR/"
echo "Installed .desktop to $DESKTOP_DIR"
echo "Installed icon to $ICON_DIR"
"""
```

Place it after the existing build tasks. Do not include it in the `ci` task chain.

## Non-goals / Later

- No system-wide install (`/usr/share/applications`).
- No uninstall task.
- No icon at multiple resolutions (just 256×256).
- No SVG icon.
- No `update-desktop-database` invocation — modern desktops pick up the file automatically.
- No actual artwork — just a coloured square is fine.
- No tests — pure file shipping + shell glue.

## Caveats

- The `.desktop` file's filename `magnus-spiller.desktop` and the icon's basename `magnus-spiller.png` must match the `Icon=magnus-spiller` field. Don't rename either without updating the other.
- The icon goes in `hicolor/256x256/apps/`, NOT `hicolor/apps/256x256/` (yes, the spec ordering is counter-intuitive).
- Verify the `.png` file passes a basic sanity check before committing: `file ibidem/magnus_spiller/data/magnus-spiller.png` should report `PNG image data, 256 x 256, ...`.
- Run `mise run install-desktop` once to confirm the task works; you can re-run it idempotently (it overwrites). After install, you can verify visually with `ls ~/.local/share/applications/magnus-spiller.desktop` and `ls ~/.local/share/icons/hicolor/256x256/apps/magnus-spiller.png`. (Don't leave the files installed in the user's home as a side effect of the task brief — that's fine for development verification, leave them there, they're harmless.)
- `mise run ci` must still pass after these changes (it shouldn't be affected, but verify).
