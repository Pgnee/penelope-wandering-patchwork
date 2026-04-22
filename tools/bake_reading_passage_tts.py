#!/usr/bin/env python3
"""
Bake ElevenLabs MP3 for each reading passage (K–5 JSON under assets/reading).

Reuses the same .env + voice as Dolch: ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID.
Longest passage in-repo is <2k chars — single TTS request per passage.

Outputs:
  threejs/assets/reading/audio/passages/<id>.mp3
  threejs/assets/reading/audio/passages/PASSAGES_TTS_INDEX.json

Run:  python3 tools/bake_reading_passage_tts.py
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
READING = REPO / "threejs" / "assets" / "reading"
OUT_DIR = READING / "audio" / "passages"
PASSAGE_GLOB = "passages_*.json"

MODEL_ID = "eleven_turbo_v2_5"
OUTPUT_FORMAT = "mp3_22050_32"
DEFAULT_VOICE = "21m00Tcm4TlvDq8ikWAM"


def load_repo_dotenv() -> None:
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
    with urllib.request.urlopen(req, timeout=180) as resp:
        return resp.read()


def collect_passages() -> list[dict]:
    rows: list[dict] = []
    for path in sorted(READING.glob(PASSAGE_GLOB)):
        data = json.loads(path.read_text(encoding="utf-8"))
        for p in data.get("passages") or []:
            pid = str(p.get("id") or "").strip()
            text = str(p.get("text") or "").strip()
            if not pid or not text:
                continue
            rows.append({"id": pid, "text": text, "title": str(p.get("title") or "")})
    return rows


def main() -> int:
    load_repo_dotenv()
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        print("Set ELEVENLABS_API_KEY to generate clips.", file=sys.stderr)
        return 1
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", DEFAULT_VOICE).strip()

    passages = collect_passages()
    if not passages:
        print("No passages found.", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files: dict[str, str] = {}
    for i, row in enumerate(passages):
        pid = row["id"]
        fname = f"{pid}.mp3"
        out_path = OUT_DIR / fname
        text = row["text"]
        for attempt in range(3):
            try:
                mp3 = eleven_tts_mp3(api_key, voice_id, text)
                out_path.write_bytes(mp3)
                files[pid] = fname
                print(f"[{i+1}/{len(passages)}] {pid!r} ({len(text)} chars) -> {fname} ({len(mp3)} bytes)")
                break
            except urllib.error.HTTPError as e:
                err = e.read().decode("utf-8", errors="replace")
                print(f"HTTP {e.code} for {pid!r}: {err[:800]}", file=sys.stderr)
                if e.code in (429, 502, 503) and attempt < 2:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                return 1
            except Exception as e:
                print(f"failed {pid!r}: {e}", file=sys.stderr)
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                return 1
        time.sleep(0.2)

    manifest = {
        "revision": "passages-tts-v1",
        "model_id": MODEL_ID,
        "output_format": OUTPUT_FORMAT,
        "voice_id": voice_id,
        "files": files,
    }
    (OUT_DIR / "PASSAGES_TTS_INDEX.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(files)} clips and PASSAGES_TTS_INDEX.json under {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
