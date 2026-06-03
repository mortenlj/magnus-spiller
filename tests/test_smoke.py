"""Smoke test: verify all stub modules import cleanly."""

from ibidem.magnus_spiller import app
from ibidem.magnus_spiller import audio
from ibidem.magnus_spiller import config
from ibidem.magnus_spiller import dryrun
from ibidem.magnus_spiller import procs
from ibidem.magnus_spiller import screensaver
from ibidem.magnus_spiller import singleinstance
from ibidem.magnus_spiller import logging_setup


class TestSmoke:
    """Verify all expected modules are importable."""

    def test_modules_import(self):
        assert app is not None
        assert audio is not None
        assert config is not None
        assert dryrun is not None
        assert procs is not None
        assert screensaver is not None
        assert singleinstance is not None
        assert logging_setup is not None
