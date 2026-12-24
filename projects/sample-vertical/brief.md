# Brief — Built by Code

| Field | Value |
| --- | --- |
| Slug | `sample-vertical` |
| Platform | TikTok / Reels / Shorts |
| Aspect | 9:16 vertical |
| Duration | 15s |
| Audience | Developers and technical creators who are curious how AI video is actually built. |

## Hook (first 3 seconds)

"This video has no editor." — a claim the whole video then pays off.

## Promise

The viewer sees the complete production pipeline (eleven stages) and the verified
output specs of the video they are watching.

## Proof

The specs on screen (1080x1920, 30 FPS, H.264, 11 stages) are measured from the
rendered file by FFprobe, not typed in by hand. `projects/sample-vertical/qa-report.json`
holds the measurement.

## Key beats

1. Hook — the video contradicts the viewer's assumption.
2. Mechanism — the eleven pipeline stages, one at a time.
3. Proof — the measured output specs.
4. Close — the repository, and the invitation to run it.

## Pattern basis

No external trend research is claimed for this sample. This is a self-documenting
demo of the engine, so it borrows no published trend findings — see
`research/trends/sample-vertical.md`. The structural choices (hook in frame 1,
one idea per caption, movement throughout) are general short-form conventions,
not sourced claims.

## Call to action

Run `scripts/run_pipeline.py` on your own project.

## Constraints

- 1080x1920 @ 30fps, H.264 + AAC, -14 LUFS
- Text minimum 48px at 1080x1920 — the composition uses 60-112px
- No text in the platform-UI safe areas (top 10%, bottom 20%, right 12%)
- Every asset generated locally and recorded in `assets.json`
