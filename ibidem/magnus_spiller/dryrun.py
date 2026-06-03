"""Dry-run mode detection.

Provides a single cached function ``is_dry_run()`` that reads the
``MAGNUS_SPILLER_DRY_RUN`` environment variable.  The cache can be cleared
by calling ``is_dry_run.cache_clear()`` — useful in tests.
"""

import os
from functools import cache


@cache
def is_dry_run() -> bool:
    """Return *True* iff ``MAGNUS_SPILLER_DRY_RUN`` is set to a truthy value.

    Truthy values (case-insensitive after stripping): ``1``, ``true``, ``yes``.
    Any other value (or unset) is treated as falsy.

    The result is cached on first call so repeated lookups are cheap.
    """
    value = os.environ.get("MAGNUS_SPILLER_DRY_RUN", "")
    return value.strip().lower() in {"1", "true", "yes"}
