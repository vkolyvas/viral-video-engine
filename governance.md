# Governance

Rules that bind every agent working in this repository.

## 1. Media provenance and licensing

Every media file used in a render must be traceable to an entry in
`projects/<slug>/assets.json`:

```json
{
  "path": "assets/footage/clip01.mp4",
  "source": "yt-dlp:https://www.youtube.com/watch?v=...",
  "license": "CC-BY-4.0",
  "attribution": "Creator Name",
  "retrieved": "2026-12-24",
  "usage": "reference-only, not redistributed"
}
```

- Only use media whose licence permits the intended use (commercial, monetised,
  redistributed) or that the user supplied themselves.
- A "reference" clip used for style or timing must not be redistributed in the output.
- Stock assets shipped in `assets/` must carry their licence text in
  `assets/<type>/LICENSES.md`.
- Fonts: only ship fonts whose licence permits embedding in video (SIL OFL, Apache 2.0,
  or the user's own). The fetch script records the licence and the source URL.
- Voice models: Piper voices are fetched, not committed. Record the voice name and
  its licence in `assets/voices/LICENSES.md` before shipping a render that uses it.

## 2. Acquisition limits

`yt-dlp` is for **authorised** acquisition only.

Never:
- bypass DRM, encryption, paywalls, authentication or access controls;
- use `--cookies-from-browser` against an account the user has not authorised;
- download content from a platform the user is not entitled to access.

Always:
- respect the platform's terms of service;
- prefer official download links and API exports over scraping;
- record the source URL and retrieval date for every acquired file;
- stop and ask when authorisation is unclear.

## 3. AI content disclosure

- Do not fabricate a person's endorsement, quote, or likeness.
- Do not generate a synthetic likeness of a real individual without explicit written
  authorisation from that person.
- If the output contains AI-generated voice, image, or likeness, record it in
  `projects/<slug>/assets.json` under `ai_generated`, and apply the platform's
  disclosure requirement when publishing.

## 4. Claims and statistics

- Numbers shown on screen must be traceable to a source recorded in
  `research/references/`.
- Do not fabricate engagement metrics, view counts, or "viral" performance data.
  Trend analysis reports observations and confidence, not invented statistics.

## 5. Copyright in output

- Verify that music, fonts, footage, and imagery are licensed for embedding and
  redistribution before export.
- A clip of another video in the final output requires a fair-use/licence analysis
  recorded in the project folder; default is **not** to include it.

## 6. Secrets

- API keys live in `.env` (gitignored). Never commit credentials, tokens, or
  `hosts.yml` files.
- Prefer local tools so that no key is required for the default pipeline.

## 7. Repository hygiene

- `output/`, `assets/footage/`, `assets/music/` and all binary media stay untracked.
- Pin dependency versions. Record what was verified in `docs/VERSIONS.md`.
- If an installation step fails, document the blocker — do not silently skip it
  and do not claim a tool works when it was not verified.

## 8. Quality gate

A video may only be marked `EXPORTED` when `scripts/qa.py` reports all checks
passing: resolution, frame rate, duration, video codec, audio codec, loudness, and
a decodable full pass. See `assets/templates/qa-checklist.md`.
