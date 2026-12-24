#!/usr/bin/env python3
"""Quality gate for a rendered video. FFprobe is the source of truth; exit 0 = pass, 1 = fail."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_ops import measure_lufs, probe, video_summary  # noqa: E402

PROFILES = {
    "vertical-9x16": {"width": 1080, "height": 1920, "fps": 30.0},
    "square-1x1": {"width": 1080, "height": 1080, "fps": 30.0},
    "horizontal-16x9": {"width": 1920, "height": 1080, "fps": 30.0},
}


def parse_srt_cues(path: str | Path) -> list[tuple[float, float, str]]:
    """-> [(start, end, text)] with times in seconds."""
    def ts(t: str) -> float:
        h, m, rest = t.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

    cues = []
    text = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.strip().split("\n")
        if len(lines) < 2 or "-->" not in lines[1]:
            continue
        start_s, end_s = [p.strip().split(" ")[0] for p in lines[1].split("-->")]
        cues.append((ts(start_s), ts(end_s), " ".join(lines[2:])))
    return cues


def check_captions(srt: str | Path) -> list[dict]:
    """Cues must be ordered and have positive duration."""
    results = []
    try:
        cues = parse_srt_cues(srt)
    except (ValueError, OSError) as exc:
        return [{"name": "captions_parse", "expected": "parsable SRT", "actual": str(exc), "pass": False}]
    results.append({"name": "captions_present", "expected": ">0 cues", "actual": f"{len(cues)} cues", "pass": len(cues) > 0})
    bad_order = [i for i in range(1, len(cues)) if cues[i][0] < cues[i - 1][0]]
    results.append({"name": "captions_ordered", "expected": "non-decreasing start", "actual": f"{len(bad_order)} out of order", "pass": not bad_order})
    zero = [i for i, (s, e, _) in enumerate(cues) if e <= s]
    results.append({"name": "captions_duration", "expected": "all cues > 0s", "actual": f"{len(zero)} zero-length", "pass": not zero})
    return results


WHITE_TABLE = bytes(1 if i > 235 else 0 for i in range(256))


def _band_white_count(video: str | Path, t: float, width: int, height: int) -> int:
    """Near-white pixels in the lower 40% of the frame at time t."""
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True,
    )
    frame = proc.stdout[:width * height]
    if len(frame) < width * height:
        return 0
    band = frame[int(height * 0.55) * width:int(height * 0.95) * width]
    return band.translate(WHITE_TABLE).count(b"\x01")


def check_captions_burned_in(video: str | Path, cues: list[tuple[float, float, str]]) -> dict:
    """An SRT on disk proves nothing about the pixels; look for the text itself.

    Burned-in captions are white text, so the band gains white pixels exactly
    when a cue is on screen. Comparing against the gaps between cues is what
    keeps a bright background (colour bars, a white title card) from being
    mistaken for a caption.

    shortcut: assumes the caption band is the lower 40% of the frame and that the
    caption text is near-white. A non-white caption style, or artwork that
    brightens in the gaps by 3x, will defeat this — swap in a per-project band
    and threshold if that bites.
    """
    if not cues:
        return {"name": "captions_burned_in", "expected": "text visible in pixels",
                "actual": "no cues", "pass": False}

    summary = video_summary(probe(video))
    width, height = summary["width"] or 0, summary["height"] or 0
    if not width or not height:
        return {"name": "captions_burned_in", "expected": "text visible in pixels",
                "actual": "no video frame", "pass": False}

    counts = [_band_white_count(video, (s + e) / 2, width, height) for s, e, _ in cues]
    gaps = [(cues[i][1], cues[i + 1][0]) for i in range(len(cues) - 1)]
    if summary["duration"] > cues[-1][1]:
        gaps.append((cues[-1][1], summary["duration"]))
    gap_counts = [_band_white_count(video, (s + e) / 2, width, height)
                  for s, e in gaps if e - s > 0.3]

    peak = max(counts)
    gap_peak = max(gap_counts) if gap_counts else 0
    hits = sum(1 for c in counts if c > 0)
    ok = peak > 0 and (gap_peak == 0 or peak >= 3 * gap_peak)
    return {"name": "captions_burned_in", "expected": "white pixels appear with each cue",
            "actual": f"{hits}/{len(cues)} cues, {peak} white px peak, {gap_peak} in gaps",
            "pass": ok}


def full_decode(path: str | Path) -> tuple[bool, str]:
    """Decode every frame. A file that exists is not a file that decodes."""
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"],
        capture_output=True, text=True,
    )
    err = proc.stderr.strip()
    return proc.returncode == 0, err[-1000:]


def run_checks(path: str | Path, profile: str, expect_duration: float | None,
               target_lufs: float, srt: str | Path | None) -> tuple[dict, bool]:
    prof = PROFILES[profile]
    checks: list[dict] = []

    def add(name, expected, actual, ok):
        checks.append({"name": name, "expected": expected, "actual": actual, "pass": bool(ok)})

    p = Path(path)
    if not p.exists() or p.stat().st_size == 0:
        add("file_non_empty", "> 0 bytes", "missing or empty", False)
        return {"file": str(p), "profile": profile, "measured": {}, "checks": checks}, False
    add("file_non_empty", "> 0 bytes", f"{p.stat().st_size} bytes", True)

    summary = video_summary(probe(p))

    add("has_video", "1 video stream", f"{summary['has_video']}", summary["has_video"])
    if summary["has_video"]:
        add("resolution", f"{prof['width']}x{prof['height']}",
            f"{summary['width']}x{summary['height']}",
            summary["width"] == prof["width"] and summary["height"] == prof["height"])
        add("frame_rate", prof["fps"], summary["fps"], abs(summary["fps"] - prof["fps"]) < 0.01)
        add("video_codec", "h264", summary["video_codec"], summary["video_codec"] == "h264")
        add("pixel_format", "yuv420p", summary["pix_fmt"], summary["pix_fmt"] == "yuv420p")

    if expect_duration is not None:
        ok = abs(summary["duration"] - expect_duration) <= 0.5
        add("duration", f"{expect_duration}s +/-0.5", f"{summary['duration']:.3f}s", ok)

    add("has_audio", "1 audio stream", f"{summary['has_audio']}", summary["has_audio"])
    if summary["has_audio"]:
        add("audio_codec", "aac", summary["audio_codec"], summary["audio_codec"] == "aac")
        add("sample_rate", 48000, summary["sample_rate"], summary["sample_rate"] == 48000)
        loud = measure_lufs(p)
        summary["lufs"] = loud["integrated_lufs"]
        summary["true_peak_db"] = loud["true_peak_db"]
        add("loudness", f"{target_lufs} LUFS +/-2", f"{loud['integrated_lufs']} LUFS",
            abs(loud["integrated_lufs"] - target_lufs) <= 2.0)
    else:
        add("loudness", f"{target_lufs} LUFS", "no audio stream", False)

    ok, err = full_decode(p)
    add("full_decode", "no decode errors", err or "clean", ok)

    if srt:
        checks.extend(check_captions(srt))
        try:
            cues = parse_srt_cues(srt)
        except (ValueError, OSError):
            cues = []
        checks.append(check_captions_burned_in(p, cues))

    measured = {k: v for k, v in summary.items() if k not in ("has_video", "has_audio")}
    report = {
        "file": str(p),
        "profile": profile,
        "measured": measured,
        "checks": checks,
        "pass": all(c["pass"] for c in checks),
    }
    return report, report["pass"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--profile", default="vertical-9x16", choices=sorted(PROFILES))
    ap.add_argument("--expect-duration", type=float, default=None)
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--srt", default=None)
    ap.add_argument("--report", default=None, help="write the JSON report here")
    args = ap.parse_args()

    report, ok = run_checks(args.file, args.profile, args.expect_duration, args.target_lufs, args.srt)
    text = json.dumps(report, indent=2)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(text + "\n", encoding="utf-8")
    print(text)
    print("PASS" if ok else "FAIL", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
