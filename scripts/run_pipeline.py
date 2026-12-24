#!/usr/bin/env python3
"""Run the video production pipeline. Portable entry point — no Claude Code needed.

Usage:
  scripts/run_pipeline.py <slug>                       # every stage
  scripts/run_pipeline.py <slug> --stages script,storyboard
  scripts/run_pipeline.py <slug> --from captions --to render
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.workflows.config import load  # noqa: E402
from src.workflows.pipeline import STAGE_FUNCS, STAGES, StageError  # noqa: E402


def resolve_stages(args) -> list[str]:
    if args.stages:
        wanted = [s.strip() for s in args.stages.split(",") if s.strip()]
        unknown = [s for s in wanted if s not in STAGE_FUNCS]
        if unknown:
            raise SystemExit(f"unknown stage(s): {', '.join(unknown)}\nknown: {', '.join(STAGES)}")
        return wanted
    start = STAGES.index(args.from_stage) if args.from_stage else 0
    end = STAGES.index(args.to_stage) if args.to_stage else len(STAGES) - 1
    return STAGES[start:end + 1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="project slug under projects/")
    ap.add_argument("--stages", help="comma-separated stage list")
    ap.add_argument("--from", dest="from_stage", choices=STAGES)
    ap.add_argument("--to", dest="to_stage", choices=STAGES)
    args = ap.parse_args()

    project = load(ROOT, args.slug)
    stages = resolve_stages(args)
    opts = {}

    print(f"project {project.slug} [{project.profile} {project.width}x{project.height} "
          f"@{project.fps} {project.duration_seconds:.1f}s]")
    for name in stages:
        print(f"\n=== {name} ===", file=sys.stderr)
        started = time.time()
        try:
            STAGE_FUNCS[name](project, opts)
        except StageError as exc:
            print(f"\nSTAGE FAILED: {name}\n{exc}", file=sys.stderr)
            return 1
        print(f"--- {name} ok ({time.time() - started:.1f}s)", file=sys.stderr)
    print("\nall stages ok", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
