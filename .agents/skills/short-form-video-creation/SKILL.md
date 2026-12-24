---
name: short-form-video-creation
description: Produce 9:16, 1:1 and 16:9 videos for TikTok, Reels and Shorts. Use for any short-form delivery with platform-specific framing, pacing and captions.
version: 0.1.0
---

# Short-Form Video Creation

## Profiles

Defined in `projects/<slug>/project.json`, applied by the renderer:

| Profile | Resolution | FPS | Typical use |
| --- | --- | --- | --- |
| `vertical-9x16` | 1080×1920 | 30 | TikTok, Reels, Shorts (default) |
| `square-1x1` | 1080×1080 | 30 | Feed posts |
| `horizontal-16x9` | 1920×1080 | 30 | YouTube |

Resolution and FPS are configurable — the profile is a default, not a constraint.
Changing FPS changes the frame count, so durations must be expressed in frames,
not seconds, when the timing matters.

## Safe area

Platform UI covers parts of the frame. On 9:16:

- **Top ~10%** — status bar, channel name.
- **Bottom ~20%** — caption field, buttons. **Never** put text here.
- **Right ~12%** — action buttons.

Keep all essential text inside the middle 80% horizontally and between 15% and 78%
vertically. In Remotion, wrap content in a `SafeArea` component rather than
eyeballing offsets.

## The first 3 seconds

- The hook is a **specific** claim or a **visual change** — not an intro logo.
- No logo before the hook. Brand at the end, or as a persistent small mark.
- Movement in frame 1. A static opening frame loses the scroll.
- If there is speech, the first caption must land in the first 0.5s.

## Pacing

| Element | Target |
| --- | --- |
| Cut frequency | 0.8-1.5s average shot for high-energy; 2-3s for narration |
| Caption chunks | ≤ 7 words, 2 lines max |
| Total length | 15-45s is the tested range; longer needs a new hook every 8-10s |
| Text size | ≥ 48px at 1080×1920 |

## Captions

Captions are not optional in short form — many viewers watch muted.

- Burn them in, centred, in the safe area.
- Style: heavy weight, high contrast, subtle background box or stroke.
- One idea per caption. Re-trigger on every new sentence.
- Sync to speech, not to scene cuts.

```bash
scripts/transcribe.py vo.wav --out-dir tmp --word-timestamps
scripts/ffmpeg_ops.py captions --in video.mp4 --srt tmp/captions.srt --out out.mp4
```

## Audio

- Loudness target: **-14 LUFS** integrated, true peak ≤ -1.5 dBTP.
- Voiceover is the priority bed. Music sits ~12-18 dB under speech.
- FFmpeg `loudnorm` does this in one pass (`scripts/ffmpeg_ops.py normalize`).

## Delivery checklist

Before export, confirm with `scripts/qa.py`:

- resolution matches the profile
- frame rate is exactly the profile FPS
- duration is within the target range
- audio present, at target loudness
- no text in the platform-UI safe areas
- full decode passes
