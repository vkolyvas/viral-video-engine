# Memory

Durable notes for future sessions. Only keep facts that stay true across runs.
Session-specific state belongs in `projects/<slug>/`.

## Environment (verified 2026-12-24, Ubuntu 24.04 x86_64)

- No GPU. Whisper runs CPU-only — use `tiny`/`base` models, not `large`.
- FFmpeg 6.1.1 and FFprobe are preinstalled with `libx264` + `aac`. No install needed.
- Node 22.23.4, npm 12.2.1, Python 3.12.3.
- GitHub account: `vkolyvas`, git author email `vkolyvas@gmail.com`.
  `gh` has a stale second account `sthenoscloud` in hosts.yml — it is inactive and
  does not affect the active token, but `gh auth status` always reports it as an error.

## Decisions

- **Skills are canonical in `.agents/skills/`**, with `.claude/skills/` holding links.
  Rationale: `.agents/skills/` is the cross-harness convention (Codex/OpenClaw/Hermes
  read it directly); Claude Code discovers `.claude/skills/`. One source of truth.
- **Python deps live in `.venv`**, not system pip. Whisper + torch are heavy and
  CPU-only; isolating them keeps the host clean and makes the install reproducible.
- **FFprobe is the source of truth for QA.** Never assert a render's properties from
  the render command's exit code alone.
- **Short-form default is 1080x1920 @ 30fps, H.264 + AAC.** Matches TikTok/Reels/Shorts.
- **Piper is the TTS, espeak-ng is the fallback.** Piper (`en_US-ryan-high`, 120 MB in
  `assets/voices/`) sounds human; espeak-ng is robotic. Piper's `--length-scale` is the
  speed knob — 1.8 is the sample's setting and lands the lines on the storyboard beats.

## Gotchas

- Remotion's renderer downloads Chrome Headless Shell on first use. Needs network and
  ~300 MB. Budget for it in setup, and it caches under `node_modules/.cache`.
- `npx remotion render` requires the composition to be registered in `Root.tsx` /
  the `remotion.config.ts` entry point, or passed via `--props`.
- `openai-whisper` pulls CUDA torch by default; install torch from
  `https://download.pytorch.org/whl/cpu` first to keep the download ~200 MB instead of ~2.5 GB.
- Whisper writes its model cache to `~/.cache/whisper` — not inside the repo.
- The HyperFrames Claude plugin requires a Claude Code restart to appear. Verify skills
  with `ls .claude/skills/` after restarting.
- libass scales `MarginV` roughly 10x at 1080x1920. `MarginV=120` pushes burned-in
  captions off the frame entirely; 60 lands them in the 9:16 safe area.
- `anullsrc` as a concat input is infinite — ffmpeg never reaches EOF and the render
  hangs. Bound it with `-t <duration>`. `ffmpeg_ops.run` and the pipeline's `_run` now
  time out (900 s / 1800 s) and SIGKILL the child, so a hang cannot spin a core
  flat indefinitely again.
- Piper reads text from stdin, and one utterance per line is the reliable way to make it
  pause between lines.
- Whisper's `--initial_prompt` merges cues if it is long: a prompt of six sentences
  turned six cues into four. A short phrase ("Your turn.") fixed one misheard line
  without touching the others.
- Piper samples its generation noise, so the same text renders differently every run
  (13.47s to 14.11s for the sample script). `--noise-scale 0 --noise-w-scale 0` makes
  it byte-identical; `scripts/tts.py` defaults to that so the committed transcript
  matches the audio.

## Open items

- (none open)
