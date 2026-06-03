"""Application main window and pyglet app loop."""

import logging
import queue
import time

import pyglet

from ibidem.magnus_spiller.config import Config
from ibidem.magnus_spiller.dryrun import is_dry_run
from ibidem.magnus_spiller import procs
from ibidem.magnus_spiller import screensaver

logger = logging.getLogger(__name__)

# Colour constants (0–255 range for pyglet shapes/labels).
_BG_F = (20 / 255, 14 / 255, 38 / 255, 1.0)  # float for glClearColor
_LIGHT = (220, 220, 240, 255)
_GREEN = (120, 230, 120, 255)
_ORANGE = (245, 180, 80, 255)

_BTN_NORMAL = (80, 55, 130)
_BTN_HOVER = (100, 70, 155)
_BTN_PRESSED = (60, 40, 100)

# Layout constants (absolute positions on 800 × 600 surface, bottom-left origin).
_W, _H = 800, 600
_TITLE_Y = 520
_TIMER_Y = 440
_STATUS_Y = 320
_BTN_CX, _BTN_CY = 400, 100
_BTN_W, _BTN_H = 500, 100
_BTN_X = _BTN_CX - _BTN_W // 2
_BTN_Y = _BTN_CY - _BTN_H // 2

_MAX_STATUS_NAMES = 60


class App:
    """Pyglet application window for Magnus Spiller.

    Encapsulates the window, UI rendering, periodic kill/deactivate/timer
    cycles, and event handling.  Caller is responsible for starting the
    *Watcher* before calling ``run()``.
    """

    def __init__(self, config: Config, watcher: screensaver.Watcher) -> None:
        self.config = config
        self.watcher = watcher
        self._shutting_down = False
        self.started_at = time.monotonic()
        self.status_text = "Alt klart!"
        self.status_colour = _GREEN
        self.button_hover = False
        self.button_pressed = False

        caption = "Magnus Spiller [DRY RUN]" if is_dry_run() else "Magnus Spiller"
        self.window = pyglet.window.Window(
            width=_W, height=_H, caption=caption, resizable=False
        )
        self.window.set_location(0, 0)
        pyglet.gl.glClearColor(*_BG_F)

        self.title_label = pyglet.text.Label(
            "Magnus Spiller",
            font_size=48,
            weight="bold",
            color=_LIGHT,
            anchor_x="center",
            anchor_y="center",
            x=_W // 2,
            y=_TITLE_Y,
        )
        self.timer_label = pyglet.text.Label(
            "00:00:00",
            font_name="monospace",
            font_size=32,
            color=_LIGHT,
            anchor_x="center",
            anchor_y="center",
            x=_W // 2,
            y=_TIMER_Y,
        )
        self.status_label = pyglet.text.Label(
            self.status_text,
            font_size=20,
            color=self.status_colour,
            anchor_x="center",
            anchor_y="center",
            x=_W // 2,
            y=_STATUS_Y,
        )

        self.button_rect = pyglet.shapes.Rectangle(
            _BTN_X,
            _BTN_Y,
            _BTN_W,
            _BTN_H,
            color=_BTN_NORMAL,
        )
        self.button_label = pyglet.text.Label(
            "Avslutt spilløkt",
            font_size=24,
            color=_LIGHT,
            anchor_x="center",
            anchor_y="center",
            x=_BTN_CX,
            y=_BTN_CY,
        )

        self.window.push_handlers(self)

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def on_draw(self) -> None:
        """Clear the window and draw all UI elements."""
        self.window.clear()

        # Update button colour based on interaction state.
        if self.button_pressed:
            self.button_rect.color = _BTN_PRESSED
        elif self.button_hover:
            self.button_rect.color = _BTN_HOVER
        else:
            self.button_rect.color = _BTN_NORMAL

        self.title_label.draw()
        self.timer_label.draw()
        self.status_label.draw()
        self.button_rect.draw()
        self.button_label.draw()

    def on_mouse_motion(self, x: int, y: int, dx: int, dy: int) -> None:
        """Track whether the cursor is over the button."""
        self.button_hover = self._in_button(x, y)

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int) -> None:
        """Set pressed flag when button is clicked."""
        if self._in_button(x, y):
            self.button_pressed = True

    def on_mouse_release(self, x: int, y: int, button: int, modifiers: int) -> None:
        """Trigger shutdown if released inside the button after a press."""
        if self.button_pressed and self._in_button(x, y):
            self.shutdown("button")
        self.button_pressed = False

    def on_key_press(self, symbol: int, modifiers: int) -> None:
        """Handle Esc key to shut down."""
        if symbol == pyglet.window.key.ESCAPE:
            self.shutdown("esc")

    def on_close(self) -> bool:
        """Handle window close button."""
        if not self._shutting_down:
            self.shutdown("window_closed")
        return True

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Start the pyglet event loop.

        Schedules periodic cycles and blocks until the window is closed or
        ``shutdown()`` is called.
        """
        logger.info("starting Magnus Spiller")

        pyglet.clock.schedule_interval(self._kill_cycle, 2.0)
        pyglet.clock.schedule_interval(self._deactivate_cycle, 30.0)
        pyglet.clock.schedule_interval(self._timer_cycle, 1.0)
        pyglet.clock.schedule_interval(self._poll_events, 0.1)

        # Run one kill cycle immediately so the first check isn't 2 s late.
        self._kill_cycle(0)

        pyglet.app.run()

    def shutdown(self, reason: str) -> None:
        """Shut down the application.

        Idempotent — subsequent calls are ignored.  Stops all cycles, stops
        the watcher, closes the window, and exits the pyglet event loop.
        """
        if self._shutting_down:
            logger.debug("shutdown(%s) ignored, already shutting down", reason)
            return

        self._shutting_down = True
        logger.info("shutting down: %s", reason)

        pyglet.clock.unschedule(self._kill_cycle)
        pyglet.clock.unschedule(self._deactivate_cycle)
        pyglet.clock.unschedule(self._timer_cycle)
        pyglet.clock.unschedule(self._poll_events)

        self.watcher.stop()
        self.window.close()
        pyglet.app.exit()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _in_button(self, x: int, y: int) -> bool:
        """Return *True* if (x, y) falls inside the big button rect."""
        return _BTN_X <= x <= _BTN_X + _BTN_W and _BTN_Y <= y <= _BTN_Y + _BTN_H

    def _kill_cycle(self, dt: float) -> None:
        """Check for banned processes and update status line.

        Called every 2 s (and once immediately at startup).
        """
        killed = procs.kill_banned(self.config.banned)
        if killed:
            names = ", ".join(set(k.name for k in killed))
            new_text = f"Lukker: {names}"
            if len(new_text) > _MAX_STATUS_NAMES:
                new_text = new_text[: _MAX_STATUS_NAMES - 1] + "…"
            new_colour = _ORANGE
        else:
            new_text = "Alt klart!"
            new_colour = _GREEN

        if new_text != self.status_text:
            logger.debug("status changed: %s", new_text)
            self.status_text = new_text
            self.status_colour = new_colour
            self.status_label.text = self.status_text
            self.status_label.color = self.status_colour

    def _deactivate_cycle(self, dt: float) -> None:
        """Periodically pings the screensaver to deactivate (every 30 s)."""
        screensaver.deactivate()

    def _timer_cycle(self, dt: float) -> None:
        """Update the session timer label (every 1 s)."""
        elapsed = time.monotonic() - self.started_at
        hours = int(elapsed // 3600)
        minutes = int((elapsed % 3600) // 60)
        seconds = int(elapsed % 60)
        self.timer_label.text = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def _poll_events(self, dt: float) -> None:
        """Drain watcher events every 0.1 s and schedule shutdown on LOCK/BLANK."""
        try:
            while True:
                event = self.watcher.events.get_nowait()
                if event in (screensaver.Event.LOCK, screensaver.Event.BLANK):
                    pyglet.clock.schedule_once(
                        lambda _dt: self.shutdown("lock_detected"),
                        0,
                    )
        except queue.Empty:
            pass
