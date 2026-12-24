#!/usr/bin/env bash
# One-time setup for the video production engine.
#   ./scripts/setup.sh
#
# Installs: Python venv (whisper, yt-dlp, pytest), Node deps (remotion,
# hyperframes, gsap), the official Remotion agent skills, and the HyperFrames
# Claude Code plugin. Verifies everything it installed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '\n\033[1;36m==> %s\033[0m\n' "$1"; }
warn() { printf '\033[1;33m[warn]\033[0m %s\n' "$1"; }
die() { printf '\033[1;31m[fail]\033[0m %s\n' "$1" >&2; exit 1; }

# --- system dependencies ---------------------------------------------------
say "Checking system tools"
for tool in ffmpeg ffprobe node npm python3 git; do
  command -v "$tool" >/dev/null 2>&1 || die "$tool is required but not installed"
  printf '  %-10s %s\n' "$tool" "$("$tool" --version 2>&1 | head -1)"
done

if ! command -v espeak-ng >/dev/null 2>&1; then
  warn "espeak-ng not found — the sample voiceover will not build."
  warn "  Ubuntu/Debian: sudo apt-get install -y espeak-ng"
  warn "  macOS:         brew install espeak-ng"
fi

# --- python ----------------------------------------------------------------
say "Creating the Python virtualenv (.venv)"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install --quiet --upgrade pip setuptools wheel

say "Installing torch (CPU build) — this is the slow step"
.venv/bin/pip install --quiet --index-url https://download.pytorch.org/whl/cpu torch==2.16.0+cpu

say "Installing whisper, yt-dlp, piper and pytest"
.venv/bin/pip install --quiet -r requirements.txt

say "Downloading the Piper voice for the sample voiceover"
mkdir -p assets/voices
.venv/bin/python -m piper.download_voices --download-dir assets/voices en_US-lessac-medium \
  || warn "could not download the voice — the sample voiceover will not build"

# --- node ------------------------------------------------------------------
say "Installing Node dependencies"
if ! npm install --no-audit --no-fund; then
  # npm blocks postinstall scripts by default in newer versions; esbuild needs it.
  npm install --no-audit --no-fund --allow-scripts || die "npm install failed"
fi

# --- agent skills ----------------------------------------------------------
say "Installing the official Remotion agent skills"
if [ ! -d .agents/skills/remotion-best-practices ]; then
  npx --yes skills add remotion-dev/skills || warn "could not install the Remotion skills"
else
  echo "  already present"
fi

say "Installing the HyperFrames Claude Code plugin"
if command -v claude >/dev/null 2>&1; then
  claude plugin marketplace add heygen-com/hyperframes 2>/dev/null \
    || warn "could not add the hyperframes marketplace"
  claude plugin install hyperframes@hyperframes 2>/dev/null \
    || warn "could not install the hyperframes plugin"
  echo "  restart Claude Code to pick up the plugin's skills"
else
  warn "claude CLI not found — skipping the HyperFrames plugin"
fi

# --- verification ----------------------------------------------------------
say "Verifying the installed toolchain"
fail=0
check() {
  local label="$1" cmd="$2"
  if output="$("$@" 2>&1)"; then
    printf '  %-22s %s\n' "$label" "$(printf '%s' "$output" | head -1)"
  else
    printf '  %-22s FAILED\n' "$label"
    fail=1
  fi
}
check "ffmpeg"        ffmpeg -version
check "ffprobe"       ffprobe -version
check "node"          node --version
check "remotion"      npx remotion versions
check "hyperframes"   npx hyperframes --version
check "whisper"       .venv/bin/whisper --help
check "piper"         .venv/bin/piper --help
check "yt-dlp"        .venv/bin/yt-dlp --version
check "pytest"        .venv/bin/python -m pytest --version

say "Downloading the headless browser used for rendering"
npx hyperframes browser ensure >/dev/null 2>&1 || warn "could not prepare the headless browser"

say "Done"
if [ "$fail" -ne 0 ]; then
  warn "some checks failed — see docs/SETUP.md for the troubleshooting table"
fi
echo
echo "Next:"
echo "  source .venv/bin/activate"
echo "  ./scripts/run_pipeline.py sample-vertical"
