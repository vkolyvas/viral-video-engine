#!/usr/bin/env python3
"""Acquire authorised reference media with yt-dlp, recording provenance.

Legal boundary: authorised acquisition only. Never bypass DRM, paywalls, auth or
access controls. See governance.md.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENV_YT = ROOT / ".venv" / "bin" / "yt-dlp"


def yt() -> str:
    if VENV_YT.exists():
        return str(VENV_YT)
    found = shutil.which("yt-dlp")
    if not found:
        raise SystemExit("yt-dlp not found. Run ./scripts/setup.sh")
    return found


def append_provenance(manifest: Path, entry: dict) -> None:
    manifest.parent.mkdir(parents=True, exist_ok=True)
    entries = []
    if manifest.exists():
        entries = json.loads(manifest.read_text(encoding="utf-8")).get("assets", [])
    entries = [e for e in entries if e.get("path") != entry["path"]]
    entries.append(entry)
    manifest.write_text(json.dumps({"assets": entries}, indent=2) + "\n", encoding="utf-8")


def cmd_metadata(args) -> int:
    cmd = [yt(), "--dump-single-json", "--skip-download", args.url]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr[-2000:])
        raise SystemExit("yt-dlp metadata failed")
    data = json.loads(proc.stdout)
    keep = {
        "id": data.get("id"),
        "title": data.get("title"),
        "uploader": data.get("uploader"),
        "duration": data.get("duration"),
        "license": data.get("license"),
        "webpage_url": data.get("webpage_url"),
        "upload_date": data.get("upload_date"),
        "view_count": data.get("view_count"),
        "format_count": len(data.get("formats") or []),
    }
    print(json.dumps(keep, indent=2))
    return 0


def cmd_download(args) -> int:
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [yt(), "-o", str(out)]
    if args.audio_only:
        cmd += ["-x", "--audio-format", "mp3"]
    else:
        cmd += ["-f", args.format] if args.format else []
        if args.max_height:
            cmd += ["--max-height", str(args.max_height)]
    cmd += [args.url]
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        raise SystemExit("yt-dlp download failed")

    produced = out if out.exists() else next(out.parent.glob(out.stem + "*"))
    entry = {
        "path": str(produced.relative_to(ROOT)) if produced.is_relative_to(ROOT) else str(produced),
        "source": args.url,
        "license": args.license,
        "attribution": args.attribution,
        "retrieved": date.today().isoformat(),
        "usage": args.usage,
    }
    if args.manifest:
        append_provenance(Path(args.manifest), entry)
        print(f"provenance recorded in {args.manifest}")
    print(json.dumps(entry, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    md = sub.add_parser("metadata", help="inspect a URL without downloading")
    md.add_argument("url")
    md.set_defaults(func=cmd_metadata)

    dl = sub.add_parser("download", help="download an authorised clip and record provenance")
    dl.add_argument("url")
    dl.add_argument("--out", required=True)
    dl.add_argument("--format", default=None, help="yt-dlp format selector")
    dl.add_argument("--max-height", type=int, default=None)
    dl.add_argument("--audio-only", action="store_true")
    dl.add_argument("--license", default="unknown")
    dl.add_argument("--attribution", default="")
    dl.add_argument("--usage", default="reference-only")
    dl.add_argument("--manifest", default=None, help="path to assets.json")
    dl.set_defaults(func=cmd_download)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
