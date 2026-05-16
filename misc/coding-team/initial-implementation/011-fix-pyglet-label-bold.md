# 011 — Fix pyglet Label bold kwarg

## Context

Smoke test on the user's actual machine surfaced a crash at app startup:

```
TypeError: Label.__init__() got an unexpected keyword argument 'bold'
```

`pyglet.text.Label` in pyglet 2.1 (installed: 2.1.14) does not take a `bold` kwarg. The corresponding parameter is `weight: str = "normal"`, where boldness is set via `weight="bold"` (see pyglet `Weight` enum).

The brief for task 007 implicitly assumed pyglet's older API; this is an honest mismatch between brief and reality.

## Objective

Replace `bold=True` with `weight="bold"` in `app.py`. Confirm app launches successfully on the user's machine after the change.

## Scope

Touches:
- `ibidem/magnus_spiller/app.py` — one-line change at the title label.

No other API mismatches exist (verified: `Rectangle` accepts 3- or 4-tuple colour; all other Labels use only valid kwargs).

## Caveats

- The user verifies the fix manually by running `uv run magnus-spiller`.
- `mise run ci` should still pass (1 test skipped in headless env is expected).
- The font's "bold" weight may render slightly differently from the previous attempt's intended result, but visually it's still a bold title — acceptable for the placeholder UI.
