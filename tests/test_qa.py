"""The QA gate: caption parsing, check results, and the pass/fail contract."""
from __future__ import annotations

import json
import subprocess

import pytest

from qa import check_captions, check_captions_burned_in, parse_srt_cues, run_checks

GOOD_SRT = """1
00:00:00,000 --> 00:00:02,500
First line.

2
00:00:02,500 --> 00:00:05,000
Second line.
"""


def write(tmp_path, name: str, text: str):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_parse_srt_cues(tmp_path):
    cues = parse_srt_cues(write(tmp_path, "a.srt", GOOD_SRT))
    assert len(cues) == 2
    assert cues[0][0] == 0.0
    assert cues[0][1] == 2.5
    assert cues[1][2] == "Second line."


def test_parse_srt_handles_crlf(tmp_path):
    cues = parse_srt_cues(write(tmp_path, "a.srt", GOOD_SRT.replace("\n", "\r\n")))
    assert len(cues) == 2


def test_captions_pass(tmp_path):
    results = check_captions(write(tmp_path, "a.srt", GOOD_SRT))
    assert all(r["pass"] for r in results)


def test_zero_length_cue_fails(tmp_path):
    bad = GOOD_SRT.replace("00:00:02,500 --> 00:00:05,000", "00:00:02,500 --> 00:00:02,500")
    results = check_captions(write(tmp_path, "a.srt", bad))
    assert any(r["name"] == "captions_duration" and not r["pass"] for r in results)


def test_out_of_order_cue_fails(tmp_path):
    bad = """1
00:00:05,000 --> 00:00:06,000
Later.

2
00:00:01,000 --> 00:00:02,000
Earlier.
"""
    results = check_captions(write(tmp_path, "a.srt", bad))
    assert any(r["name"] == "captions_ordered" and not r["pass"] for r in results)


def test_missing_captions_file_fails(tmp_path):
    results = check_captions(tmp_path / "nope.srt")
    assert any(not r["pass"] for r in results)


def _make_video(path, source: str, srt=None):
    cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", source, "-t", "8", "-c:v", "libx264",
           "-pix_fmt", "yuv420p"]
    if srt:
        cmd += ["-vf", f"subtitles={srt}"]
    cmd.append(str(path))
    subprocess.run(cmd, capture_output=True, check=True)
    return path


def test_burned_in_captions_are_found_in_the_pixels(tmp_path):
    """An SRT on disk proves nothing; the text has to be in the frame."""
    srt = write(tmp_path, "a.srt", GOOD_SRT)
    cues = parse_srt_cues(srt)

    dark = _make_video(tmp_path / "dark.mp4", "color=c=0x101020:s=320x240:r=10")
    assert check_captions_burned_in(dark, cues)["pass"] is False, "no captions burned in"

    burned = _make_video(tmp_path / "burned.mp4", "color=c=0x101020:s=320x240:r=10", srt)
    assert check_captions_burned_in(burned, cues)["pass"] is True


def test_bright_background_is_not_mistaken_for_a_caption(tmp_path):
    """A colour-bar test pattern is bright everywhere; the gaps must not read as cues."""
    srt = write(tmp_path, "a.srt", GOOD_SRT)
    cues = parse_srt_cues(srt)
    bars = _make_video(tmp_path / "bars.mp4", "testsrc=s=320x240:r=10")
    assert check_captions_burned_in(bars, cues)["pass"] is False


def test_missing_video_fails_the_gate(tmp_path):
    report, ok = run_checks(tmp_path / "nope.mp4", "vertical-9x16", None, -14.0, None)
    assert ok is False
    assert any(c["name"] == "file_non_empty" and not c["pass"] for c in report["checks"])


def test_wrong_resolution_fails_the_gate(test_video):
    report, ok = run_checks(test_video, "vertical-9x16", None, -14.0, None)
    assert ok is False
    resolution = next(c for c in report["checks"] if c["name"] == "resolution")
    assert resolution["pass"] is False
    assert resolution["actual"] == "320x240"


def test_silent_video_fails_loudness(test_video):
    """The fixture has a silent AAC track, so the loudness check must fail it."""
    report, ok = run_checks(test_video, "vertical-9x16", None, -14.0, None)
    loudness = next(c for c in report["checks"] if c["name"] == "loudness")
    assert loudness["pass"] is False
    assert ok is False


def test_report_records_measured_values(test_video):
    report, _ = run_checks(test_video, "square-1x1", None, -14.0, None)
    assert report["measured"]["width"] == 320
    assert report["measured"]["video_codec"] == "h264"
    assert report["measured"]["sample_rate"] == 48000
    assert report["profile"] == "square-1x1"
    assert isinstance(report["checks"], list)
    assert json.dumps(report)  # serialisable
