"""Application entry point — orchestrates startup, runs the app, and ensures
clean shutdown on all exit paths.
"""

import atexit
import logging
import sys

from ibidem.magnus_spiller.app import App
from ibidem.magnus_spiller.audio import apply_audio_output
from ibidem.magnus_spiller.dryrun import is_dry_run
from ibidem.magnus_spiller.config import ConfigError, load_config
from ibidem.magnus_spiller.logging_setup import setup_logging
from ibidem.magnus_spiller.screensaver import (
    Watcher,
    XscreensaverMissingError,
    ensure_xscreensaver_available,
)
from ibidem.magnus_spiller.singleinstance import (
    AlreadyRunningError,
    acquire,
    release,
)

logger = logging.getLogger(__name__)


def main():
    setup_logging()
    logger.info("magnus-spiller starting")

    if is_dry_run():
        logger.info(
            "DRY RUN MODE ACTIVE — no processes will be killed, "
            "no audio changes, no screensaver pings"
        )

    # Preflight: xscreensaver available.
    try:
        ensure_xscreensaver_available()
    except XscreensaverMissingError:
        logger.error("xscreensaver-command not found on PATH; aborting")
        sys.exit(2)
    logger.info("xscreensaver-command available")

    # Preflight: single-instance lock.
    try:
        acquire()
    except AlreadyRunningError as e:
        logger.error("another instance is running (pid=%d); aborting", e.pid)
        sys.exit(3)
    logger.info("single-instance lock acquired")
    atexit.register(release)

    # Preflight: config.
    try:
        config = load_config()
    except ConfigError as e:
        logger.error("failed to load config: %s", e)
        sys.exit(4)
    logger.info("config loaded: %d banned rules", len(config.banned))

    if config.audio_output:
        apply_audio_output(config.audio_output)

    # Watcher — no try/except; Popen failures should surface directly.
    watcher = Watcher()
    watcher.start()

    # App.
    app = App(config, watcher)

    # Belt-and-suspenders: app shutdown on atexit (for KeyboardInterrupt etc.).
    atexit.register(lambda: app.shutdown("atexit"))

    # Blocking — when run() returns the event loop is already exited.
    app.run()


if __name__ == "__main__":
    main()
