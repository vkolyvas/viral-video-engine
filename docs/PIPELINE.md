# Pipeline Reference

Every stage reads the previous stage's artifact and writes its own. A stage that
finds its artifact already present is skipped by the orchestrator's default flow —
re-running it is a no-op unless you force it.

```bash
python3 scripts/run_pipeline.py <slug>                 # every stage
python3 scripts/run_pipeline.py <slug> --from captions --to export
python3 scripts/run_pipeline.py <slug> --stages script,storyboard,render
```

Exit code 0 = every stage passed. A stage failure exits 1 and prints what to fix.

## Stages

| # | Stage | Reads | Writes | Tool |
| --- | --- | --- | --- | --- |
| 1 | `research` | — | `research/trends/<slug>.md`, `research/references/<slug>.md` | agent |
| 2 | `concept` | research | `projects/<slug>/brief.md` | agent |
| 3 | `script` | brief | `projects/<slug>/script.md` | agent |
| 4 | `storyboard` | script | `storyboard.md`, `timeline.json` | agent |
| 5 | `assets` | storyboard | `assets.json` (with provenance) | agent + `scripts/acquire.py` |
| 6 | `composition` | timeline | `src/remotion/*.tsx`, `src/remotion/scenes/*.json`, `src/hyperframes/**` | agent |
| 7 | `audio` | composition | `projects/<slug>/audio/mix.wav` | FFmpeg |
| 8 | `captions` | audio | `captions.srt`, `captions.vtt`, `captions.json` | Whisper |
| 9 | `render` | composition + captions | `output/<slug>/final.mp4` | Remotion + HyperFrames + FFmpeg |
| 10 | `qa` | final.mp4 | `projects/<slug>/qa-report.json` | FFprobe |
| 11 | `export` | qa-report.json | `output/<slug>/final.mp4` + `final.json` | — |

Stages 1-6 are authoring stages: the pipeline gates on their artifacts and refuses
to proceed without them. It does not generate prose for you.

## Stage details

### research
Requires both `research/trends/<slug>.md` and `research/references/<slug>.md`.
The trends file must cite every observation; unsourced claims are a governance
violation. See the `viral-trend-analysis` skill.

### concept
Requires `brief.md`. The brief states the hook, the promise, the proof and the
pattern basis. Template: `assets/templates/brief.md`.

### script
Requires `script.md`. The voiceover lines live in a fenced block so
`scripts/tts.py --file` can read them without speaking the prose.

### storyboard
Requires `storyboard.md` and `timeline.json`. The scene durations in
`timeline.json` must sum to `duration_in_frames` in `project.json` — the stage
fails with both numbers if they disagree.

### assets
Requires `assets.json`. Every entry needs `path`, `source` and `license`;
`scripts/acquire.py download` writes the entry for you so it cannot be forgotten.

### composition
Requires the Remotion entry named in `project.json` (`render.entry`) to exist.
This is where you author the scenes.

### audio
Requires `audio.voiceover` in `project.json`. Mixes the voiceover with
`audio.music` (music at `audio.music_gain_db` under the voice), then normalises
the result to `audio.target_lufs` with a two-pass EBU R128 loudnorm.

### captions
Requires `audio.voiceover`. Runs Whisper with `--word-timestamps` and writes
`captions.srt`, `captions.vtt` and `captions.json`. `captions.initial_prompt`
biases the decoder — keep it to a short phrase, because a long prompt merges
the cues into one.

### render
1. `npx remotion render` → `output/<slug>/render.mov` (ProRes 4444 when a
   background is set, so the text layer carries alpha).
2. If `render.background` is set, FFmpeg overlays the text layer on the
   background and muxes the audio bed → `output/<slug>/composite.mp4`.
3. FFmpeg muxes the audio bed and burns the captions → `output/<slug>/final.mp4`.

### qa
Runs `scripts/qa.py`. Checks resolution, frame rate, duration, video codec, pixel
format, audio codec, sample rate, loudness, a full decode pass, caption sanity,
and that the captions are actually burned into the pixels — an SRT on disk proves
nothing. Writes `qa-report.json` with every measured value.

### export
Refuses to run unless `qa-report.json` exists and reports `pass: true`. Writes
`output/<slug>/final.json` — the metadata sidecar.

## Formats

| Profile | Resolution | FPS |
| --- | --- | --- |
| `vertical-9x16` | 1080x1920 | 30 |
| `square-1x1` | 1080x1080 | 30 |
| `horizontal-16x9` | 1920x1080 | 30 |

Resolution and FPS are configurable per project. `scripts/qa.py` validates against
the profile the project declares, so a project can deviate deliberately — but then
the profile has to match, or QA fails.

## Adding a composition

1. Write the scenes as JSON in `src/remotion/scenes/<slug>.json`.
2. Register a `<Composition>` in `src/remotion/Root.tsx` with the scene list as
   `defaultProps`.
3. Point `render.composition` and `render.entry` at it in `project.json`.

The `SampleVertical` component renders four scene types — `title`, `list`,
`stats`, `close`. Add a case in `src/remotion/SampleVertical.tsx` for a new one.
