# Setup

## Linux (Ubuntu / Debian)

```bash
sudo apt-get update
sudo apt-get install -y ffmpeg espeak-ng fonts-lato git curl
# node 22.19+ — see https://nodejs.org for the installer
```

Then:

```bash
./scripts/setup.sh
source .venv/bin/activate
```

`setup.sh` installs Piper and downloads the `en_US-lessac-medium` voice (63 MB)
into `assets/voices/`. The model is not committed to Git.

## macOS

```bash
brew install ffmpeg espeak-ng node
# Lato: brew install --cask font-lato
./scripts/setup.sh
source .venv/bin/activate
```

`scripts/setup.sh` uses `apt-get` only for the checks it prints — it does not
install system packages itself. Install them with your package manager first.

## Windows

Use WSL2 with the Linux instructions. The pipeline shells out to `ffmpeg`,
`ffprobe`, `npx` and `python3`; there is no native Windows path.

## What setup.sh does

1. Verifies `ffmpeg`, `ffprobe`, `node`, `npm`, `python3` and `git` are on PATH.
2. Warns if `espeak-ng` is missing (the fallback TTS only).
3. Creates `.venv` and installs torch (CPU wheel), whisper, yt-dlp, piper and pytest.
4. Downloads the Piper voice `en_US-lessac-medium` into `assets/voices/`.
5. Runs `npm install` for Remotion, HyperFrames and GSAP.
6. Installs the official Remotion agent skills via `npx skills add remotion-dev/skills`.
7. Adds the HyperFrames Claude Code plugin marketplace and installs the plugin.
8. Re-verifies every tool it installed and prints the versions.

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `torch` install is 2.5 GB | the default PyPI wheel pulls CUDA | `setup.sh` uses `--index-url https://download.pytorch.org/whl/cpu`; if you installed manually, uninstall and reinstall from that index |
| `npm install` warns about blocked install scripts | npm blocks postinstall by default | `npm install-scripts approve esbuild && npm rebuild esbuild` |
| `remotion render` downloads a browser on first use | it fetches Chrome Headless Shell (~100 MB) | this is expected on first run and is cached |
| HyperFrames plugin skills are missing | the plugin needs a restart | restart Claude Code, then `ls .claude/skills/` |
| `espeak-ng: command not found` | the TTS package is missing | `sudo apt-get install -y espeak-ng` |
| `voice en_US-lessac-medium not found` | the Piper voice was not downloaded | `python3 -m piper.download_voices --download-dir assets/voices en_US-lessac-medium` |
| The voiceover sounds flat | Piper's natural pace is slower than the storyboard expects | raise `--length-scale` (1.5 is the sample's setting) |
| Whisper is very slow | no GPU on this host | use `--model base` for iteration, `small` for the final transcript |
| The sample renders with the wrong font | Lato is not installed | `sudo apt-get install -y fonts-lato` |
| `scripts/qa.py` fails the loudness check | the audio was normalised to another target | run the `audio` stage, or pass `--target-lufs` |

## Verifying the installation

```bash
ffmpeg -version && ffprobe -version
node --version && npx remotion versions
npx hyperframes --version
source .venv/bin/activate && whisper --help && yt-dlp --version
ls .agents/skills/            # 14 Remotion skills + 8 project skills
ls .claude/skills/            # the same, symlinked for Claude Code
```

## Uninstalling

```bash
rm -rf .venv node_modules
rm ~/.cache/whisper           # optional: the Whisper model cache
rm ~/.cache/hyperframes       # optional: the headless browser
```
