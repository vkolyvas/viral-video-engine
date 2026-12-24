---
name: media-research
description: Source reference media and inspect its metadata with yt-dlp. Use when you need footage, music or a reference clip for a video.
version: 0.1.0
---

# Media Research

Acquire source material the user is entitled to use, and record where it came from.

## Legal boundary — read before running anything

`yt-dlp` here is for **authorised** acquisition only.

Never:
- bypass DRM, encryption, paywalls, authentication or access controls;
- use `--cookies-from-browser` against an account the user has not authorised;
- download from a platform the user is not entitled to access.

Prefer official download links and API exports over scraping. When authorisation is
unclear, stop and ask.

## Inspect metadata (no download)

```bash
scripts/acquire.py metadata "https://www.youtube.com/watch?v=VIDEO_ID"
```

Returns title, duration, uploader, licence, formats — enough to decide whether a
clip is worth taking, without pulling bytes.

## Download

```bash
scripts/acquire.py download "URL" --out assets/footage/clip01.mp4 \
    --max-height 1080 --format "bv*[height<=1080]+ba/b[height<=1080]"
```

Writes the file **and** appends a provenance entry to the project's `assets.json`:

```json
{
  "path": "assets/footage/clip01.mp4",
  "source": "https://...",
  "license": "CC-BY-4.0",
  "attribution": "Creator Name",
  "retrieved": "2026-12-24",
  "usage": "reference-only"
}
```

Provenance is not optional — `governance.md` requires every file in a render to be
traceable. `scripts/acquire.py` writes it automatically so it cannot be forgotten.

## Audio only

```bash
scripts/acquire.py download "URL" --out assets/music/track01.m4a --audio-only
```

## Metadata inspection without a source URL

For files already on disk, probe with FFmpeg instead — no network, no licence
question:

```bash
scripts/ffmpeg_ops.py probe assets/footage/clip01.mp4
```

## Choosing reference material

For a style reference, capture what makes it work rather than the clip itself:
shot length, cut rhythm, caption style, sound design, hook timing. Record those
observations in `research/references/<slug>.md` and build original footage to the
same specification. A reference clip is a specification, not an asset.

## Sourcing music

Licence-clean music that permits monetised video:
- the user's own library;
- CC0 / CC-BY tracks with attribution recorded in `assets/music/LICENSES.md`;
- platform-native libraries (licence covers in-app use only — not re-export).

Never redistribute a track whose licence forbids it. Record every source.
