"""Shared fixtures for the test suite."""

import pytest

from ibidem.magnus_spiller.dryrun import is_dry_run


@pytest.fixture(autouse=True)
def clear_dry_run_cache():
    """Clear the ``is_dry_run`` cache before every test to prevent cross-test
    leakage of the cached env-var value."""
    is_dry_run.cache_clear()
