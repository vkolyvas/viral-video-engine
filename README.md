# AI Video Production Engine

An agent-driven pipeline that takes a video from research to exported MP4 — with no
video editor in the loop. Built to be driven by Claude Code, but every stage is a
plain script, so Codex, OpenClaw, Hermes or a bare shell can run it unchanged.

```
RESEARCH → CONCEPT → SCRIPT → STORYBOARD → ASSET ACQUISITION
→ VIDEO COMPOSITION → AUDIO → CAPTIONS → RENDER → QA → EXPORT
```

## The stack

| Tool | Owns | Why it is here |
| --- | --- | --- |
| [Remotion](https://www.remotion.dev/) | React-based programmatic composition | Text, charts, kinetic type — anything data-driven |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | HTML/CSS/JS motion graphics | Designed motion pieces, deterministic browser rendering |
| [FFmpeg](https://ffmpeg.org/) | Media processing | Cut, concat, mix, normalise, composite, encode |
| [Whisper](https://github.com/openai/whisper) | Transcription and subtitles | Word-level timestamps, SRT/VTT export |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) | Local neural voiceover | Natural-sounding speech, still fully offline |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Authorised media acquisition | Reference material and metadata inspection |

Not every video needs all of them. `src/workflows/pipeline.py` picks a pipeline per job.

## What is in the box

- **8 reusable skills** in [`.agents/skills/`](.agents/skills) — `video-production`,
  `motion-graphics`, `ffmpeg-processing`, `transcription-and-captions`,
  `media-research`, `viral-trend-analysis`, `short-form-video-creation`,
  `video-quality-assurance`. Mirrored into `.claude/skills/` for Claude Code.
- **A complete working sample** — `projects/sample-vertical/`, a 15s vertical video
  rendered from scratch by the pipeline.
- **A QA gate** — `scripts/qa.py` validates a render with FFprobe and refuses to let
  an unverified file be called "exported".
- **Tests** — `tests/`, 49 cases covering config validation, media processing and
  stage gating.

## Setup

```bash
git clone https://github.com/vkolyvas/viral-video-engine.git
cd viral-video-engine
./scripts/setup.sh
```

`setup.sh` installs everything and verifies it. Requirements:

| Requirement | Version | Notes |
| --- | --- | --- |
| Ubuntu / Debian | 24.04 tested | macOS works; Windows needs WSL |
| FFmpeg + FFprobe | 6.1.1 | `sudo apt-get install ffmpeg` |
| Node.js | 22.19+ | 22.23.4 tested |
| Python | 3.10+ | 3.12.3 tested |
| espeak-ng | 1.51 | fallback TTS if Piper cannot be installed |
| Disk | ~3.6 GB | torch CPU wheel is ~200 MB, the Piper voice is 120 MB |

Full instructions, including macOS and Windows: [docs/SETUP.md](docs/SETUP.md).

## Reproduce the sample video

The sample is **"Built by Code"** — a 15s vertical video explaining that it was
produced by this pipeline. Every asset is generated locally; nothing is downloaded
and no API key is needed.

```bash
source .venv/bin/activate

# 1. Generate the voiceover and the music bed
python3 scripts/tts.py   --file projects/sample-vertical/script.md \
                          --out  projects/sample-vertical/audio/voiceover.wav \
                          --engine piper --voice en_US-ryan-high --length-scale 1.8
python3 scripts/music.py --out projects/sample-vertical/audio/music.wav --duration 16

# 2. Render the HyperFrames background (1080x1920, 15s)
cd src/hyperframes && npx hyperframes render --quality delivery -o render/background.mp4 && cd -

# 3. Run the pipeline: captions -> render -> qa -> export
python3 scripts/run_pipeline.py sample-vertical --from captions --to export
```

The result lands in `output/sample-vertical/final.mp4`, with the measurements in
`output/sample-vertical/final.json` and `projects/sample-vertical/qa-report.json`.

### The voice

The voiceover is spoken by [Piper](https://github.com/OHF-Voice/piper1-gpl) — a
neural TTS that runs locally on CPU. `setup.sh` downloads the
`en_US-ryan-high` voice (120 MB) into `assets/voices/`; the model is not
committed to Git. `en_US-lessac-medium` is a good female alternative.

`--length-scale` is Piper's speed knob: 1.0 is the model's natural pace, higher
is slower. The sample uses 1.8, which lands the six lines in the same places the
storyboard expects them. `--engine espeak` falls back to espeak-ng if you cannot
run Piper.

Piper samples its generation noise, so the same input renders differently on
every run unless the noise is off. `scripts/tts.py` therefore defaults
`--noise-scale` and `--noise-w-scale` to 0, which makes the voiceover
byte-identical between runs — the committed transcript only holds if the audio
does. Raise them for a more varied read at the cost of reproducibility.

Whisper needs a nudge on the last line — it hears "Your turn." as "Yutur!" on
this voice. `captions.initial_prompt` in `project.json` biases the decoder with
a short phrase; keep it short, because a long prompt merges the cues into one.

### What each step produced

| Step | Tool | Artifact |
| --- | --- | --- |
| Voiceover | Piper (`en_US-ryan-high`) | `projects/sample-vertical/audio/voiceover.wav` |
| Music | FFmpeg synthesis | `projects/sample-vertical/audio/music.wav` |
| Background | HyperFrames | `src/hyperframes/render/background.mp4` |
| Text layer | Remotion (ProRes 4444, alpha) | `output/sample-vertical/render.mov` |
| Composite | FFmpeg overlay + audio | `output/sample-vertical/composite.mp4` |
| Captions | Whisper `small` | `projects/sample-vertical/captions.srt` |
| Master | FFmpeg mux + burn-in | `output/sample-vertical/final.mp4` |

`composite.mp4` carries the audio too, so it is watchable on its own; `final.mp4`
re-muxes the same mix over it and burns the captions in.

### Expected output

```
1080x1920 · 30 fps · 15.0s · h264 / yuv420p · aac 48 kHz · -13.9 LUFS
```

Verified by `scripts/qa.py`, which reads the file with FFprobe and runs a full
decode pass. The report is committed at `projects/sample-vertical/qa-report.json`.

## Start your own video

```bash
python3 scripts/init_project.py my-video --profile vertical-9x16 --duration 20
# fill in projects/my-video/brief.md and script.md
python3 scripts/run_pipeline.py my-video
```

The pipeline stops with an actionable message when an artifact is missing —
it will not invent a brief or a script.

## Repository layout

```
viral-video-engine/
├── CLAUDE.md            # instructions for any agent harness
├── planning.md          # the build plan and its decisions
├── governance.md        # licensing, provenance, acquisition limits
├── memory.md            # durable cross-session notes
├── .agents/skills/      # the 8 canonical skills (portable)
├── .claude/skills/      # links for Claude Code discovery
├── src/
│   ├── remotion/        # React composition + scene JSON
│   ├── hyperframes/     # HTML/CSS/GSAP motion graphics
│   ├── workflows/       # the pipeline and project config
├── assets/templates/    # brief, storyboard, timeline, render config, QA checklist
├── research/            # trends, references, performance
├── projects/            # per-video project configs and artifacts
├── output/              # renders (gitignored)
├── scripts/             # CLI entry points
├── tests/               # pytest
└── docs/                # setup, pipeline reference, versions
```

## Using it from another harness

Nothing in `scripts/` or `src/` depends on Claude Code. The contract is:

```bash
python3 scripts/run_pipeline.py <slug> --from <stage> --to <stage>
```

Exit code 0 means every stage passed. Skills live in `.agents/skills/` — the
cross-harness convention — so an agent that reads that directory gets the same
instructions Claude Code does.

## Licence and media

Generated media and `output/` are gitignored and never committed. Every asset in
a render must be recorded in `projects/<slug>/assets.json` with its source and
licence. `yt-dlp` is for **authorised** acquisition only: never bypass DRM,
paywalls, authentication or access controls. See [governance.md](governance.md).

## Versions

Pinned and verified: [docs/VERSIONS.md](docs/VERSIONS.md).
