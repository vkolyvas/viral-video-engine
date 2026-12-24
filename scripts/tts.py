#!/usr/bin/env python3
"""Local text-to-speech via espeak-ng. No API key, no network.

espeak-ng sounds robotic but is fully offline and licence-clean, which makes it
the right default for a reproducible sample voiceover.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", help="text to speak")
    ap.add_argument("--file", help="file with the text to speak (one line per utterance)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--voice", default="en-us")
    ap.add_argument("--speed", type=int, default=150, help="words per minute")
    ap.add_argument("--pitch", type=int, default=50, help="0-99")
    ap.add_argument("--gap", type=float, default=0.35, help="silence between utterances, seconds")
    args = ap.parse_args()

    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise SystemExit("espeak-ng not found. Install it: sudo apt-get install espeak-ng")

    if args.file:
        raw = Path(args.file).read_text(encoding="utf-8").splitlines()
        # A fenced block holds the utterances; without one, use the plain lines.
        fenced: list[str] = []
        inside = False
        for line in raw:
            if line.strip().startswith("```"):
                inside = not inside
                continue
            if inside:
                fenced.append(line.strip())
        if fenced:
            lines = [l for l in fenced if l]
        else:
            lines = [
                l.strip() for l in raw
                if l.strip() and not l.strip().startswith(("#", "<!--"))
            ]
        if not lines:
            raise SystemExit(f"no speakable lines found in {args.file}")
    elif args.text:
        lines = [args.text]
    else:
        raise SystemExit("pass --text or --file")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    # espeak-ng only speaks the FIRST text argument; a file gets them all.
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tmp:
        tmp.write("\n".join(lines) + "\n")
        lines_file = tmp.name
    try:
        cmd = [exe, "-v", args.voice, "-s", str(args.speed), "-p", str(args.pitch),
               "-g", str(args.gap), "-f", lines_file, "-w", str(out)]
        print(" ".join(cmd), file=sys.stderr)
        proc = subprocess.run(cmd, capture_output=True, text=True)
    finally:
        os.unlink(lines_file)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        raise SystemExit("espeak-ng failed")
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
