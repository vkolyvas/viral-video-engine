#!/usr/bin/env python3
"""Local text-to-speech. No API key, no network once the voice is downloaded.

Piper (neural, natural-sounding) is the default; espeak-ng is the fallback for
hosts that cannot fetch a 63 MB voice model.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VOICE_DIRS = [REPO_ROOT / "assets" / "voices",
              Path.home() / ".local" / "share" / "piper",
              Path.home() / ".cache" / "piper"]


def speakable_lines(source: str | Path) -> list[str]:
    """The utterances in a script file: the fenced block, or the plain lines."""
    raw = Path(source).read_text(encoding="utf-8").splitlines()
    fenced: list[str] = []
    inside = False
    for line in raw:
        if line.strip().startswith("```"):
            inside = not inside
            continue
        if inside:
            fenced.append(line.strip())
    if fenced:
        return [l for l in fenced if l]
    return [l.strip() for l in raw
            if l.strip() and not l.strip().startswith(("#", "<!--"))]


def find_voice(name: str) -> Path | None:
    if name.endswith(".onnx") and Path(name).exists():
        return Path(name)
    for d in VOICE_DIRS:
        candidate = d / f"{name}.onnx"
        if candidate.exists():
            return candidate
    return None


def piper_exe() -> str | None:
    beside = Path(sys.executable).parent / "piper"
    if beside.exists():
        return str(beside)
    return shutil.which("piper")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", help="text to speak")
    ap.add_argument("--file", help="file with the text to speak (one line per utterance)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--engine", choices=("piper", "espeak"), default="piper")
    ap.add_argument("--voice", default="en_US-lessac-medium", help="piper voice name or .onnx path")
    ap.add_argument("--espeak-voice", default="en-us")
    ap.add_argument("--speed", type=int, default=150, help="espeak words per minute")
    ap.add_argument("--pitch", type=int, default=50, help="espeak pitch, 0-99")
    ap.add_argument("--length-scale", type=float, default=1.0,
                    help="piper phoneme length; >1 is slower")
    ap.add_argument("--noise-scale", type=float, default=0.0,
                    help="piper generation noise; 0 gives byte-identical output")
    ap.add_argument("--noise-w-scale", type=float, default=0.0,
                    help="piper phoneme-width noise; 0 gives byte-identical output")
    ap.add_argument("--gap", type=float, default=0.35, help="silence between utterances, seconds")
    args = ap.parse_args()

    if args.file:
        lines = speakable_lines(args.file)
        if not lines:
            raise SystemExit(f"no speakable lines found in {args.file}")
    elif args.text:
        lines = [args.text]
    else:
        raise SystemExit("pass --text or --file")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    if args.engine == "piper":
        exe = piper_exe()
        if not exe:
            raise SystemExit("piper not found. Install it: pip install piper-tts")
        model = find_voice(args.voice)
        if not model:
            raise SystemExit(
                f"voice {args.voice} not found. Fetch it with:\n"
                f"  python3 -m piper.download_voices --download-dir {VOICE_DIRS[0]} {args.voice}"
            )
        cmd = [exe, "-m", str(model), "-f", str(out),
               "--length-scale", str(args.length_scale),
               "--noise-scale", str(args.noise_scale),
               "--noise-w-scale", str(args.noise_w_scale),
               "--sentence-silence", str(args.gap)]
        print(" ".join(cmd), file=sys.stderr)
        proc = subprocess.run(cmd, input="\n".join(lines) + "\n",
                              capture_output=True, text=True)
        if proc.returncode != 0:
            sys.stderr.write(proc.stderr)
            raise SystemExit("piper failed")
    else:
        exe = shutil.which("espeak-ng") or shutil.which("espeak")
        if not exe:
            raise SystemExit("espeak-ng not found. Install it: sudo apt-get install espeak-ng")
        # espeak-ng only speaks the FIRST text argument; a file gets them all.
        with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tmp:
            tmp.write("\n".join(lines) + "\n")
            lines_file = tmp.name
        try:
            cmd = [exe, "-v", args.espeak_voice, "-s", str(args.speed), "-p", str(args.pitch),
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
