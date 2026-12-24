#!/usr/bin/env python3
"""Transcribe audio with Whisper and emit SRT / VTT / JSON with word-level timestamps."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

VENV_PY = Path(__file__).resolve().parent.parent / ".venv" / "bin" / "python"


def whisper_cmd() -> list[str]:
    """Prefer the project venv's whisper; fall back to PATH."""
    exe = VENV_PY.parent / "whisper"
    if exe.exists():
        return [str(exe)]
    found = shutil.which("whisper")
    if not found:
        raise SystemExit("whisper not found. Run ./scripts/setup.sh")
    return [found]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", default="base", help="tiny|base|small|medium|large")
    ap.add_argument("--language", default=None, help="ISO code, or omit to auto-detect")
    ap.add_argument("--task", default="transcribe", choices=["transcribe", "translate"])
    ap.add_argument("--word-timestamps", action="store_true")
    ap.add_argument("--output-format", default="srt,vtt,json")
    ap.add_argument("--prefix", default="captions", help="output filename stem")
    ap.add_argument("--initial-prompt", default=None, help="proper nouns and jargon to bias the transcript")
    ap.add_argument("--fp16", default="False", help="False on CPU")
    args = ap.parse_args()

    src = Path(args.audio)
    if not src.exists():
        raise SystemExit(f"no such audio file: {src}")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # whisper accepts one format or "all"; asking for several means asking for all.
    formats = [f.strip() for f in args.output_format.split(",") if f.strip()]
    requested = formats[0] if len(formats) == 1 else "all"

    cmd = whisper_cmd() + [
        str(src),
        "--model", args.model,
        "--output_dir", str(out_dir),
        "--output_format", requested,
        "--task", args.task,
        "--fp16", args.fp16,
    ]
    if args.language:
        cmd += ["--language", args.language]
    if args.word_timestamps:
        cmd += ["--word_timestamps", "True"]
    if args.initial_prompt:
        cmd += ["--initial_prompt", args.initial_prompt]

    print(" ".join(cmd), file=sys.stderr)
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        raise SystemExit("whisper failed")

    stem = src.stem
    produced = []
    for ext in formats:
        generated = out_dir / f"{stem}.{ext}"
        if not generated.exists():
            continue
        # Whisper names files after the audio; the pipeline expects stable names.
        final = out_dir / f"{args.prefix}.{ext}"
        if generated != final:
            shutil.move(str(generated), str(final))
        produced.append(str(final))
    if not produced:
        raise SystemExit("whisper produced no output files")
    print("\n".join(produced))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
