# Storyboard — Built by Code

Duration: 15.0s at 30fps = 450 frames.

| # | Time | Scene | Engine | Visual | Audio | Caption |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.0-3.0 | hook | remotion | THIS VIDEO / HAS NO EDITOR. (cyan second line) | VO line 1 | This video has no editor. |
| 2 | 3.0-8.5 | pipeline | remotion | 11 stages scroll past, active one cyan + underlined | VO lines 2-3 | Eleven stages, from research to export. |
| 3 | 8.5-12.0 | proof | remotion | 2x2 grid of stat tiles | VO line 4 | One command runs the lot. |
| 4 | 12.0-15.0 | close | remotion | BUILT BY CODE. + repo path + cyan rule | VO lines 5-6 | Built by code. Your turn. |

## Scene notes

### 1. Hook (0.0-3.0) — frames 0-90
- **Engine:** remotion
- **Visual:** two lines at 104px, Lato Black, centred in the safe area.
- **Enter:** `spring` per line, 8-frame stagger; opacity fades in over 6 frames.
- **Exit:** cut to the next scene at frame 90.
- **Text:** `THIS VIDEO` / `HAS NO EDITOR.` (accent cyan on line 2)

### 2. Pipeline (3.0-8.5) — frames 90-255
- **Engine:** remotion
- **Visual:** eleven numbered rows (01-11) in a 150px column that translates up as
  the active index advances. The active row is 92px cyan with a 6px underline;
  the immediate neighbours are 76px at 45% opacity; all others are hidden.
- **Enter:** the column offset changes on a 15-frame cadence.
- **Text:** RESEARCH, CONCEPT, SCRIPT, STORYBOARD, ASSETS, COMPOSITION, AUDIO,
  CAPTIONS, RENDER, QA, EXPORT

### 3. Proof (8.5-12.0) — frames 255-360
- **Engine:** remotion
- **Visual:** 2x2 grid, 900px wide, 28px gap, 28px radius, translucent white
  fill over a 2px translucent border. Value at 60px, label at 26px in cyan.
- **Enter:** each tile springs in on a 7-frame stagger.

### 4. Close (12.0-15.0) — frames 360-450
- **Engine:** remotion
- **Visual:** `BUILT BY CODE.` at 112px, repo path at 40px muted beneath it, a
  260x6px cyan rule that scales in from the centre over 20 frames.

## Background (all scenes)

- **Engine:** hyperframes — `src/hyperframes/`
- 1080x1920, 15s. Two blurred gradient orbs drifting on a 15s sine cycle, a
  violet grid scrolling upward at 192px over the clip, and a light sweep crossing
  left to right every 7.5s, under a vignette.
- Composited under the Remotion layer with FFmpeg using the ProRes 4444 alpha
  channel.

## Safe area

All text inside 15%-78% vertical (192px-1536px) and 10%-88% horizontal.

## Continuity

- Palette: ink `#FFFFFF`, muted `rgba(255,255,255,0.72)`, accent `#22D3EE`
- Type: Lato Black (display), Lato (body)
- Motion: `spring` damping 200, mass 0.5-0.6, stiffness 120-130
