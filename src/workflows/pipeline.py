"""The production pipeline. Each stage reads the previous stage's artifact and writes its own.

Order: research -> concept -> script -> storyboard -> assets -> composition
       -> audio -> captions -> render -> qa -> export
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from src.workflows.config import Project  # noqa: E402

STAGES = [
    "research",
    "concept",
    "script",
    "storyboard",
    "assets",
    "composition",
    "audio",
    "captions",
    "render",
    "qa",
    "export",
]

CAPTION_STYLE = (
    "FontName=DejaVu Sans,FontSize=17,PrimaryColour=&H00FFFFFF,"
    "OutlineColour=&H00000000,BackColour=&H80000000,BorderStyle=3,Outline=2,Shadow=0,"
    # libass scales MarginV ~10x at this resolution: 120 pushed the cues
    # off-frame entirely and 240 wrapped them to the top. 60 lands them at
    # y1310-1497, clear of the bottom 20% platform-UI zone.
    "Alignment=2,MarginV=60"
)


class StageError(RuntimeError):
    """A stage could not complete. The message is what the agent needs to fix it."""


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 1800) -> subprocess.CompletedProcess:
    print("  $ " + " ".join(cmd), file=sys.stderr)
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise StageError(f"command timed out after {timeout}s: {' '.join(cmd)}")
    if proc.returncode != 0:
        raise StageError(
            f"command failed: {' '.join(cmd)}\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}"
        )
    return proc


# --- stages that gate on authored artifacts ---------------------------------

def stage_research(p: Project, opts: dict) -> None:
    """Trend and reference notes must exist before a concept is written."""
    missing = [
        str(f) for f in (
            p.root / "research" / "trends" / f"{p.slug}.md",
            p.root / "research" / "references" / f"{p.slug}.md",
        ) if not f.exists()
    ]
    if missing:
        raise StageError(
            "missing research artifacts:\n  - " + "\n  - ".join(missing) +
            "\nRun the viral-trend-analysis skill first."
        )


def stage_concept(p: Project, opts: dict) -> None:
    if not p.path("brief.md").exists():
        raise StageError("missing brief.md — write it from assets/templates/brief.md")


def stage_script(p: Project, opts: dict) -> None:
    if not p.path("script.md").exists():
        raise StageError("missing script.md")


def stage_storyboard(p: Project, opts: dict) -> None:
    missing = [str(f) for f in (p.path("storyboard.md"), p.path("timeline.json")) if not f.exists()]
    if missing:
        raise StageError("missing storyboard artifacts:\n  - " + "\n  - ".join(missing))
    timeline = json.loads(p.path("timeline.json").read_text(encoding="utf-8"))
    # The timeline mirrors the Remotion scene schema, which is camelCase.
    total = sum(int(s.get("duration_in_frames", s.get("durationInFrames", 0)))
                for s in timeline.get("scenes", []))
    if total != p.duration_in_frames:
        raise StageError(
            f"timeline scene durations total {total} frames, "
            f"project.json says {p.duration_in_frames}"
        )


def stage_assets(p: Project, opts: dict) -> None:
    if not p.path("assets.json").exists():
        raise StageError(
            "missing assets.json — every media file in the render must be listed with "
            "source and licence"
        )
    manifest = json.loads(p.path("assets.json").read_text(encoding="utf-8"))
    for entry in manifest.get("assets", []):
        for field in ("path", "source", "license"):
            if not entry.get(field):
                raise StageError(f"assets.json entry {entry.get('path')} is missing '{field}'")


def stage_composition(p: Project, opts: dict) -> None:
    entry = p.render.get("entry", "src/remotion/index.ts")
    if not (p.root / entry).exists():
        raise StageError(f"remotion entry not found: {entry}")


# --- stages that produce media ---------------------------------------------

def stage_audio(p: Project, opts: dict) -> None:
    """Mix voiceover and music, then normalise to the target loudness."""
    audio_cfg = p.audio
    vo = audio_cfg.get("voiceover")
    music = audio_cfg.get("music")
    if not vo:
        raise StageError("audio.voiceover is not set in project.json")
    vo_path = p.path(vo) if not Path(vo).is_absolute() else Path(vo)
    if not vo_path.exists():
        raise StageError(f"voiceover not found: {vo_path}")
    mix_path = p.path("audio", "mix.wav")
    mix_path.parent.mkdir(parents=True, exist_ok=True)

    if music:
        music_path = p.path(music) if not Path(music).is_absolute() else Path(music)
        if not music_path.exists():
            raise StageError(f"music not found: {music_path}")
        gain = float(audio_cfg.get("music_gain_db", -16.0))
        _run([
            sys.executable, str(p.root / "scripts" / "ffmpeg_ops.py"), "mix",
            "--inputs", str(vo_path), str(music_path),
            "--gain", f"0,{gain}",
            "--out", str(mix_path),
        ])
    else:
        _run([
            sys.executable, str(p.root / "scripts" / "ffmpeg_ops.py"), "mix",
            "--inputs", str(vo_path), "--out", str(mix_path),
        ])

    lufs = float(audio_cfg.get("target_lufs", -14.0))
    _run([
        sys.executable, str(p.root / "scripts" / "ffmpeg_ops.py"), "normalize",
        "--in", str(mix_path), "--out", str(mix_path),
        "--lufs", str(lufs),
    ])


def stage_captions(p: Project, opts: dict) -> None:
    """Transcribe the voiceover to SRT/VTT/JSON."""
    if not p.captions.get("enabled", True):
        return
    vo = p.audio.get("voiceover")
    if not vo:
        raise StageError("audio.voiceover is not set; cannot transcribe")
    vo_path = p.path(vo) if not Path(vo).is_absolute() else Path(vo)
    _run([
        sys.executable, str(p.root / "scripts" / "transcribe.py"), str(vo_path),
        "--out-dir", str(p.dir),
        "--model", p.captions.get("model", "base"),
        "--word-timestamps",
    ] + (["--language", p.captions["language"]] if p.captions.get("language") else [])
      + (["--initial-prompt", p.captions["initial_prompt"]] if p.captions.get("initial_prompt") else []))


def stage_render(p: Project, opts: dict) -> None:
    """Render the composition, composite it over the background, mux audio, burn captions."""
    entry = p.render.get("entry", "src/remotion/index.ts")
    composition = p.render.get("composition")
    if not composition:
        raise StageError("render.composition is not set in project.json")
    out_dir = p.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    codec = p.render.get("codec", "h264")
    background = p.render.get("background")
    # A background needs an alpha channel, which H.264 cannot carry.
    if background and codec == "h264":
        codec = "prores"
    raw = out_dir / ("render.mov" if codec == "prores" else "render.mp4")

    cmd = [
        "npx", "remotion", "render", entry, composition, str(raw),
        "--fps", str(p.fps),
        "--log", "error",
    ]
    if codec == "prores":
        cmd += ["--codec=prores", f"--prores-profile={p.render.get('prores_profile', '4444')}"]
    _run(cmd, cwd=p.root)

    base = raw
    mix = p.path("audio", "mix.wav")
    if not mix.exists():
        raise StageError(f"audio mix not found: {mix}")

    if background:
        bg = p.root / background
        if not bg.exists():
            raise StageError(f"background not found: {bg}\nRender it first.")
        base = out_dir / "composite.mp4"
        # The composite carries the audio so it is watchable on its own; the
        # master re-muxes the same mix over it.
        _run([
            "ffmpeg", "-y", "-i", str(bg), "-i", str(raw), "-i", str(mix),
            "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto[v]",
            "-map", "[v]", "-map", "2:a",
            "-c:v", "libx264", "-crf", "18", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            "-shortest", str(base),
        ], cwd=p.root)

    final = out_dir / "final.mp4"

    cmd = ["ffmpeg", "-y", "-i", str(base), "-i", str(mix)]
    srt = p.path("captions.srt")
    if p.captions.get("burn_in", True) and srt.exists():
        cmd += ["-vf", f"subtitles={srt}:force_style='{CAPTION_STYLE}'"]
    cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1"]
    cmd += ["-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            "-movflags", "+faststart", "-shortest", str(final)]
    _run(cmd, cwd=p.root)


def stage_qa(p: Project, opts: dict) -> None:
    """Validate final.mp4. The export stage refuses to run if this fails."""
    final = p.output_dir / "final.mp4"
    if not final.exists():
        raise StageError(f"nothing to QA: {final} does not exist")
    report = p.path("qa-report.json")
    cmd = [
        sys.executable, str(p.root / "scripts" / "qa.py"), str(final),
        "--profile", p.profile,
        "--expect-duration", str(p.duration_seconds),
        "--target-lufs", str(p.audio.get("target_lufs", -14.0)),
        "--report", str(report),
    ]
    srt = p.path("captions.srt")
    if srt.exists():
        cmd += ["--srt", str(srt)]
    proc = subprocess.run(cmd, cwd=p.root, capture_output=True, text=True)
    print(proc.stdout)
    if proc.returncode != 0:
        raise StageError(f"QA failed:\n{proc.stderr[-2000:]}")


def stage_export(p: Project, opts: dict) -> None:
    """Write the metadata sidecar. Only runs on a passing QA report."""
    report_path = p.path("qa-report.json")
    if not report_path.exists():
        raise StageError("no qa-report.json — run the qa stage first")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if not report.get("pass"):
        raise StageError("qa-report.json reports a failure — fix it before exporting")

    final = p.output_dir / "final.mp4"
    sidecar = p.output_dir / "final.json"
    meta = {
        "slug": p.slug,
        "title": p.data.get("title"),
        "profile": p.profile,
        "resolution": f"{p.width}x{p.height}",
        "fps": p.fps,
        "duration_seconds": p.duration_seconds,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "file": final.name,
        "bytes": final.stat().st_size,
        "measured": report.get("measured", {}),
    }
    sidecar.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"exported: {final} + {sidecar}")


STAGE_FUNCS = {
    "research": stage_research,
    "concept": stage_concept,
    "script": stage_script,
    "storyboard": stage_storyboard,
    "assets": stage_assets,
    "composition": stage_composition,
    "audio": stage_audio,
    "captions": stage_captions,
    "render": stage_render,
    "qa": stage_qa,
    "export": stage_export,
}
