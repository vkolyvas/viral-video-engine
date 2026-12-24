"""Shared fixtures. Media is generated at test time — no binaries in the repo."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def ffmpeg(*args: str) -> None:
    proc = subprocess.run(["ffmpeg", "-y", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {proc.stderr[-2000:]}")


@pytest.fixture(scope="session")
def test_video(tmp_path_factory) -> Path:
    """A 2s 320x240 30fps H.264 clip with a silent AAC track."""
    out = tmp_path_factory.mktemp("media") / "test.mp4"
    ffmpeg(
        "-f", "lavfi", "-i", "testsrc=size=320x240:rate=30:duration=2",
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-t", "2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-c:a", "aac", "-ar", "48000", "-ac", "2",
        str(out),
    )
    return out


@pytest.fixture(scope="session")
def test_sine(tmp_path_factory) -> Path:
    """A 2s 440Hz tone."""
    out = tmp_path_factory.mktemp("media") / "tone.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=2",
           "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out))
    return out


@pytest.fixture
def sample_project(tmp_path) -> Path:
    """A valid project tree on disk."""
    import shutil

    from src.workflows.config import PROFILES

    slug = "unit-test"
    dest = tmp_path / "projects" / slug
    dest.mkdir(parents=True)
    prof = PROFILES["vertical-9x16"]
    (dest / "project.json").write_text(
        '{"slug": "unit-test", "profile": "vertical-9x16", '
        f'"width": {prof["width"]}, "height": {prof["height"]}, '
        f'"fps": {prof["fps"]}, "duration_in_frames": 60}}\n',
        encoding="utf-8",
    )
    return dest
