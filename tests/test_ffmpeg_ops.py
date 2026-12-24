"""Media processing: probe, trim, concat, mix, normalize."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from ffmpeg_ops import measure_lufs, probe, parse_fps, run, video_summary

ROOT = Path(__file__).resolve().parent.parent


def ops(*args: str) -> subprocess.CompletedProcess:
    """Run the ffmpeg_ops CLI the way a user would."""
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "ffmpeg_ops.py"), *args],
        capture_output=True, text=True,
    )


def test_probe_finds_the_video_stream(test_video):
    summary = video_summary(probe(test_video))
    assert summary["has_video"] is True
    assert summary["has_audio"] is True
    assert summary["width"] == 320
    assert summary["height"] == 240
    assert summary["video_codec"] == "h264"
    assert summary["audio_codec"] == "aac"
    assert summary["sample_rate"] == 48000
    assert summary["pix_fmt"] == "yuv420p"


def test_probe_of_a_missing_file_exits(tmp_path):
    with pytest.raises(SystemExit):
        probe(tmp_path / "nope.mp4")


def test_a_hanging_command_is_killed_instead_of_spinning():
    """An unbounded ffmpeg burns a core forever; the timeout has to stop it."""
    with pytest.raises(SystemExit) as exc:
        run(["sleep", "30"], timeout=1)
    assert "timed out" in str(exc.value)


def test_parse_fps():
    assert parse_fps("30/1") == 30.0
    assert parse_fps("30000/1001") == pytest.approx(29.97, abs=0.01)
    assert parse_fps("") == 0.0
    assert parse_fps("0/0") == 0.0


def test_trim_produces_a_shorter_clip(test_video, tmp_path):
    out = tmp_path / "trimmed.mp4"
    proc = ops("trim", "--in", str(test_video), "--start", "0.5",
               "--duration", "1.0", "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    summary = video_summary(probe(out))
    assert summary["duration"] == pytest.approx(1.0, abs=0.25)
    assert summary["pix_fmt"] == "yuv420p"


def test_concat_normalises_mismatched_sources(test_video, tmp_path):
    """Two clips of different sizes must come out at the requested geometry."""
    other = tmp_path / "other.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=size=640x480:rate=25:duration=1",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(other)],
        check=True, capture_output=True,
    )
    out = tmp_path / "joined.mp4"
    proc = ops("concat", "--inputs", str(test_video), str(other), "--out", str(out),
               "--width", "1080", "--height", "1920", "--fps", "30")
    assert proc.returncode == 0, proc.stderr
    summary = video_summary(probe(out))
    assert summary["width"] == 1080
    assert summary["height"] == 1920
    assert summary["fps"] == 30.0
    assert summary["pix_fmt"] == "yuv420p"
    assert summary["has_audio"] is True


def test_mix_sums_the_inputs(test_sine, tmp_path):
    out = tmp_path / "mix.wav"
    proc = ops("mix", "--inputs", str(test_sine), str(test_sine),
               "--gain", "0,-20", "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    assert out.exists()
    summary = video_summary(probe(out))
    assert summary["sample_rate"] == 48000
    # The mix must be audible, not silent.
    assert measure_lufs(out)["integrated_lufs"] > -40


def test_mix_rejects_a_gain_count_mismatch(test_sine, tmp_path):
    proc = ops("mix", "--inputs", str(test_sine), str(test_sine),
               "--gain", "0", "--out", str(tmp_path / "bad.wav"))
    assert proc.returncode != 0
    assert "gain has 1 values" in proc.stderr


def test_normalize_reaches_the_target(test_sine, tmp_path):
    out = tmp_path / "loud.wav"
    proc = ops("normalize", "--in", str(test_sine), "--out", str(out), "--lufs", "-14")
    assert proc.returncode == 0, proc.stderr
    assert measure_lufs(out)["integrated_lufs"] == pytest.approx(-14, abs=1.5)


def test_normalize_in_place_is_allowed(test_sine, tmp_path):
    out = tmp_path / "inplace.wav"
    assert ops("normalize", "--in", str(test_sine), "--out", str(out), "--lufs", "-14").returncode == 0
    assert ops("normalize", "--in", str(out), "--out", str(out), "--lufs", "-14").returncode == 0
    assert out.exists()
    assert measure_lufs(out)["integrated_lufs"] == pytest.approx(-14, abs=1.5)


def test_concat_needs_at_least_two_inputs(test_video, tmp_path):
    proc = ops("concat", "--inputs", str(test_video), "--out", str(tmp_path / "x.mp4"))
    assert proc.returncode != 0
    assert "at least two inputs" in proc.stderr


def test_wav_output_is_not_actually_aac(test_sine, tmp_path):
    """A .wav written as AAC decodes as broken audio. The codec must follow the container."""
    out = tmp_path / "out.wav"
    assert ops("mix", "--inputs", str(test_sine), "--out", str(out)).returncode == 0
    info = probe(out)
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    assert audio["codec_name"] == "pcm_s16le"
