"""Pipeline stages gate on their artifacts and fail with an actionable message."""
from __future__ import annotations

import json

import pytest

from src.workflows.config import load
from src.workflows.pipeline import STAGES, STAGE_FUNCS, StageError


def test_every_stage_is_registered():
    assert list(STAGE_FUNCS) == STAGES
    assert len(STAGES) == 11


def test_research_requires_its_artifacts(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["research"](project, {})
    assert "missing research artifacts" in str(exc.value)


def test_concept_requires_a_brief(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["concept"](project, {})
    assert "brief.md" in str(exc.value)


def test_storyboard_requires_both_artifacts(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    (sample_project / "storyboard.md").write_text("# sb\n", encoding="utf-8")
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["storyboard"](project, {})
    assert "timeline.json" in str(exc.value)


def test_storyboard_checks_the_frame_total(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    (sample_project / "storyboard.md").write_text("# sb\n", encoding="utf-8")
    (sample_project / "timeline.json").write_text(
        json.dumps({"scenes": [{"durationInFrames": 30}]}), encoding="utf-8"
    )
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["storyboard"](project, {})
    assert "total 30 frames" in str(exc.value)


def test_storyboard_accepts_a_matching_timeline(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    (sample_project / "storyboard.md").write_text("# sb\n", encoding="utf-8")
    (sample_project / "timeline.json").write_text(
        json.dumps({"scenes": [{"durationInFrames": 60}]}), encoding="utf-8"
    )
    STAGE_FUNCS["storyboard"](project, {})


def test_assets_require_provenance_fields(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    (sample_project / "assets.json").write_text(
        json.dumps({"assets": [{"path": "a.mp4"}]}), encoding="utf-8"
    )
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["assets"](project, {})
    assert "missing 'source'" in str(exc.value)


def test_assets_accept_a_complete_manifest(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    (sample_project / "assets.json").write_text(
        json.dumps({"assets": [{"path": "a.mp4", "source": "local", "license": "CC0"}]}),
        encoding="utf-8",
    )
    STAGE_FUNCS["assets"](project, {})


def test_export_refuses_without_a_qa_report(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["export"](project, {})
    assert "no qa-report.json" in str(exc.value)


def test_export_refuses_when_qa_failed(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    (sample_project / "qa-report.json").write_text(
        json.dumps({"pass": False, "measured": {}}), encoding="utf-8"
    )
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["export"](project, {})
    assert "reports a failure" in str(exc.value)


def test_audio_requires_a_voiceover(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["audio"](project, {})
    assert "voiceover is not set" in str(exc.value)


def test_render_requires_a_composition_id(tmp_path, sample_project):
    project = load(tmp_path, "unit-test")
    with pytest.raises(StageError) as exc:
        STAGE_FUNCS["render"](project, {})
    assert "render.composition is not set" in str(exc.value)
