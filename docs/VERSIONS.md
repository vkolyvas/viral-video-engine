# Versions

Everything verified on **2026-12-24** on Ubuntu 24.04.5 LTS (x86_64), CPU only.

## System

| Tool | Version | Source |
| --- | --- | --- |
| OS | Ubuntu 24.04.5 LTS (noble) | — |
| Kernel | 6.8.0-155-generic | — |
| FFmpeg / FFprobe | 6.1.1-3ubuntu5 | preinstalled; encoders `libx264`, `aac` present |
| Node.js | 22.23.4 | preinstalled |
| npm | 12.2.1 | preinstalled |
| Python | 3.12.3 | preinstalled (system); project venv at `.venv` |
| espeak-ng | 1.51 | `sudo apt-get install espeak-ng` |
| Git | 2.43.0 | preinstalled |
| gh | 2.107.0 | preinstalled |
| Chrome Headless Shell | 158.0.8127.107 | fetched by `npx hyperframes browser ensure` |

## Python (`.venv`, pinned in `requirements.txt`)

| Package | Version | Notes |
| --- | --- | --- |
| torch | 2.16.0+cpu | CPU-only index; the default PyPI wheel is ~2.5 GB with CUDA |
| openai-whisper | 20250625 | `--model small` used for the sample (461 MB, cached in `~/.cache/whisper`) |
| piper-tts | 1.8.0 | local neural TTS; voice `en_US-lessac-medium` (63 MB) in `assets/voices/` |
| yt-dlp | 2026.12.12 | latest stable at install time |
| pytest | 9.2.0 | |
| numpy | 2.5.5 | pulled in by whisper |

No GPU on this host — Whisper runs on CPU. `base` transcribes the 13s sample in
~21s, `small` in ~43s. `medium` and `large` are impractical.

## Node (pinned exactly in `package.json`)

| Package | Version |
| --- | --- |
| remotion | 4.0.551 |
| @remotion/cli, renderer, player, captions, bundler, media-utils, shapes, paths, noise, transitions, google-fonts | 4.0.551 |
| react / react-dom | 19.3.1 |
| hyperframes | 0.10.69 |
| gsap | 3.15.0 (vendored to `src/hyperframes/assets/gsap.min.js` so renders need no CDN) |
| typescript | 5.9.3 |
| @types/react | 19.3.4 |
| @types/react-dom | 19.3.0 |

`package-lock.json` pins the full tree.

## Agent skills

| Skill set | Version | Install |
| --- | --- | --- |
| remotion-dev/skills | 4.0.551 | `npx skills add remotion-dev/skills` — 14 skills in `.agents/skills/` |
| heygen-com/hyperframes | 0.10.69 | `claude plugin marketplace add heygen-com/hyperframes` then `claude plugin install hyperframes@hyperframes` |

The Remotion skills install into `.agents/skills/` and symlink into `.claude/skills/`
automatically. The 8 project skills in `.agents/skills/` follow the same layout.

## Fonts

The sample renders with **Lato** (SIL Open Font License), installed system-wide
(`fonts-lato` on Ubuntu). Remotion resolves it from the system font set, so the
sample needs that package installed — no font files are committed.

## Re-pinning

```bash
.venv/bin/pip list --format=freeze > /tmp/freeze.txt
npm outdated
```

Update `requirements.txt` and `package.json` together, then re-run
`./scripts/setup.sh` and the test suite.
