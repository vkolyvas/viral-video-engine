---
name: motion-graphics
description: Build animated scenes with Remotion or HyperFrames - kinetic text, charts, shapes, transitions. Use when asked for motion graphics, animated text, titles, or a visual scene.
version: 0.1.0
---

# Motion Graphics

Two engines. Pick by shape of the shot, not by preference.

| Need | Engine |
| --- | --- |
| React components, data-driven charts, layout from props, captions overlay | **Remotion** (`src/remotion/`) |
| CSS/GSAP animation, HTML layout, design-tool-like motion | **HyperFrames** (`src/hyperframes/`) |

Both render deterministically to frames. Both use the same project config for
resolution and FPS — keep one source of truth (`projects/<slug>/project.json`).

## Remotion

```bash
npm run studio                                   # live preview at :3000
npm run compositions                            # list registered compositions
npm run render:sample                           # render the sample
npx remotion render src/remotion/index.ts MyComp out.mp4 --props='{"title":"Hi"}'
```

Rules that matter:
- Register every composition in `src/remotion/index.ts` via `registerRoot`.
- FPS and resolution come from `calculateMetadata` or the composition config —
  never hardcode `1920` if the profile says otherwise.
- Animate with `useCurrentFrame()` / `interpolate()` / `spring()`. CSS keyframes
  with wall-clock time do not sync to the render clock.
- Use `@remotion/fonts`/`@remotion/google-fonts` for web fonts so the renderer
  waits for them; local fonts in `assets/fonts/` are safer offline.
- `<Sequence from={n} durationInFrames={m}>` for timing. One scene per sequence.
- Prefer `staticFile()` for local assets and `delayRender()` for anything async.

## HyperFrames

```bash
npx hyperframes init <dir> --skip-skills
npx hyperframes lint          # after the first pass and after structural edits
npx hyperframes check --json  # the gate: lint, runtime, layout, contrast
npx hyperframes snapshot --at 0,2,4   # read the PNGs — this is how you see it
npx hyperframes render --quality delivery -o out.mp4
```

Rules that matter:
- `lint` first, then `check`. A lint error suppresses the layout and contrast
  audits, so "0 samples" means nothing was checked.
- Look at `snapshot` PNGs before rendering. Passing checks is not a reason to
  render.
- A 3s+ video with no visible change fails `sweep_static` — motion is required.

## Bridging the two

Render the graphics to a transparent or opaque MP4, then composite with FFmpeg:

```bash
scripts/ffmpeg_ops.py overlay --base footage.mp4 --overlay graphics.mp4 \
    --out output/composite.mp4 --mode screen
```

Use the `remotion-to-hyperframes` skill (from the HyperFrames plugin) when
migrating an existing Remotion scene to HyperFrames.

## Accessibility and legibility

- Minimum 48px text at 1080x1920 — below that it is unreadable on a phone.
- Contrast ratio >= 4.5:1 for body text. HyperFrames `check` reports a
  `suggestedColor` on failure.
- Never put critical text inside the bottom 20% of a vertical frame — platform UI
  covers it.
