"""Project config validation."""
from __future__ import annotations

import json

import pytest

from src.workflows.config import PROFILES, load, validate


def base_config() -> dict:
    prof = PROFILES["vertical-9x16"]
    return {
        "slug": "demo",
        "profile": "vertical-9x16",
        "width": prof["width"],
        "height": prof["height"],
        "fps": prof["fps"],
        "duration_in_frames": 450,
    }


def test_valid_config_has_no_problems():
    assert validate(base_config()) == []


@pytest.mark.parametrize("missing", ["slug", "profile", "width", "height", "fps", "duration_in_frames"])
def test_missing_required_key_is_reported(missing):
    config = base_config()
    del config[missing]
    problems = validate(config)
    assert any(missing in p for p in problems)


def test_unknown_profile_is_reported():
    config = base_config()
    config["profile"] = "4x3"
    assert any("unknown profile" in p for p in validate(config))


def test_resolution_must_match_profile():
    config = base_config()
    config["width"] = 640
    problems = validate(config)
    assert any("requires 1080x1920" in p for p in problems)


def test_fps_must_match_profile():
    config = base_config()
    config["fps"] = 60
    problems = validate(config)
    assert any("requires fps 30" in p for p in problems)


def test_empty_slug_is_reported():
    config = base_config()
    config["slug"] = "  "
    assert any("slug" in p for p in validate(config))


def test_load_reads_the_project(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    assert project.slug == "unit-test"
    assert project.width == 1080
    assert project.height == 1920
    assert project.fps == 30
    assert project.duration_seconds == 2.0
    assert project.dir == sample_project


def test_load_missing_project_exits(tmp_path):
    with pytest.raises(SystemExit) as exc:
        load(tmp_path, "does-not-exist")
    assert "no project config" in str(exc.value)


def test_load_invalid_project_exits(tmp_path, sample_project):
    (sample_project / "project.json").write_text(
        json.dumps({"slug": "unit-test"}), encoding="utf-8"
    )
    with pytest.raises(SystemExit) as exc:
        load(tmp_path, "unit-test")
    assert "invalid project config" in str(exc.value)
