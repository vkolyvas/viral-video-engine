#!/usr/bin/env python3
"""Scaffold a new project from the templates."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.workflows.config import PROFILES, validate  # noqa: E402

TEMPLATES = ROOT / "assets" / "templates"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--title", default=None)
    ap.add_argument("--profile", default="vertical-9x16", choices=sorted(PROFILES))
    ap.add_argument("--duration", type=float, default=15.0, help="seconds")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    dest = ROOT / "projects" / args.slug
    if dest.exists() and not args.force:
        raise SystemExit(f"{dest} already exists (use --force to overwrite)")

    prof = PROFILES[args.profile]
    fps = args.fps or prof["fps"]
    config = json.loads((TEMPLATES / "project.json").read_text(encoding="utf-8"))
    config.update({
        "slug": args.slug,
        "title": args.title or args.slug.replace("-", " ").title(),
        "profile": args.profile,
        "width": prof["width"],
        "height": prof["height"],
        "fps": fps,
        "duration_in_frames": round(args.duration * fps),
    })

    problems = validate(config)
    if problems:
        raise SystemExit("invalid config:\n  - " + "\n  - ".join(problems))

    dest.mkdir(parents=True, exist_ok=True)
    (dest / "project.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")

    for name in ("brief.md", "storyboard.md"):
        text = (TEMPLATES / name).read_text(encoding="utf-8").replace("<slug>", args.slug)
        (dest / name).write_text(text, encoding="utf-8")

    (dest / "assets.json").write_text(json.dumps({"assets": []}, indent=2) + "\n", encoding="utf-8")
    (dest / "timeline.json").write_text(json.dumps({
        "composition": args.slug.replace("-", " ").title().replace(" ", ""),
        "duration_in_frames": config["duration_in_frames"],
        "fps": fps,
        "scenes": [],
    }, indent=2) + "\n", encoding="utf-8")
    (dest / "script.md").write_text("# Script\n\n<!-- voiceover lines, one per line -->\n", encoding="utf-8")
    for sub in ("audio",):
        (dest / sub).mkdir(exist_ok=True)

    print(f"created {dest}")
    print(f"next: fill brief.md and script.md, then scripts/run_pipeline.py {args.slug}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
