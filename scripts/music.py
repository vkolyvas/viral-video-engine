#!/usr/bin/env python3
"""Synthesise a licence-clean ambient music bed with FFmpeg. No samples, no licensing."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

# A minor-add9 pad: root, fifth, octave, and the added ninth.
CHORD = [110.00, 164.81, 220.00, 261.63]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--duration", type=float, default=16.0)
    ap.add_argument("--gain", type=float, default=0.25, help="master level 0-1")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [ "ffmpeg", "-y" ]
    for freq in CHORD:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency={freq}:duration={args.duration}"]
    mix = "".join(f"[{i}:a]" for i in range(len(CHORD)))
    chain = (
        f"{mix}amix=inputs={len(CHORD)}:normalize=0,"
        f"volume={args.gain},lowpass=f=1400,tremolo=f=0.22:d=0.45,"
        f"afade=t=in:st=0:d=2.5,afade=t=out:st={max(0.0, args.duration - 3):.2f}:d=3[out]"
    )
    cmd += ["-filter_complex", chain, "-map", "[out]", "-ac", "2", "-ar", "48000", str(out)]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr[-3000:])
        raise SystemExit("music synthesis failed")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
