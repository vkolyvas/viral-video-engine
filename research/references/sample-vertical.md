# References — sample-vertical — 2026-12-24

Sources for every factual claim that appears on screen or in the brief.

## Claims made in this video

| Claim | Source | Verification |
| --- | --- | --- |
| The video is 1080x1920 | `projects/sample-vertical/project.json` | Measured from the render by FFprobe — `qa-report.json` |
| The video is 30 FPS | `projects/sample-vertical/project.json` | Measured from the render by FFprobe |
| The video is H.264 | `projects/sample-vertical/project.json` | Measured from the render by FFprobe |
| The pipeline has eleven stages | `src/workflows/pipeline.py` `STAGES` | Counted from the source of truth, and shown on screen |
| The video was composed in code | `src/remotion/`, `src/hyperframes/` | The render pipeline; no editor was used |

No statistics, benchmarks, view counts, engagement rates or third-party
performance figures appear in this video. Every number on screen is a property
of the file being played, measured by `scripts/qa.py`.

## External references

None. No external media, footage, music or images were used.

## Tool versions

See `docs/VERSIONS.md` — recorded so the sample can be reproduced exactly.
