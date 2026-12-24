"""Project configuration: profiles, loading, validation.

The project config is the single source of truth for resolution, FPS, duration
and audio targets. Everything else reads it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

PROFILES: dict[str, dict] = {
    "vertical-9x16": {"width": 1080, "height": 1920, "fps": 30},
    "square-1x1": {"width": 1080, "height": 1080, "fps": 30},
    "horizontal-16x9": {"width": 1920, "height": 1080, "fps": 30},
}

REQUIRED_KEYS = ("slug", "profile", "width", "height", "fps", "duration_in_frames")


@dataclass
class Project:
    """A loaded project config plus its paths."""
    slug: str
    profile: str
    width: int
    height: int
    fps: int
    duration_in_frames: int
    root: Path
    data: dict = field(default_factory=dict)

    @property
    def dir(self) -> Path:
        return self.root / "projects" / self.slug

    @property
    def output_dir(self) -> Path:
        return self.root / "output" / self.slug

    @property
    def duration_seconds(self) -> float:
        return self.duration_in_frames / self.fps

    @property
    def audio(self) -> dict:
        return self.data.get("audio", {})

    @property
    def captions(self) -> dict:
        return self.data.get("captions", {})

    @property
    def render(self) -> dict:
        return self.data.get("render", {})

    def path(self, *parts: str) -> Path:
        return self.dir.joinpath(*parts)


def validate(data: dict) -> list[str]:
    """Return a list of problems; empty means valid."""
    problems = []
    for key in REQUIRED_KEYS:
        if key not in data:
            problems.append(f"missing required key: {key}")
    profile = data.get("profile")
    if profile and profile not in PROFILES:
        problems.append(f"unknown profile: {profile} (known: {', '.join(sorted(PROFILES))})")
    elif profile:
        p = PROFILES[profile]
        if data.get("width") != p["width"] or data.get("height") != p["height"]:
            problems.append(
                f"profile {profile} requires {p['width']}x{p['height']}, "
                f"config says {data.get('width')}x{data.get('height')}"
            )
        if data.get("fps") != p["fps"]:
            problems.append(f"profile {profile} requires fps {p['fps']}, config says {data.get('fps')}")
    if not str(data.get("slug", "")).strip():
        problems.append("slug must not be empty")
    return problems


def load(root: Path, slug: str) -> Project:
    """Load and validate projects/<slug>/project.json."""
    root = Path(root)
    path = root / "projects" / slug / "project.json"
    if not path.exists():
        raise SystemExit(
            f"no project config at {path}\n"
            f"Create it from assets/templates/project.json, or run:\n"
            f"  scripts/init_project.py {slug}"
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    problems = validate(data)
    if problems:
        raise SystemExit("invalid project config:\n  - " + "\n  - ".join(problems))
    return Project(
        slug=data["slug"],
        profile=data["profile"],
        width=int(data["width"]),
        height=int(data["height"]),
        fps=int(data["fps"]),
        duration_in_frames=int(data["duration_in_frames"]),
        root=root,
        data=data,
    )


def save(project: Project) -> None:
    project.dir.mkdir(parents=True, exist_ok=True)
    (project.dir / "project.json").write_text(
        json.dumps(project.data, indent=2) + "\n", encoding="utf-8"
    )
