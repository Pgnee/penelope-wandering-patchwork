#!/usr/bin/env python3
"""
Bake ElevenLabs MP3 clips for every unique Dolch word used by the study spell activity.

Requires ELEVENLABS_API_KEY. Optional: ELEVENLABS_VOICE_ID (default: Rachel, clear TTS).
Loads REPO/.env automatically when present (does not override existing env vars).

Outputs:
  threejs/assets/reading/audio/dolch/<key>.mp3
  threejs/assets/reading/audio/dolch/TTS_INDEX.json

Lookup keys match study.html normalizeWord + strip apostrophes for filenames.
Run:  python3 tools/bake_dolch_tts.py
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
READING = REPO / "threejs" / "assets" / "reading"


def load_repo_dotenv() -> None:
    """Load REPO/.env into os.environ if present (no python-dotenv dependency)."""
    path = REPO / ".env"
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        if not key or key in os.environ:
            continue
        val = val.strip().strip("'").strip('"')
        os.environ[key] = val
DOLCH_FILES = [
    "dolch_pre_primer.json",
    "dolch_primer.json",
    "dolch_grade1.json",
    "dolch_grade2.json",
    "dolch_grade3.json",
]
OUT_DIR = READING / "audio" / "dolch"
# eleven_turbo_v2_5; mono 22050 Hz keeps files small for sight words.
MODEL_ID = "eleven_turbo_v2_5"
# ElevenLabs v1 output_format ids (see API error list); keep small for sight words.
OUTPUT_FORMAT = "mp3_22050_32"
# Default Rachel — override with ELEVENLABS_VOICE_ID (e.g. a kid-friendly preset).
DEFAULT_VOICE = "21m00Tcm4TlvDq8ikWAM"


def tts_lookup_key(word: str) -> str:
    s = re.sub(r"[^a-z']+", "", word.lower())
    return s.replace("'", "")


def collect_words() -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for name in DOLCH_FILES:
        path = READING / name
        if not path.is_file():
            print(f"skip missing {path}", file=sys.stderr)
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for row in data.get("words") or []:
            w = str(row.get("word") or "").strip()
            if not w:
                continue
            k = tts_lookup_key(w)
            if k not in seen:
                seen.add(k)
                ordered.append(w)
    return ordered


def eleven_tts_mp3(api_key: str, voice_id: str, text: str) -> bytes:
    url = (
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        f"?output_format={urllib.parse.quote(OUTPUT_FORMAT)}"
    )
    body = json.dumps({"text": text, "model_id": MODEL_ID}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def main() -> int:
    load_repo_dotenv()
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        print("Set ELEVENLABS_API_KEY to generate clips.", file=sys.stderr)
        return 1
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", DEFAULT_VOICE).strip()

    words = collect_words()
    if not words:
        print("No Dolch words found.", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index: dict[str, str] = {}
    for i, w in enumerate(words):
        key = tts_lookup_key(w)
        fname = f"{key}.mp3"
        out_path = OUT_DIR / fname
        for attempt in range(3):
            try:
                mp3 = eleven_tts_mp3(api_key, voice_id, w)
                out_path.write_bytes(mp3)
                index[key] = fname
                print(f"[{i+1}/{len(words)}] {w!r} -> {fname} ({len(mp3)} bytes)")
                break
            except urllib.error.HTTPError as e:
                err = e.read().decode("utf-8", errors="replace")
                print(f"HTTP {e.code} for {w!r}: {err[:500]}", file=sys.stderr)
                if e.code in (429, 502, 503) and attempt < 2:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                return 1
            except Exception as e:
                print(f"failed {w!r}: {e}", file=sys.stderr)
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                return 1
        time.sleep(0.15)

    manifest = {
        "revision": "dolch-tts-v1",
        "model_id": MODEL_ID,
        "output_format": OUTPUT_FORMAT,
        "voice_id": voice_id,
        "words": index,
    }
    (OUT_DIR / "TTS_INDEX.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(index)} clips and TTS_INDEX.json under {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
