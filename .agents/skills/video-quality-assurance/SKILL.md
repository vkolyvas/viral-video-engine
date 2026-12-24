---
name: video-quality-assurance
description: Validate a rendered video before export - resolution, frame rate, duration, codecs, loudness, decode integrity. Use after any render, before publishing.
version: 0.1.0
---

# Video Quality Assurance

FFprobe is the source of truth. The renderer's exit code is not.

## Run the gate

```bash
scripts/qa.py output/<slug>/final.mp4 --profile vertical-9x16 --expect-duration 15.0
```

Exit code 0 = pass, 1 = fail. Writes a report:

```bash
scripts/qa.py output/<slug>/final.mp4 --profile vertical-9x16 --report projects/<slug>/qa-report.json
```

## Checks performed

| Check | Pass condition |
| --- | --- |
| File exists and is non-empty | > 0 bytes |
| Video stream present | exactly one video stream |
| Resolution | matches the profile |
| Frame rate | exactly the profile FPS (not "about") |
| Duration | within tolerance of the expected value |
| Video codec | H.264 (`h264`) |
| Pixel format | `yuv420p` |
| Audio stream present | exactly one audio stream |
| Audio codec | AAC |
| Sample rate | 48 kHz |
| Loudness | integrated ≈ -14 LUFS (integrated check, tolerance ±2) |
| Full decode | `ffmpeg -v error -i file -f null -` produces no errors |
| Caption sync | if `--srt` given, cues are ordered and non-zero-length |

A failed loudness check on a silent video is a failure — a video with no audio
stream or pure silence is not deliverable.

## Manual review

Automated checks do not catch these. Look at the actual frames.

```bash
scripts/qa.py output/<slug>/final.mp4 --profile vertical-9x16 --frames 3   # extract stills
```

Then read the extracted PNGs and confirm:

1. No text in the platform-UI safe areas (see `short-form-video-creation`).
2. Nothing is cut off at the frame edges.
3. Caption text is legible against every background it passes over.
4. The first frame is not a black frame or a blank title card.
5. Hook lands in the first 3 seconds.

## Report

`qa-report.json` records every measured value, not just pass/fail — so a later
run can be compared against it:

```json
{
  "file": "output/sample-vertical/final.mp4",
  "profile": "vertical-9x16",
  "measured": {
    "width": 1080, "height": 1920, "fps": 30.0,
    "duration": 15.0, "video_codec": "h264", "pix_fmt": "yuv420p",
    "audio_codec": "aac", "sample_rate": 48000, "lufs": -14.2
  },
  "checks": [{"name": "resolution", "expected": "1080x1920", "actual": "1080x1920", "pass": true}],
  "pass": true
}
```

## The export gate

A video may be marked `EXPORTED` only when every check passes and the manual
review is done. `scripts/run_pipeline.py` enforces this: the export stage refuses
to run if the QA report is missing or failing.
