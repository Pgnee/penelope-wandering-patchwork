#!/usr/bin/env python3
"""
Summarize Hozy GLB files under threejs/models/hozy/ (mesh count, JSON size).

No third-party deps — reads the JSON chunk from each GLB.

Run:  python3 tools/inspect_hozy_glbs.py
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOZY_DIR = ROOT / "threejs" / "models" / "hozy"


def read_glb_json(path: Path) -> dict | None:
    with path.open("rb") as f:
        head = f.read(12)
        if len(head) < 12:
            return None
        magic, _ver, _total = struct.unpack("<4sII", head)
        if magic != b"glTF":
            return None
        chunk_header = f.read(8)
        if len(chunk_header) < 8:
            return None
        chunk_len, chunk_type = struct.unpack("<I4s", chunk_header)
        if chunk_type != b"JSON":
            return None
        raw = f.read(chunk_len)
        if len(raw) < chunk_len:
            return None
        return json.loads(raw.decode("utf-8"))


def main() -> int:
    if not HOZY_DIR.is_dir():
        print(f"No directory {HOZY_DIR} (GLBs may be gitignored on this checkout).", file=sys.stderr)
        return 0
    rows = sorted(HOZY_DIR.glob("*.glb"))
    if not rows:
        print(f"No .glb files in {HOZY_DIR}")
        return 0
    for p in rows:
        js = read_glb_json(p)
        if not js:
            print(f"{p.name}: (not a GLB or unreadable)")
            continue
        meshes = len(js.get("meshes") or [])
        nodes = len(js.get("nodes") or [])
        mats = len(js.get("materials") or [])
        kb = p.stat().st_size // 1024
        print(f"{p.name}: {kb} KiB, meshes={meshes}, nodes={nodes}, materials={mats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
