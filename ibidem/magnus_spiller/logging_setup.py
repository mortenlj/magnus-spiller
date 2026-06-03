"""Logging configuration."""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from platformdirs import user_log_dir

_initialized = False


def setup_logging(log_dir: Path | None = None) -> None:
    """Initialize the root logger with a stderr handler and a rotating file handler.

    Idempotent — calling it twice does not duplicate handlers.
    The environment variable *MAGNUS_SPILLER_LOG* (case-insensitive) controls
    the root level: ``"debug"`` → `DEBUG`, anything else → `INFO`.

    If the rotating file handler cannot be created (permission denied, disk full,
    etc.) a warning is logged via stderr and the app continues with stderr-only
    logging.

    Parameters
    ----------
    log_dir
        Directory for the rotating log file. When *None* (the default) the
        platform-appropriate log directory is resolved automatically via
        ``platformdirs.user_log_dir``.
    """
    global _initialized
    if _initialized:
        return

    root = logging.getLogger()

    # Determine log level from environment.
    level = (
        logging.DEBUG
        if os.environ.get("MAGNUS_SPILLER_LOG", "").lower() == "debug"
        else logging.INFO
    )
    root.setLevel(level)

    formatter = logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")

    # 1. stderr handler (always succeeds).
    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setFormatter(formatter)
    root.addHandler(stderr_handler)

    # 2. Rotating file handler (best-effort).
    if log_dir is None:
        log_dir = Path(user_log_dir("magnus-spiller", appauthor=False))
    log_path = log_dir / "magnus-spiller.log"
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            str(log_path),
            maxBytes=1_048_576,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except OSError:
        root.warning(
            "Could not create rotating file handler at %s, falling back to "
            "stderr-only logging.",
            log_path,
        )

    _initialized = True
