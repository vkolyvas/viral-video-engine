# Planning — AI Video Production Engine

Status: in progress. Last updated: 2026-12-24.

## 1. Goal

Build a reusable, agent-driven video production pipeline that produces short-form
video end to end (research → concept → script → storyboard → assets → composition →
audio → captions → render → QA → export) without a human in the loop for every step.

The pipeline is invoked through Claude Code first, but nothing in the code may depend
on Claude Code at runtime — every stage is a plain CLI/script another harness (Codex,
OpenClaw, Hermes) can call directly.

## 2. Host environment (verified 2026-12-24)

| Item | Value |
| --- | --- |
| OS | Ubuntu 24.04.5 LTS (noble), x86_64 |
| GPU | none — CPU-only inference |
| Node | v22.23.4 |
| npm | 12.2.1 |
| Python | 3.12.3 (system), project venv at `.venv` |
| FFmpeg / FFprobe | 6.1.1-3ubuntu5 (preinstalled) |
| gh | 2.107.0 |
| Git | 2.43.0 |
| GitHub account | `vkolyvas` (verified via `gh api user`); email `vkolyvas@gmail.com` |
| Fonts installed | 78 |
| Disk free | 71 GB |
| RAM | 15 GB |

Preinstalled and good: FFmpeg/FFprobe with `libx264` + `aac` encoders, so no
system-level install is required.

## 3. Toolchain roles and the rule that keeps them honest

Each tool owns one job. The pipeline picks a pipeline per job rather than forcing
all five tools into every video.

| Tool | Owns | Pipeline |
| --- | --- | --- |
| Remotion | React-based programmatic composition of scenes, text, charts, overlays | `remotion` |
| HyperFrames | HTML/CSS/JS motion graphics, deterministic browser rendering | `hyperframes` |
| FFmpeg | Media processing: cut, concat, mix, normalise, transcode, mux | `ffmpeg` |
| Whisper | Transcription, word/segment timestamps, SRT/VTT subtitles | `whisper` |
| yt-dlp | Authorised acquisition of source material + metadata inspection | `yt-dlp` |

Composition rule:
1. Text, charts, kinetic typography, anything React-shaped → Remotion.
2. Designed motion pieces, CSS-driven animation → HyperFrames.
3. Existing footage editing, audio mixing, format conversion → FFmpeg.
4. Captions → Whisper, muxed by FFmpeg.

## 4. Repository layout

```
viral-video-engine/
├── CLAUDE.md          # harness entry instructions
├── README.md          # human entry: reproduce the sample video
├── planning.md        # this file
├── memory.md          # durable cross-session notes
├── governance.md      # rules, licensing, safety, provenance
├── .agents/skills/    # canonical portable skills (all harnesses)
├── .claude/           # Claude Code discovery: skills mirror + settings
├── src/{remotion,hyperframes,media,audio,captions,workflows}/
├── assets/{fonts,music,footage,templates}/
├── research/{trends,references,performance}/
├── projects/          # per-video project configs
├── output/            # renders (gitignored)
├── scripts/           # CLI entry points
├── tests/             # pytest
└── docs/              # setup guides, pipeline reference
```

`.agents/skills/` is the source of truth for skills; `.claude/skills/` holds links so
Claude Code discovers them while Codex/OpenClaw read `.agents/skills/` directly.

## 5. Lifecycle and artifacts

Every stage writes a durable artifact so a later stage (or a later run) never has to
recompute an earlier one.

| # | Stage | Artifact |
| --- | --- | --- |
| 1 | RESEARCH | `research/trends/<slug>.md`, `research/references/<slug>.md` |
| 2 | CONCEPT | `projects/<slug>/brief.md` |
| 3 | SCRIPT | `projects/<slug>/script.md` |
| 4 | STORYBOARD | `projects/<slug>/storyboard.md` + `timeline.json` |
| 5 | ASSET ACQUISITION | `projects/<slug>/assets.json` (manifest of every file used, with provenance) |
| 6 | VIDEO COMPOSITION | `projects/<slug>/composition.tsx` / `.html` |
| 7 | AUDIO | `projects/<slug>/audio.json` (music + VO mix spec) |
| 8 | CAPTIONS | `projects/<slug>/captions.srt`, `captions.vtt` |
| 9 | RENDER | `output/<slug>/final.mp4` |
| 10 | QA | `projects/<slug>/qa-report.json` |
| 11 | EXPORT | `output/<slug>/final.mp4` + metadata sidecar |

## 6. Formats

| Profile | Resolution | FPS | Video | Audio |
| --- | --- | --- | --- | --- |
| `vertical-9x16` (default) | 1080×1920 | 30 | H.264 MP4 | AAC 48 kHz stereo |
| `horizontal-16x9` | 1920×1080 | 30 | H.264 MP4 | AAC 48 kHz stereo |
| `square-1x1` | 1080×1080 | 30 | H.264 MP4 | AAC 48 kHz stereo |

Resolution and FPS are configurable per project in `projects/<slug>/project.json`.

## 7. Implementation stages

1. **Docs + scaffold** — planning/CLAUDE/README/governance/memory, `.gitignore`, git init.
2. **Toolchain** — Remotion deps + official skills, HyperFrames plugin, Whisper venv, yt-dlp. Verify each; document blockers rather than skipping.
3. **Skills** — the 8 reusable skills in `.agents/skills/`, mirrored to `.claude/skills/`.
4. **Pipeline** — `src/workflows/` stage implementations, project config schema, templates.
5. **Sample video** — one complete vertical video: Remotion composition + HyperFrames
   motion graphic, rendered to MP4, transcribed, captioned, muxed, validated by FFprobe.
6. **Tests** — pytest over media processing, captions, config validation.
7. **Publish** — create `vkolyvas/viral-video-engine` (public), push, verify.

## 8. Engineering rules

- PLAN → TEST → CODE → ITERATE. Documentation alone is not completion.
- Pin dependency versions; record them in `docs/VERSIONS.md`.
- Local/open-source processing first. No paid API required for the sample.
- Generated media and `output/` stay out of Git.
- Never bypass DRM, auth, paywalls, or access restrictions with yt-dlp.

## 9. Risks

| Risk | Mitigation |
| --- | --- |
| Whisper CPU-only is slow | Use `tiny`/`base` model for the sample; expose `model` in config |
| Torch download is large | CPU-only wheel index, venv pinned in `requirements.txt` |
| Remotion/Chromium headless download | Render via `npx remotion render` which fetches Chrome Headless Shell; verify early |
| HyperFrames plugin needs Claude Code restart | Document the restart step and keep a fallback HTML→PNG path via FFmpeg/browser capture |
