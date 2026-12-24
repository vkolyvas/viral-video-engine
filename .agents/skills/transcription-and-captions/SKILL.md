---
name: transcription-and-captions
description: Transcribe audio with Whisper and produce SRT/VTT subtitles with word-level timestamps. Use for voiceover captioning, subtitles, or transcript extraction.
version: 0.1.0
---

# Transcription and Captions

Whisper handles transcription, timestamps and subtitle export. FFmpeg burns them in.

## Transcribe

```bash
scripts/transcribe.py audio.mp3 --out-dir projects/<slug> --model base --language en
```

Outputs in the target directory:
- `captions.srt` — subtitle format, for burn-in and for platforms that accept it
- `captions.vtt` — WebVTT, for HTML5 `<track>`
- `captions.json` — full segment + word timestamps, for styling

Flags: `--model tiny|base|small|medium|large` (default `base`), `--language en`
(auto-detect if omitted), `--word-timestamps`, `--task transcribe|translate`,
`--output-format srt,vtt,json`.

**Model choice on CPU.** This host has no GPU: `base` is roughly real-time,
`small` is ~3x slower, `large` is impractical. Use `tiny` for smoke tests.

The model downloads once to `~/.cache/whisper` (~75 MB for `base`) and is reused.

## Word timestamps

`--word-timestamps` gives per-word timing inside each segment. Use it when:

- captions need to highlight the current word (karaoke style, common in short form);
- captions must sync tightly to fast speech;
- you are cutting video on word boundaries.

```bash
scripts/transcribe.py vo.wav --out-dir tmp --word-timestamps
```

`captions.json` then carries `segments[].words[]` with `start`/`end`/`word`.

## Burn in

```bash
scripts/ffmpeg_ops.py captions --in video.mp4 --srt tmp/captions.srt --out out.mp4
```

Burn-in style: bottom centre for 16:9, upper-middle for 9:16 (the bottom 20% of a
vertical frame is covered by platform UI).

For a styled look, render the captions as a transparent overlay with Remotion
(`@remotion/captions` has `parseSrt`, `serializeSrt` and a `TikTokStyle` caption
component) and composite with `ffmpeg_ops.py overlay --mode screen`. That gives
per-word highlight without fighting FFmpeg's `subtitles` filter escaping.

## Quality

- Whisper hallucinates on silence and music-only passages. Pass `--language` and
  use `--initial_prompt` with proper nouns to improve accuracy.
- Check the transcript against the script before publishing — Whisper gets names
  wrong often enough to be embarrassing.
- A caption file with overlapping or zero-length cues is a bug. `scripts/qa.py`
  checks cue ordering and duration.

## Multilingual

`--language` accepts Whisper's full code list (99 languages). For non-English
output, render burned-in captions in the target language via
`--task translate` (English audio to English text) or transcribe with the source
language and translate separately.
