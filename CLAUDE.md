# CLAUDE.md — AI Video Production Engine

Instructions for any agent harness working in this repository. The pipeline is
harness-agnostic: every stage below is a script or a CLI call, so Codex, OpenClaw,
Hermes or a plain shell can execute it without Claude Code.

## Ground rules

1. **PLAN → TEST → CODE → ITERATE.** Do not stop at documentation.
2. **Every stage writes an artifact** into `projects/<slug>/`. If an artifact exists,
   read it instead of recomputing the stage.
3. **Never commit generated media.** `output/`, footage and music are gitignored.
4. **Local processing first.** No paid API is required for any stage here.
5. **Verify, don't assert.** After a render, run `scripts/qa.py` (FFprobe) and paste
   the real numbers. Never claim a render succeeded without reading FFprobe output.

## Tooling map

| Need | Tool | Entry point |
| --- | --- | --- |
| Programmatic composition | Remotion | `src/remotion/`, `npx remotion render` |
| HTML/CSS motion graphics | HyperFrames | `src/hyperframes/`, `npx hyperframes render` |
| Cut/concat/mix/encode | FFmpeg | `scripts/ffmpeg_ops.py` |
| Transcription + subtitles | Whisper | `scripts/transcribe.py` |
| Authorised media acquisition | yt-dlp | `scripts/acquire.py` |
| QA / validation | FFprobe | `scripts/qa.py` |

## Production lifecycle

```
RESEARCH → CONCEPT → SCRIPT → STORYBOARD → ASSET ACQUISITION
→ VIDEO COMPOSITION → AUDIO → CAPTIONS → RENDER → QA → EXPORT
```

Stage details, inputs and outputs: `docs/PIPELINE.md`.

## Skills

Canonical skills live in `.agents/skills/` (portable across harnesses).
`.claude/skills/` links to them so Claude Code discovers them.

| Skill | Use when |
| --- | --- |
| `video-production` | orchestrating a full production run |
| `motion-graphics` | building animated text/shape/chart scenes |
| `ffmpeg-processing` | cutting, mixing, converting, muxing media |
| `transcription-and-captions` | transcribing audio, producing SRT/VTT |
| `media-research` | sourcing permitted reference media |
| `viral-trend-analysis` | researching what is currently working |
| `short-form-video-creation` | 9:16 / 1:1 short-form delivery |
| `video-quality-assurance` | validating a render before export |

## Working on this repo

```bash
# one-time setup
./scripts/setup.sh            # installs deps into .venv and node_modules
source .venv/bin/activate

# run the whole pipeline on the sample project
./scripts/run_pipeline.py projects/sample-vertical

# tests
.venv/bin/python -m pytest tests/ -q
```

## Conventions

- Python: stdlib + `pytest` only in `scripts/` and `tests/`. Whisper is the single
  heavy dependency and lives in `.venv`.
- Node: Remotion only; keep `package.json` deps minimal and pinned.
- All paths in scripts are resolved relative to the repo root, never hardcoded absolute.
- Stage outputs are deterministic: re-running a stage with the same inputs produces
  the same bytes where the underlying tool allows it.

## Governance

Licensing, provenance, and what must never be done are in `governance.md`.
