"""Idempotently merge featured Elenor + Floyd stories into passages_<grade>.json.

The hand-authored stories live in threejs/assets/reading/featured_stories.json
keyed by grade. This tool:

  1. Loads each passages_<grade>.json (created by generate_reading_passages.py).
  2. Removes any existing entries with featured=true (so we never duplicate or
     drift if the source file changes).
  3. Word-counts the featured story, marks it featured=true, and prepends it.
  4. Writes the file back.

Run with:

    python tools/merge_featured_stories.py
    python tools/merge_featured_stories.py --grades K 1

Safe to re-run after every Qwen3-4B regeneration.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READING = ROOT / "threejs" / "assets" / "reading"
FEATURED = READING / "featured_stories.json"

GRADES = ["K", "1", "2", "3", "4", "5"]


def load_featured() -> dict[str, dict]:
    data = json.loads(FEATURED.read_text())
    stories = data.get("stories") or {}
    out: dict[str, dict] = {}
    for grade in GRADES:
        if grade not in stories:
            continue
        story = dict(stories[grade])
        story["word_count"] = len(str(story.get("text", "")).split())
        story["featured"] = True
        out[grade] = story
    return out


def merge_grade(grade: str, story: dict) -> Path:
    path = READING / f"passages_{grade}.json"
    if not path.exists():
        raise FileNotFoundError(f"missing {path}; run generate_reading_passages.py first")
    payload = json.loads(path.read_text())
    passages = [p for p in payload.get("passages", []) if not p.get("featured")]
    payload["passages"] = [story] + passages
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grades", nargs="*", default=GRADES, help="grades to merge (default: all)")
    args = ap.parse_args()

    bad = [g for g in args.grades if g not in GRADES]
    if bad:
        print(f"unknown grades: {bad}", file=sys.stderr)
        return 2

    featured = load_featured()
    missing = [g for g in args.grades if g not in featured]
    if missing:
        print(f"warning: no featured story for grades: {missing}", file=sys.stderr)

    written: list[Path] = []
    for grade in args.grades:
        story = featured.get(grade)
        if story is None:
            continue
        path = merge_grade(grade, story)
        written.append(path)
        print(f"merged featured story into {path.relative_to(ROOT)}: {story['title']!r}")

    if not written:
        print("nothing to merge")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
