---
name: video-production
description: Orchestrate a full AI video production run - research through export. Use when asked to "make a video", "produce a video", or to run the whole pipeline end to end.
version: 0.1.0
---

# Video Production

The lifecycle. Every stage writes an artifact; read artifacts instead of recomputing.

```
RESEARCH → CONCEPT → SCRIPT → STORYBOARD → ASSET ACQUISITION
→ VIDEO COMPOSITION → AUDIO → CAPTIONS → RENDER → QA → EXPORT
```

## Pick the pipeline first

Not every video needs all five tools. Choose by what the shot is:

| Shot type | Pipeline |
| --- | --- |
| Text, charts, kinetic typography, UI, React-driven layout | **Remotion** |
| Designed motion piece, CSS/GSAP animation, HTML canvas | **HyperFrames** |
| Existing footage, edit/sound/design | **FFmpeg** |
| Live-action with no motion graphics | **FFmpeg only** |
| Narration / voiceover needs captions | add **Whisper** |

Mixing is normal: Remotion renders the graphics, FFmpeg muxes the graphics over
footage and the audio. See `motion-graphics` for the graphics side.

## Run it

```bash
./scripts/setup.sh                        # once per machine
./scripts/run_pipeline.py projects/<slug> # full run, stage by stage
./scripts/run_pipeline.py projects/<slug> --stages script,storyboard,render
```

`run_pipeline.py` is the portable entry point — a plain Python script with no
Claude Code dependency. Any harness can call it.

## Stage contract

Each stage reads the previous stage's artifact and writes its own into
`projects/<slug>/`:

| Stage | Reads | Writes |
| --- | --- | --- |
| research | — | `research/trends/<slug>.md`, `research/references/<slug>.md` |
| concept | research | `brief.md` |
| script | brief | `script.md` |
| storyboard | script | `storyboard.md`, `timeline.json` |
| assets | storyboard | `assets.json` (with provenance) |
| composition | timeline | `src/remotion/*.tsx` or `src/hyperframes/*.html` |
| audio | composition | `audio.json` |
| captions | audio | `captions.srt`, `captions.vtt` |
| render | composition + captions | `output/<slug>/final.mp4` |
| qa | final.mp4 | `qa-report.json` |
| export | qa-report.json | `output/<slug>/final.mp4` + `.json` sidecar |

Templates for brief, storyboard, timeline, render config and QA checklist live in
`assets/templates/`.

## Rules

1. **Never skip RESEARCH.** Unsourced claims on screen are a governance violation.
2. **Record provenance** for every asset in `assets.json`. Unlicensed media is not
   usable — see `governance.md`.
3. **QA gates export.** A video is `EXPORTED` only when `scripts/qa.py` passes.
4. **Verify with FFprobe**, never with the renderer's exit code.
5. Do not re-run a stage whose artifact already exists unless asked.
