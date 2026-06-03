"""Tests for the audio module."""

import logging
import subprocess
from unittest.mock import patch

import pytest

from ibidem.magnus_spiller.audio import (
    AudioError,
    Sink,
    apply_audio_output,
    parse_sinks,
    select_sink,
)
from ibidem.magnus_spiller.dryrun import is_dry_run

_PACTL_LIST_SINKS_MULTI = """\
Sink #0
\tState: RUNNING
\tName: alsa_output.pci-0000_00_1f.3.analog-stereo
\tDescription: Built-in Audio Analog Stereo
\tDriver: module-alsa-card.c
\tSample Specification: s16le 2ch 48000Hz
\tCurrent Latency: 25.00 ms
\t...
\tProperties:
\t\tdevice.description = "Built-in Audio Analog Stereo"
\t\tdevice.string = "front:2"
\t\tdevice.bus = "pci"

Sink #1
\tState: SUSPENDED
\tName: alsa_output.pci-0000_00_1f.3.hdmi-stereo
\tDescription: HDA Intel PCH HDMI Stereo
\tDriver: module-alsa-card.c
\tSample Specification: s16le 2ch 48000Hz
\tCurrent Latency: 0.00 ms
\t...

Sink #2
\tState: RUNNING
\tName: alsa_output.usb-Generic_USB_Audio-00.analog-stereo
\tDescription: USB Audio Device Analog Stereo
\tDriver: module-alsa-card.c
\tSample Specification: s16le 2ch 48000Hz
\tCurrent Latency: 15.00 ms
\t...
"""

_PACTL_LIST_SINKS_MISSING_DESC = """\
Sink #0
\tState: RUNNING
\tName: alsa_output.pci-0000_00_1f.3.analog-stereo
\tDescription: Built-in Audio Analog Stereo
\tDriver: module-alsa-card.c

Sink #1
\tState: SUSPENDED
\tName: alsa_output.pci-0000_00_1f.3.hdmi-stereo
\tDriver: module-alsa-card.c
"""

_PACTL_LIST_SINKS_EMPTY = ""


class TestParseSinks:
    """Tests for the pure ``parse_sinks`` function."""

    def test_parses_multiple_sinks(self):
        """A realistic multi-sink output returns the expected Sink objects."""
        sinks = parse_sinks(_PACTL_LIST_SINKS_MULTI)
        assert sinks == (
            Sink(
                name="alsa_output.pci-0000_00_1f.3.analog-stereo",
                description="Built-in Audio Analog Stereo",
            ),
            Sink(
                name="alsa_output.pci-0000_00_1f.3.hdmi-stereo",
                description="HDA Intel PCH HDMI Stereo",
            ),
            Sink(
                name="alsa_output.usb-Generic_USB_Audio-00.analog-stereo",
                description="USB Audio Device Analog Stereo",
            ),
        )

    def test_skips_sink_missing_description(self):
        """A sink block without ``Description:`` is silently skipped."""
        sinks = parse_sinks(_PACTL_LIST_SINKS_MISSING_DESC)
        assert sinks == (
            Sink(
                name="alsa_output.pci-0000_00_1f.3.analog-stereo",
                description="Built-in Audio Analog Stereo",
            ),
        )

    def test_empty_output_returns_empty_tuple(self):
        """Empty string yields an empty tuple."""
        assert parse_sinks("") == ()


class TestSelectSink:
    """Tests for the pure ``select_sink`` function."""

    SINKS = (
        Sink(name="sink1", description="Built-in Audio Analog Stereo"),
        Sink(name="sink2", description="HDA Intel PCH HDMI Stereo"),
        Sink(name="sink3", description="USB Audio Device Analog Stereo"),
    )

    def test_single_match(self):
        """Exact substring match returns the correct sink."""
        result = select_sink(self.SINKS, "HDMI")
        assert result == Sink(name="sink2", description="HDA Intel PCH HDMI Stereo")

    def test_case_insensitive(self):
        """Match is case-insensitive."""
        result = select_sink(self.SINKS, "hdmi")
        assert result == Sink(name="sink2", description="HDA Intel PCH HDMI Stereo")

    def test_no_match_raises_audio_error(self):
        """No sink matching the query raises ``AudioError``."""
        with pytest.raises(AudioError, match="no audio sink matches"):
            select_sink(self.SINKS, "NonExistent")

    def test_ambiguous_match_raises_audio_error(self):
        """Multiple sinks matching the query raises ``AudioError`` listing candidates."""
        with pytest.raises(AudioError) as exc_info:
            select_sink(self.SINKS, "Audio")
        msg = str(exc_info.value)
        assert "multiple audio sinks match" in msg
        assert "Built-in Audio Analog Stereo" in msg
        assert "USB Audio Device Analog Stereo" in msg

    def test_empty_sinks_raises_audio_error(self):
        """An empty tuple of sinks raises ``AudioError``."""
        with pytest.raises(AudioError, match="no audio sink matches"):
            select_sink((), "anything")


class TestApplyAudioOutput:
    """Tests for the impure ``apply_audio_output`` function."""

    def test_happy_path(self):
        """Successful path: lists sinks, selects, sets default, unmutes in order."""
        pactl_output = _PACTL_LIST_SINKS_MULTI
        calls: list[list[str]] = []

        def fake_run(args, **kwargs):  # noqa: ANN202
            calls.append(args)
            if args == ["pactl", "list", "sinks"]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout=pactl_output, stderr=""
                )
            if args == [
                "pactl",
                "set-default-sink",
                "alsa_output.pci-0000_00_1f.3.hdmi-stereo",
            ]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout="", stderr=""
                )
            if args == [
                "pactl",
                "set-sink-mute",
                "alsa_output.pci-0000_00_1f.3.hdmi-stereo",
                "0",
            ]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout="", stderr=""
                )
            msg = f"unexpected call: {args}"
            raise RuntimeError(msg)

        with patch("ibidem.magnus_spiller.audio.subprocess.run", side_effect=fake_run):
            apply_audio_output("HDMI")

        assert calls == [
            ["pactl", "list", "sinks"],
            [
                "pactl",
                "set-default-sink",
                "alsa_output.pci-0000_00_1f.3.hdmi-stereo",
            ],
            [
                "pactl",
                "set-sink-mute",
                "alsa_output.pci-0000_00_1f.3.hdmi-stereo",
                "0",
            ],
        ]

    def test_pactl_missing_logs_warning(self, caplog):
        """``FileNotFoundError`` when pactl is missing is logged at WARNING."""
        with caplog.at_level(logging.WARNING):
            with patch(
                "ibidem.magnus_spiller.audio.subprocess.run",
                side_effect=FileNotFoundError(),
            ):
                apply_audio_output("HDMI")

        assert len(caplog.records) == 1
        assert caplog.records[0].levelname == "WARNING"
        assert "pactl not found" in caplog.text

    def test_called_process_error_on_list_logs_warning(self, caplog):
        """``CalledProcessError`` on the list invocation is logged at WARNING."""
        with caplog.at_level(logging.WARNING):
            with patch(
                "ibidem.magnus_spiller.audio.subprocess.run",
                side_effect=subprocess.CalledProcessError(
                    1, ["pactl", "list", "sinks"]
                ),
            ):
                apply_audio_output("HDMI")

        assert len(caplog.records) == 1
        assert caplog.records[0].levelname == "WARNING"
        assert "pactl list sinks failed" in caplog.text

    def test_audio_error_on_select_logs_warning(self, caplog):
        """``AudioError`` from ``select_sink`` is logged at WARNING."""
        pactl_output = _PACTL_LIST_SINKS_MULTI

        def fake_run(args, **kwargs):  # noqa: ANN202
            if args == ["pactl", "list", "sinks"]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout=pactl_output, stderr=""
                )
            msg = f"unexpected call: {args}"
            raise RuntimeError(msg)

        with caplog.at_level(logging.WARNING):
            with patch(
                "ibidem.magnus_spiller.audio.subprocess.run", side_effect=fake_run
            ):
                apply_audio_output("NonExistent")

        assert len(caplog.records) == 1
        assert caplog.records[0].levelname == "WARNING"
        assert "no audio sink matches" in caplog.text

    def test_called_process_error_on_set_default_skips_unmute(self, caplog):
        """``CalledProcessError`` on ``set-default-sink`` logs warning and doesn't proceed to unmute."""
        pactl_output = _PACTL_LIST_SINKS_MULTI
        call_count = 0

        def fake_run(args, **kwargs):  # noqa: ANN202
            nonlocal call_count
            call_count += 1
            if args == ["pactl", "list", "sinks"]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout=pactl_output, stderr=""
                )
            if args == [
                "pactl",
                "set-default-sink",
                "alsa_output.pci-0000_00_1f.3.hdmi-stereo",
            ]:
                raise subprocess.CalledProcessError(1, args, stderr="fail")
            msg = f"unexpected call: {args}"
            raise RuntimeError(msg)

        with caplog.at_level(logging.WARNING):
            with patch(
                "ibidem.magnus_spiller.audio.subprocess.run", side_effect=fake_run
            ):
                apply_audio_output("HDMI")

        # Should have logged the set-default-sink failure and NOT attempted set-sink-mute
        assert any(
            "pactl set-default-sink failed" in rec.message for rec in caplog.records
        )
        assert call_count == 2  # list + set-default, no set-sink-mute

    def test_file_not_found_on_set_default_skips_unmute(self, caplog):
        """``FileNotFoundError`` on ``set-default-sink`` logs warning and doesn't proceed to unmute."""
        pactl_output = _PACTL_LIST_SINKS_MULTI
        call_count = 0

        def fake_run(args, **kwargs):  # noqa: ANN202
            nonlocal call_count
            call_count += 1
            if args == ["pactl", "list", "sinks"]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout=pactl_output, stderr=""
                )
            if args == [
                "pactl",
                "set-default-sink",
                "alsa_output.pci-0000_00_1f.3.hdmi-stereo",
            ]:
                raise FileNotFoundError()
            msg = f"unexpected call: {args}"
            raise RuntimeError(msg)

        with caplog.at_level(logging.WARNING):
            with patch(
                "ibidem.magnus_spiller.audio.subprocess.run", side_effect=fake_run
            ):
                apply_audio_output("HDMI")

        assert call_count == 2  # list + set-default, no set-sink-mute
        assert any(
            "pactl set-default-sink failed" in rec.message for rec in caplog.records
        )

    def test_called_process_error_on_set_sink_mute_logs_warning(self, caplog):
        """``CalledProcessError`` on ``set-sink-mute`` is logged at WARNING, does not raise."""
        pactl_output = _PACTL_LIST_SINKS_MULTI
        call_count = 0

        def fake_run(args, **kwargs):  # noqa: ANN202
            nonlocal call_count
            call_count += 1
            if args == ["pactl", "list", "sinks"]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout=pactl_output, stderr=""
                )
            if args == [
                "pactl",
                "set-default-sink",
                "alsa_output.pci-0000_00_1f.3.hdmi-stereo",
            ]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout="", stderr=""
                )
            if args == [
                "pactl",
                "set-sink-mute",
                "alsa_output.pci-0000_00_1f.3.hdmi-stereo",
                "0",
            ]:
                raise subprocess.CalledProcessError(1, args, stderr="mute fail")
            msg = f"unexpected call: {args}"
            raise RuntimeError(msg)

        with caplog.at_level(logging.WARNING):
            with patch(
                "ibidem.magnus_spiller.audio.subprocess.run", side_effect=fake_run
            ):
                apply_audio_output("HDMI")

        # All three calls should have been made, but the mute failed.
        assert call_count == 3
        assert any(
            "pactl set-sink-mute failed" in rec.message for rec in caplog.records
        )


class TestApplyAudioOutputDryRun:
    """Tests for ``apply_audio_output`` when dry-run mode is active."""

    def test_skips_write_calls(self, monkeypatch):
        """With dry-run on, list sinks is called but set-default-sink and
        set-sink-mute are not."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "1")
        is_dry_run.cache_clear()

        pactl_output = _PACTL_LIST_SINKS_MULTI
        calls: list[list[str]] = []

        def fake_run(args, **kwargs):  # noqa: ANN202
            calls.append(args)
            if args == ["pactl", "list", "sinks"]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout=pactl_output, stderr=""
                )
            msg = f"unexpected call: {args}"
            raise RuntimeError(msg)

        with patch("ibidem.magnus_spiller.audio.subprocess.run", side_effect=fake_run):
            apply_audio_output("HDMI")

        assert calls == [["pactl", "list", "sinks"]]

    def test_logs_dry_run_message(self, monkeypatch, caplog):
        """With dry-run on, an INFO log with [dry-run] is emitted."""
        monkeypatch.setenv("MAGNUS_SPILLER_DRY_RUN", "1")
        is_dry_run.cache_clear()

        pactl_output = _PACTL_LIST_SINKS_MULTI

        def fake_run(args, **kwargs):  # noqa: ANN202
            if args == ["pactl", "list", "sinks"]:
                return subprocess.CompletedProcess(
                    args, returncode=0, stdout=pactl_output, stderr=""
                )
            msg = f"unexpected call: {args}"
            raise RuntimeError(msg)

        with caplog.at_level(logging.INFO):
            with patch(
                "ibidem.magnus_spiller.audio.subprocess.run", side_effect=fake_run
            ):
                apply_audio_output("HDMI")

        assert any("[dry-run]" in rec.message for rec in caplog.records)
        assert any("would set default sink to" in rec.message for rec in caplog.records)
