#!/usr/bin/env python3
"""FFmpeg/FFprobe media operations. One place for the filter graphs that break renders.

Usage: scripts/ffmpeg_ops.py <command> [options]
Run with --help for the full list.
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"
TARGET_SAR = "setsar=1"
TARGET_PIX_FMT = "yuv420p"


def run(cmd: list[str], quiet: bool = True, timeout: int = 900) -> subprocess.CompletedProcess:
    """Run a command, raising with the real stderr on failure.

    The timeout is not decoration: an unbounded ffmpeg (an infinite lavfi input,
    say) spins a core flat forever with nothing to show for it.
    """
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"command timed out after {timeout}s: {shlex.join(cmd[:6])}...")
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr[-4000:])
        raise SystemExit(f"command failed ({proc.returncode}): {shlex.join(cmd[:6])}...")
    if not quiet and proc.stderr:
        sys.stderr.write(proc.stderr)
    return proc


def probe(path: str | Path) -> dict:
    """Full ffprobe dump: format + streams."""
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"no such file: {p}")
    proc = subprocess.run(
        [FFPROBE, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(p)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        raise SystemExit(f"ffprobe failed for {p}")
    return json.loads(proc.stdout)


def parse_fps(rate: str) -> float:
    """'30/1' -> 30.0"""
    if not rate or "/" not in rate:
        return 0.0
    num, den = rate.split("/", 1)
    try:
        return float(num) / float(den)
    except (ValueError, ZeroDivisionError):
        return 0.0


def video_summary(info: dict) -> dict:
    """Pull the fields QA cares about out of an ffprobe dump."""
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    fmt = info.get("format", {})
    out = {
        "duration": float(fmt.get("duration", 0.0) or 0.0),
        "size_bytes": int(fmt.get("size", 0) or 0),
        "has_video": v is not None,
        "has_audio": a is not None,
    }
    if v:
        out.update(
            width=v.get("width"),
            height=v.get("height"),
            fps=parse_fps(v.get("avg_frame_rate") or v.get("r_frame_rate", "")),
            video_codec=v.get("codec_name"),
            pix_fmt=v.get("pix_fmt"),
        )
    if a:
        out.update(
            audio_codec=a.get("codec_name"),
            sample_rate=int(a.get("sample_rate", 0) or 0),
            channels=a.get("channels"),
        )
    return out


def measure_lufs(path: str | Path) -> dict:
    """Integrated loudness and true peak via ebur128."""
    proc = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats", "-i", str(path),
         "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    stderr = proc.stderr
    i = t = -70.0
    for line in stderr.splitlines():
        line = line.strip()
        if line.startswith("I:"):
            try:
                i = float(line.split(":")[1].split()[0])
            except (IndexError, ValueError):
                pass
        elif line.startswith("Peak:"):
            try:
                t = float(line.split(":")[1].split()[0])
            except (IndexError, ValueError):
                pass
    return {"integrated_lufs": i, "true_peak_db": t}


def _encode_args(crf: int = 18, preset: str = "medium") -> list[str]:
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-pix_fmt", TARGET_PIX_FMT, "-profile:v", "high", "-level", "4.1"]


def _audio_args(out_path) -> list[str]:
    """Pick the audio codec from the container. AAC in a .wav produces a broken file."""
    ext = Path(out_path).suffix.lower()
    if ext == ".wav":
        return ["-c:a", "pcm_s16le"]
    if ext == ".mp3":
        return ["-c:a", "libmp3lame", "-b:a", "192k"]
    return ["-c:a", "aac", "-b:a", "192k"]


def cmd_probe(args) -> None:
    info = probe(args.file)
    print(json.dumps(info, indent=2))


def cmd_trim(args) -> None:
    cmd = [FFMPEG, "-y", "-ss", str(args.start), "-i", str(args.input),
           "-t", str(args.duration), "-map", "0:v:0", "-map", "0:a?"]
    cmd += _encode_args(args.crf, args.preset)
    cmd += ["-c:a", "aac", "-ar", "48000", "-b:a", "192k", str(args.out)]
    run(cmd)
    print(f"wrote {args.out}")


def cmd_concat(args) -> None:
    """Re-encode-and-normalise each input, then concat. Copy would break on mixed sources."""
    if len(args.inputs) < 2:
        raise SystemExit("concat needs at least two inputs")

    cmd = [FFMPEG, "-y"]

    # concat needs an audio stream per input, so synthesise silence for silent clips.
    video_index, audio_index = [], []
    next_index = 0
    for src in args.inputs:
        cmd += ["-i", str(src)]
        video_index.append(next_index)
        next_index += 1
        info = probe(src)
        if base_has_audio(info):
            audio_index.append(next_index - 1)
        else:
            # anullsrc is infinite; concat waits for every input to hit EOF, so
            # bound the silence to the length of the clip it stands in for.
            dur = video_summary(info)["duration"] or 1.0
            cmd += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=48000"]
            audio_index.append(next_index)
            next_index += 1

    parts, labels = [], []
    for slot, src_index in enumerate(video_index):
        parts.append(
            f"[{src_index}:v]scale={args.width}:{args.height}:force_original_aspect_ratio=decrease,"
            f"pad={args.width}:{args.height}:-1:-1:color=black,fps={args.fps},{TARGET_SAR}[v{slot}]"
        )
    for slot, src_index in enumerate(audio_index):
        parts.append(
            f"[{src_index}:a]aresample=48000,"
            f"aformat=sample_fmts=fltp:channel_layouts=stereo[a{slot}]"
        )
        labels.append(f"[v{slot}][a{slot}]")
    parts.append(f"{''.join(labels)}concat=n={len(args.inputs)}:v=1:a=1[vo][ao]")

    cmd += ["-filter_complex", ";".join(parts), "-map", "[vo]", "-map", "[ao]"]
    cmd += _encode_args(args.crf, args.preset)
    cmd += ["-c:a", "aac", "-ar", "48000", "-b:a", "192k", str(args.out)]
    run(cmd)
    print(f"wrote {args.out}")


def cmd_mix(args) -> None:
    """Mix audio inputs. --gain is per-input dB (comma separated); music goes under voice."""
    if not args.inputs:
        raise SystemExit("mix needs inputs")
    gains = [float(g) for g in args.gain.split(",")] if args.gain else [0.0] * len(args.inputs)
    if len(gains) != len(args.inputs):
        raise SystemExit(f"--gain has {len(gains)} values but there are {len(args.inputs)} inputs")
    cmd = [FFMPEG, "-y"]
    for src in args.inputs:
        cmd += ["-i", str(src)]
    filters = []
    for i, g in enumerate(gains):
        filters.append(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={g}dB[a{i}]")
    mixin = "".join(f"[a{i}]" for i in range(len(args.inputs)))
    filters.append(f"{mixin}amix=inputs={len(args.inputs)}:duration=longest:normalize=0[ao]")
    cmd += ["-filter_complex", ";".join(filters), "-map", "[ao]"]
    cmd += _audio_args(args.out) + ["-ar", "48000", str(args.out)]
    run(cmd)
    print(f"wrote {args.out}")


def cmd_normalize(args) -> None:
    """EBU R128 loudness normalisation to the platform target.

    Two-pass: a single loudnorm pass only approximates the target (it measured
    -19.5 LUFS against a -14 request on the sample mix).
    """
    target = f"I={args.lufs}:TP={args.tp}:LRA=11"
    first = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats", "-i", str(args.input),
         "-af", f"loudnorm={target}:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    measured = _last_json_object(first.stderr)
    if not measured:
        raise SystemExit("loudnorm did not report measurements")

    second_pass = (
        f"loudnorm={target}"
        f":measured_I={measured['input_i']}"
        f":measured_TP={measured['input_tp']}"
        f":measured_LRA={measured['input_lra']}"
        f":measured_thresh={measured['input_thresh']}"
        f":offset={measured['target_offset']}"
        ":linear=true:print_format=json"
    )
    # ffmpeg refuses to read and write the same file, so normalise via a temp file.
    out = Path(args.out)
    same = out.exists() and out.resolve() == Path(args.input).resolve()
    target = out.with_name(out.stem + ".norm.tmp" + out.suffix) if same else out
    proc = subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-nostats", "-i", str(args.input),
         "-af", second_pass, "-ar", "48000", "-ac", "2", str(target)] + _audio_args(target),
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr[-4000:])
        raise SystemExit("normalize failed")
    if same:
        target.replace(out)
    result = _last_json_object(proc.stderr) or measured
    print(json.dumps({"out": str(args.out), "measured": result}, indent=2))


def _last_json_object(text: str) -> dict:
    """The last JSON object in ffmpeg's log (loudnorm pretty-prints it across lines)."""
    start = text.rfind("{")
    if start == -1:
        return {}
    end = text.find("}", start)
    if end == -1:
        return {}
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return {}


def cmd_overlay(args) -> None:
    """Composite an overlay video onto a base video."""
    base = probe(args.base)
    v = next((s for s in base["streams"] if s.get("codec_type") == "video"), None)
    if not v:
        raise SystemExit(f"base has no video stream: {args.base}")
    w, h = v["width"], v["height"]
    mode = {"screen": "screen", "over": "over", "add": "add"}[args.mode]
    parts = [
        f"[0:v]{TARGET_SAR}[base]",
        f"[1:v]scale={w}:{h}:force_original_aspect_ratio=decrease,{TARGET_SAR}[ov]",
        f"[base][ov]overlay=0:0:format={mode}[v]",
    ]
    cmd = [FFMPEG, "-y", "-i", str(args.base), "-i", str(args.overlay),
           "-filter_complex", ";".join(parts), "-map", "[v]"]
    if base_has_audio(base):
        cmd += ["-map", "0:a?"]
    cmd += _encode_args(args.crf, args.preset)
    cmd += ["-c:a", "aac", "-ar", "48000", "-b:a", "192k", str(args.out)]
    run(cmd)
    print(f"wrote {args.out}")


def base_has_audio(info: dict) -> bool:
    return any(s.get("codec_type") == "audio" for s in info.get("streams", []))


def cmd_captions(args) -> None:
    """Burn an SRT into the video."""
    style = args.style
    cmd = [FFMPEG, "-y", "-i", str(args.input),
           "-vf", f"subtitles={args.srt}:force_style='{style}'",
           "-c:a", "copy"]
    cmd += _encode_args(args.crf, args.preset)
    cmd += [str(args.out)]
    run(cmd)
    print(f"wrote {args.out}")


def cmd_transcode(args) -> None:
    cmd = [FFMPEG, "-y", "-i", str(args.input)]
    cmd += _encode_args(args.crf, args.preset)
    cmd += ["-c:a", "aac", "-ar", "48000", "-b:a", "192k", str(args.out)]
    run(cmd)
    print(f"wrote {args.out}")


def cmd_extract_frames(args) -> None:
    """Pull stills at given timestamps for manual visual review."""
    outdir = Path(args.out_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    for ts in args.at:
        out = outdir / ("frame_" + str(ts).replace(".", "_") + ".png")
        run([FFMPEG, "-y", "-ss", str(ts), "-i", str(args.input), "-frames:v", "1", str(out)])
        print(f"wrote {out}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("probe", help="dump ffprobe json for a file")
    pr.add_argument("file")
    pr.set_defaults(func=cmd_probe)

    def add_video_opts(sp, crf=18, preset="medium"):
        sp.add_argument("--crf", type=int, default=crf)
        sp.add_argument("--preset", default=preset)

    tr = sub.add_parser("trim", help="trim a clip")
    tr.add_argument("--in", dest="input", required=True)
    tr.add_argument("--start", type=float, required=True)
    tr.add_argument("--duration", type=float, required=True)
    tr.add_argument("--out", required=True)
    add_video_opts(tr)
    tr.set_defaults(func=cmd_trim)

    co = sub.add_parser("concat", help="concat clips, re-encoding to a common format")
    co.add_argument("--inputs", nargs="+", required=True)
    co.add_argument("--out", required=True)
    co.add_argument("--width", type=int, default=1080)
    co.add_argument("--height", type=int, default=1920)
    co.add_argument("--fps", type=int, default=30)
    add_video_opts(co)
    co.set_defaults(func=cmd_concat)

    mx = sub.add_parser("mix", help="mix audio tracks")
    mx.add_argument("--inputs", nargs="+", required=True)
    mx.add_argument("--out", required=True)
    mx.add_argument("--gain", help="per-input dB, comma separated (e.g. '0,-14')")
    mx.set_defaults(func=cmd_mix)

    nz = sub.add_parser("normalize", help="loudness-normalise to a target LUFS")
    nz.add_argument("--in", dest="input", required=True)
    nz.add_argument("--out", required=True)
    nz.add_argument("--lufs", type=float, default=-14.0)
    nz.add_argument("--tp", type=float, default=-1.5)
    nz.set_defaults(func=cmd_normalize)

    ov = sub.add_parser("overlay", help="composite an overlay video onto a base")
    ov.add_argument("--base", required=True)
    ov.add_argument("--overlay", required=True)
    ov.add_argument("--out", required=True)
    ov.add_argument("--mode", choices=["screen", "over", "add"], default="screen")
    add_video_opts(ov)
    ov.set_defaults(func=cmd_overlay)

    cp = sub.add_parser("captions", help="burn an SRT into a video")
    cp.add_argument("--in", dest="input", required=True)
    cp.add_argument("--srt", required=True)
    cp.add_argument("--out", required=True)
    cp.add_argument("--style", default="FontName=DejaVu Sans,FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=1,Alignment=2,MarginV=140")
    add_video_opts(cp)
    cp.set_defaults(func=cmd_captions)

    tc = sub.add_parser("transcode", help="re-encode to the delivery format")
    tc.add_argument("--in", dest="input", required=True)
    tc.add_argument("--out", required=True)
    add_video_opts(tc)
    tc.set_defaults(func=cmd_transcode)

    ef = sub.add_parser("frames", help="extract stills at timestamps")
    ef.add_argument("--in", dest="input", required=True)
    ef.add_argument("--at", type=float, nargs="+", required=True)
    ef.add_argument("--out-dir", required=True)
    ef.set_defaults(func=cmd_extract_frames)

    return p


if __name__ == "__main__":
    args = build_parser().parse_args()
    args.func(args)
