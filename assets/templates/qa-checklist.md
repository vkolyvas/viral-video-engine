# QA Checklist — <title>

Run `scripts/qa.py` first, then work through the manual items.

## Automated (scripts/qa.py)

- [ ] File exists, non-empty
- [ ] Video stream present
- [ ] Resolution matches the profile (1080x1920 / 1080x1080 / 1920x1080)
- [ ] Frame rate is exactly the profile FPS
- [ ] Duration within 0.5s of the expected value
- [ ] Video codec h264
- [ ] Pixel format yuv420p
- [ ] Audio stream present
- [ ] Audio codec aac, 48 kHz
- [ ] Loudness within +/-2 LUFS of -14
- [ ] Full decode passes with no errors
- [ ] Captions (if any): ordered, no zero-length cues

## Manual (read the extracted stills)

- [ ] No text in the platform-UI safe areas (top 10%, bottom 20%, right 12%)
- [ ] Nothing cut off at the frame edges
- [ ] Caption text legible against every background it crosses
- [ ] First frame is not black or a blank title card
- [ ] Hook lands within the first 3 seconds
- [ ] Spelling of names, brands and figures is correct
- [ ] Every on-screen claim traces to research/references/

## Provenance and licensing

- [ ] Every asset appears in assets.json with a source and licence
- [ ] Fonts embedded in the video are licence-permitted
- [ ] Music licence permits this use
- [ ] No real person's likeness used without written authorisation
- [ ] AI-generated voice/image/lenseness disclosed where the platform requires it

## Export

- [ ] qa-report.json shows pass: true
- [ ] Final MP4 written to output/<slug>/final.mp4
- [ ] Metadata sidecar written
- [ ] Output/ stays untracked in Git
