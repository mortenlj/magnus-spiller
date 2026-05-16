# 007 — App + window

## Context

Sixth and largest task. Everything previous modules expose now gets wired into a runnable pyglet window. The entry-point in `__main__.py` is wired in task 008; this task builds `app.py` as a self-contained `App` class that the entry-point will instantiate and `.run()`.

Previous modules to use directly:
- `config.Config` and `config.BannedRule` — passed in via `App.__init__`.
- `procs.kill_banned(rules) -> list[Killed]` — call on the kill cycle.
- `screensaver.deactivate()` — call on the deactivate cycle.
- `screensaver.Watcher` and `screensaver.Event` — poll `watcher.events` queue each tick.

Do NOT call `ensure_xscreensaver_available()` or `singleinstance.acquire()` here. Those are the entry-point's job.

## Objective

A pyglet `App` class that:
- Opens an 800×600 fixed-size, non-resizable, not-fullscreen, not-always-on-top window titled `Magnus Spiller`.
- Renders a custom-drawn "game-y" UI showing title, session timer, status line, and a big button.
- Runs three periodic cycles: kill (2 s), screensaver deactivate (30 s), timer-UI update (1 s).
- Polls the `Watcher.events` queue every tick and shuts down on `LOCK` or `BLANK`.
- Has an idempotent `shutdown(reason: str)` that stops all cycles, stops the watcher, closes the window, and exits the pyglet event loop. Called from button click, `Esc`, window-close `[x]`, lock-detected event, or external caller.

## Scope

Touches:
- `ibidem/magnus_spiller/app.py` — full implementation, replace stub.
- `tests/test_app.py` — new file, only test idempotence of `shutdown(reason)`.

## API

```python
class App:
    def __init__(self, config: Config, watcher: Watcher) -> None: ...
    def run(self) -> None: ...                # blocking; returns when event loop exits
    def shutdown(self, reason: str) -> None: ...  # idempotent
```

The caller wires `Watcher.start()` before `App.run()` and `Watcher.stop()` is *not* the caller's responsibility once the App owns it — `shutdown()` stops the watcher.

## Implementation details

### Window
- `pyglet.window.Window(width=800, height=600, caption="Magnus Spiller", resizable=False)`.
- Background colour: a deep-purple-ish hex (e.g. `(20, 14, 38, 255)` in 0–255 RGBA, or whatever pyglet uses) — picked once, hardcoded, no theming.
- Decorations: default (so `[x]` works).
- Centred on screen: pyglet's default is fine; don't add code.

### Layout (custom-drawn, no widget library)
Coordinates in pyglet are bottom-left origin. Use simple absolute positions for an 800×600 surface:

- **Title "Magnus Spiller"** — top-centered, `y ≈ 520`, large font (e.g. 48 pt), bold, light colour.
- **Session timer** `HH:MM:SS` — centered just below title, `y ≈ 440`, medium font (32 pt), monospace if easy.
- **Status line** — centered around `y ≈ 320`, small-medium font (20 pt). Two states:
  - All clear: `"Alt klart!"` (green-ish colour, e.g. `(120, 230, 120, 255)`).
  - Killing one or more: `"Lukker: <comma-joined names, truncated to 60 chars total>"` (orange-ish, e.g. `(245, 180, 80, 255)`).
- **Big button** — centered around `y ≈ 100`, a filled rectangle 500×100 px with label `"Avslutt spilløkt"` centered inside. Visual states: normal, hover (slightly brighter), pressed (slightly darker). Click anywhere inside the rect triggers `shutdown("button")`.

Use `pyglet.text.Label` for text and `pyglet.shapes.Rectangle` (or `BorderedRectangle`) for the button. Don't pull in a third-party widget library.

### State
The `App` instance holds:
- `self.config: Config` — read-only, used to feed `kill_banned`.
- `self.watcher: Watcher` — owned for lifecycle (stopped in `shutdown`).
- `self.window: pyglet.window.Window`.
- `self.started_at: float` — set in `__init__` to `time.monotonic()`.
- `self.status_text: str` and `self.status_colour: tuple[int,int,int,int]` — updated by kill cycle.
- `self.button_hover: bool`, `self.button_pressed: bool` — for visual feedback.
- `self._shutting_down: bool` — idempotence flag.

### Cycles
Use `pyglet.clock.schedule_interval(callback, seconds)` for:
- `_kill_cycle(dt)` every **2.0** s — calls `procs.kill_banned(self.config.banned)`. If returned list is non-empty, update `status_text` to `"Lukker: <names...>"` and `status_colour` to orange; otherwise reset to `"Alt klart!"` / green. Names are the `Killed.name` field.
- `_deactivate_cycle(dt)` every **30.0** s — calls `screensaver.deactivate()`.
- `_timer_cycle(dt)` every **1.0** s — recomputes the timer label from `time.monotonic() - self.started_at`.
- `_poll_events(dt)` every **0.1** s — drains `self.watcher.events` via `get_nowait()` until empty. If any drained event is `Event.LOCK` or `Event.BLANK`, schedule shutdown via `pyglet.clock.schedule_once(lambda dt: self.shutdown("lock_detected"), 0)` (so we don't recursively shutdown from inside the polling tick).

Run a one-off `_kill_cycle(0)` immediately after schedule setup so the first cycle isn't 2 s late.

### Event handlers
Register via decorators on `self.window`:
- `@window.event def on_draw():` — clears window, draws background colour (just a screen-sized rectangle if needed), title label, timer label, status label, button rect + button label.
- `@window.event def on_mouse_motion(x, y, dx, dy):` — update `button_hover`.
- `@window.event def on_mouse_press(x, y, button, modifiers):` — if inside button rect: set `button_pressed = True`.
- `@window.event def on_mouse_release(x, y, button, modifiers):` — if `button_pressed` and inside button rect: call `self.shutdown("button")`. Always clear `button_pressed`.
- `@window.event def on_key_press(symbol, modifiers):` — if `symbol == pyglet.window.key.ESCAPE`: `self.shutdown("esc")`.
- `@window.event def on_close():` — `self.shutdown("window_closed")`. Return `True` only after the shutdown has run.

### Shutdown
`shutdown(reason)` must:
1. If `self._shutting_down`: log DEBUG `"shutdown(%s) ignored, already shutting down"` and return.
2. Set `self._shutting_down = True`.
3. Log INFO `f"shutting down: {reason}"`.
4. Unschedule all cycles: `pyglet.clock.unschedule(self._kill_cycle)`, etc. Don't crash if not scheduled.
5. Call `self.watcher.stop()` — let it handle its own idempotence.
6. Close the window: `self.window.close()`.
7. Stop pyglet's event loop: `pyglet.app.exit()`.

No threading lock needed — pyglet event handlers and `clock` callbacks all fire on the main thread.

### Logging
- INFO at start of `run()` and inside `shutdown()`.
- DEBUG when status changes between "Alt klart!" and "Lukker: ...".
- Don't log every kill cycle (`procs.kill_banned` already logs terminations at INFO).

## Tests

`tests/test_app.py` — exactly one test:

1. `test_shutdown_is_idempotent` — construct an `App` with a minimal stub `Watcher` (no need to run pyglet's event loop; just instantiate with a `Config(banned=())` and a real `Watcher()` that has never been started). Call `app.shutdown("first")`, then `app.shutdown("second")`. Assert `app._shutting_down is True` and that `watcher.stop()` was effectively called only once (you can monkey-patch `watcher.stop` to a counter, or assert `watcher._proc is None` both times). Don't call `app.run()`.

That's it — no rendering tests, no event-loop tests, no mocking pyglet.

## Non-goals / Later

- No tray icon, no minimize/maximize logic, no fullscreen toggle.
- No graceful pause/resume of cycles.
- No fade-in/out, no animations beyond simple hover/press colour change.
- No theming, no config-driven colours or fonts.
- No internationalisation framework — strings are inline Norwegian literals.
- No accessibility (screen reader, keyboard nav beyond Esc).
- No tests for the pyglet event loop, drawing, or watcher subprocess interaction.

## Constraints / Caveats

- **Python 3.14 features OK**, but `pyglet` is the only GUI dep. Don't add new deps.
- Pyglet's `clock.schedule_interval` callback signature is `(dt: float)` — match it.
- `Watcher.events.get_nowait()` raises `queue.Empty` — catch it to terminate the drain loop.
- Constructing an `App` must NOT start the pyglet event loop. `__init__` only wires state and registers handlers; `run()` calls `pyglet.app.run()`.
- The test must run cleanly without a display (CI may not have X). If `pyglet.window.Window(...)` requires a display and fails in CI, gate the `App` construction-and-shutdown test with a pyglet-availability check (e.g. wrap window creation in `try` and `pytest.skip` on failure). Don't pull in xvfb.
- Don't import pyglet at module top level if that would break headless test environments — but per pyglet docs, importing is fine; only `Window()` requires a display. So top-level import is OK; only construction needs guarding in the test.
