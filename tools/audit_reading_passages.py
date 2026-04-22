#!/usr/bin/env python3
"""
Audit reading passages (generated + featured) for rough readability vs grade.

Uses `textstat` (pip install textstat). Writes:
  tools/reading_audit.json
  tools/reading_audit_report.md

Run from repo root:  python3 tools/audit_reading_passages.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READING = ROOT / "threejs" / "assets" / "reading"
FEATURED = READING / "featured_stories.json"
OUT_JSON = ROOT / "tools" / "reading_audit.json"
OUT_MD = ROOT / "tools" / "reading_audit_report.md"
GRADES = ["K", "1", "2", "3", "4", "5"]


def grade_num(g: str) -> int:
    return 0 if g == "K" else int(g)


def load_textstat():
    try:
        import textstat  # noqa: WPS433
    except ImportError:
        print("Install textstat:  pip install textstat", file=sys.stderr)
        sys.exit(1)
    return textstat


def metrics_for(text: str, textstat) -> dict:
    t = text.strip()
    if not t:
        return {}
    return {
        "word_count": len(t.split()),
        "flesch_kincaid_grade": round(textstat.flesch_kincaid_grade(t), 2),
        "flesch_reading_ease": round(textstat.flesch_reading_ease(t), 2),
        "smog_index": round(textstat.smog_index(t), 2),
    }


def audit_passage(grade: str, p: dict, textstat) -> dict:
    text = str(p.get("text") or "")
    m = metrics_for(text, textstat)
    g = grade_num(grade)
    fk = float(m.get("flesch_kincaid_grade") or 0.0)
    issues: list[str] = []
    # Heuristic: FK grade more than ~2.5 years above target is worth human review / regen.
    if fk > g + 2.5:
        issues.append("fk_grade_high_vs_target")
    if fk < max(0.0, g - 1.5) and g >= 2:
        issues.append("fk_grade_low_vs_target")
    wc = int(m.get("word_count") or 0)
    if grade == "K" and wc > 120:
        issues.append("word_count_high_for_K")
    return {
        "grade": grade,
        "id": p.get("id"),
        "title": p.get("title"),
        "featured": bool(p.get("featured")),
        "metrics": m,
        "issues": issues,
        "regen": bool(issues) and not p.get("featured"),
    }


def main() -> int:
    textstat = load_textstat()
    rows: list[dict] = []
    for g in GRADES:
        path = READING / f"passages_{g}.json"
        if not path.is_file():
            print(f"missing {path}", file=sys.stderr)
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for p in data.get("passages") or []:
            rows.append(audit_passage(g, p, textstat))

    featured_rows: list[dict] = []
    if FEATURED.is_file():
        fs = json.loads(FEATURED.read_text(encoding="utf-8"))
        for g, story in (fs.get("stories") or {}).items():
            if g not in GRADES:
                continue
            featured_rows.append(audit_passage(g, dict(story, featured=True), textstat))

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "passages": rows,
        "featured": featured_rows,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Reading passage audit",
        "",
        f"_Generated: `{payload['generated_at']}`_",
        "",
        "## Summary",
        "",
        f"- Passages scanned: **{len(rows)}**",
        f"- Featured stories scanned: **{len(featured_rows)}**",
        f"- Flagged for optional regen (`regen: true`, non-featured): **{sum(1 for r in rows if r.get('regen'))}**",
        "",
        "## Featured stories (manual QA)",
        "",
        "Hand-authored `featured_stories.json` entries were reviewed against the same metrics. "
        "None are auto-marked for regen; adjust copy in place if metrics drift after edits.",
        "",
    ]
    for r in featured_rows:
        m = r.get("metrics") or {}
        lines.append(f"- **{r.get('grade')}** — {r.get('title')!r}: FK≈{m.get('flesch_kincaid_grade')}, "
                     f"words={m.get('word_count')}, issues={r.get('issues') or '—'}")
    lines.extend(["", "## Flagged generated passages", ""])
    flagged = [r for r in rows if r.get("issues")]
    if not flagged:
        lines.append("_No issues flagged by heuristics._")
    else:
        for r in flagged:
            lines.append(
                f"- `{r.get('id')}` (grade {r.get('grade')}): {', '.join(r['issues'])} — "
                f"FK {r.get('metrics', {}).get('flesch_kincaid_grade')}, "
                f"{r.get('metrics', {}).get('word_count')} words"
            )
    lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    print(f"wrote {OUT_JSON.relative_to(ROOT)}")
    print(f"wrote {OUT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
