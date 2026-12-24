---
name: ffmpeg-processing
description: Cut, trim, concat, mix, normalise, transcode and mux media with FFmpeg. Use for any media processing task - trimming clips, merging audio, converting formats, burning captions.
version: 0.1.0
---

# FFmpeg Processing

FFmpeg owns every media operation that is not a graphic composition.

Use `scripts/ffmpeg_ops.py` rather than hand-writing filter graphs — it wraps the
common cases, validates inputs, and keeps filter syntax in one place.

```bash
scripts/ffmpeg_ops.py probe video.mp4                  # stream metadata as JSON
scripts/ffmpeg_ops.py trim  --in a.mp4 --start 2.0 --duration 5 --out b.mp4
scripts/ffmpeg_ops.py concat --inputs a.mp4 b.mp4 --out joined.mp4
scripts/ffmpeg_ops.py mix   --inputs music.mp3 vo.wav --out mix.wav
scripts/ffmpeg_ops.py normalize --in mix.wav --out loud.wav   # EBU R128
scripts/ffmpeg_ops.py overlay --base footage.mp4 --overlay gfx.mp4 --out comp.mp4
scripts/ffmpeg_ops.py captions --in video.mp4 --srt caps.srt --out captioned.mp4
scripts/ffmpeg_ops.py transcode --in video.mp4 --out web.mp4 --preset slow
```

## The rules that break renders

**Re-encode everything that joins.** Stream copy (`-c copy`) only works when the
codec, resolution, pixel format and timebase match exactly. When you concatenate
mixed sources, re-encode.

```bash
# broken: -c copy across mismatched sources
# correct: normalise first, then concat
ffmpeg -i a.mp4 -i b.mp4 -filter_complex \
  "[0:v]scale=1080:1920,fps=30,setsar=1[v0];[1:v]scale=1080:1920,fps=30,setsar=1[v1];\
   [v0][v1]concat=n=2:v=1:a=0[v]" -map "[v]" -c:v libx264 -crf 18 -preset medium out.mp4
```

**Always set `setsar=1`.** Mixed SAR is the most common cause of a final video
that looks stretched on one platform and not another.

**Set `-pix_fmt yuv420p`.** `yuv444p` plays as a green/grey mess on iOS and many
browsers.

**Audio:** AAC 48 kHz stereo, `-ar 48000`. Normalise to -14 LUFS (platform
target) with loudnorm, not to 0 dB.

```bash
ffmpeg -i in.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -ac 2 out.wav
```

## Escape hatches

Filter graphs for anything the wrapper doesn't cover. When writing one by hand:

- Put filters in a `filter_complex` string, map explicitly with `-map`.
- Use `-shortest` when audio and video lengths differ, or the output hangs.
- `-y` to overwrite, but never write over a source file — write to a new path.
- Add `-hide_banner -loglevel error` in scripts so output stays parseable.

## Verification

After any operation, re-probe the output. Do not trust the exit code alone.

```bash
scripts/ffmpeg_ops.py probe out.mp4
ffmpeg -v error -i out.mp4 -f null -   # full decode, reports real errors
```

A file that exists is not a file that decodes. `scripts/qa.py` runs the full
decode check as part of the export gate.
