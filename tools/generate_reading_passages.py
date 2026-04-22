"""Generate reading passages + comprehension questions with local Qwen3-4B.

Usage (inside the `trellis` conda env, which has torch/transformers wired up
for the RTX 5090):

    conda activate trellis
    python tools/generate_reading_passages.py            # all grades
    python tools/generate_reading_passages.py --grades K 1
    python tools/generate_reading_passages.py --dry-run  # no model load
    python tools/generate_reading_passages.py --regen-from-audit  # after tools/audit_reading_passages.py

Writes one file per grade to threejs/assets/reading/passages_<grade>.json:

    {
      "grade": "K",
      "lexile_band": [200, 300],
      "passages": [
        {
          "id": "p_K_01",
          "title": "...",
          "lexile_target": 250,
          "word_count": 42,
          "text": "...",
          "questions": [
            {"id": "p_K_01_q1", "prompt": "...", "choices": ["a","b","c","d"], "answer_index": 1},
            ...
          ]
        }
      ]
    }

Featured Elenor & Floyd stories are appended later by hand (Phase 2d) with
{"featured": true} so we keep them out of this generator.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "threejs" / "assets" / "reading"
OUT_DIR.mkdir(parents=True, exist_ok=True)

GRADES = ["K", "1", "2", "3", "4", "5"]
PASSAGES_PER_GRADE = 9

# Lexile target ranges per grade. Conservative bands matching the integration
# plan; the model is asked to land near the midpoint and we record the
# requested target rather than a measured score.
LEXILE_BANDS: dict[str, tuple[int, int]] = {
    "K": (200, 300),
    "1": (300, 450),
    "2": (450, 600),
    "3": (600, 750),
    "4": (750, 900),
    "5": (900, 1040),
}

# Cosy slice-of-life themes — same vibe as the rest of the game. These are
# deliberately gentle so the LLM produces calm, readable passages rather than
# action-heavy stories that drift out of band.
THEMES = [
    "a child plants a seed in a sunny window",
    "two friends share an umbrella in soft rain",
    "a kitten finds a warm spot on a quilt",
    "a small bird builds a nest in spring",
    "a child bakes muffins with grandma",
    "a dog and a cat learn to share a sunny rug",
    "a child watches snow fall through a window",
    "a child draws a picture of the moon",
    "a child reads a book to a stuffed bear",
    "a child finds a smooth stone by a creek",
    "a tiny frog naps on a lily pad",
    "a child waters a row of bean sprouts",
    "a child counts stars from a porch swing",
    "a child folds paper boats for a puddle",
    "a child plants tulips with a friend",
    "a child packs a small picnic basket",
    "a child waves to a passing train",
    "a child collects acorns under an oak",
]


def build_prompt(grade: str, lexile_target: int, theme: str, idx: int) -> str:
    """Build the chat-style instruction sent to Qwen3-4B."""
    target_words = {
        "K": "30 to 50",
        "1": "50 to 80",
        "2": "80 to 110",
        "3": "110 to 150",
        "4": "150 to 200",
        "5": "200 to 260",
    }[grade]
    return (
        f"You are writing a short, gentle reading passage for a {grade} grade "
        f"reader (Lexile near {lexile_target}L, {target_words} words). "
        f"Theme: {theme}.\n\n"
        "Rules:\n"
        "1. Use simple sentences. No violence, no scary content, no brand names.\n"
        "2. Stay close to the target word count.\n"
        "3. Then write THREE multiple-choice comprehension questions about the "
        "passage. Each question has exactly four answer choices and one correct "
        "answer.\n\n"
        "Reply with ONLY this JSON object and nothing else:\n"
        "{\n"
        '  "title": "short title",\n'
        '  "text": "the passage text",\n'
        '  "questions": [\n'
        '    {"prompt": "...", "choices": ["a","b","c","d"], "answer_index": 0},\n'
        '    {"prompt": "...", "choices": ["a","b","c","d"], "answer_index": 0},\n'
        '    {"prompt": "...", "choices": ["a","b","c","d"], "answer_index": 0}\n'
        "  ]\n"
        "}\n"
    )


def parse_json_object(text: str) -> dict | None:
    """Extract the first {...} block from `text` and json.loads it."""
    # Strip markdown fences if Qwen wraps the JSON.
    text = re.sub(r"```(?:json)?", "", text).replace("```", "")
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for end in range(start, len(text)):
        ch = text[end]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                blob = text[start : end + 1]
                try:
                    return json.loads(blob)
                except json.JSONDecodeError:
                    return None
    return None


def validate_passage(obj: dict) -> tuple[bool, str]:
    if not isinstance(obj, dict):
        return False, "not an object"
    for key in ("title", "text", "questions"):
        if key not in obj:
            return False, f"missing {key}"
    if not isinstance(obj["text"], str) or len(obj["text"].split()) < 15:
        return False, "text too short"
    qs = obj["questions"]
    if not isinstance(qs, list) or len(qs) != 3:
        return False, "need exactly 3 questions"
    for q in qs:
        if not isinstance(q, dict):
            return False, "question not an object"
        if not isinstance(q.get("prompt"), str):
            return False, "question missing prompt"
        choices = q.get("choices")
        if not isinstance(choices, list) or len(choices) != 4:
            return False, "question needs 4 choices"
        if not all(isinstance(c, str) and c.strip() for c in choices):
            return False, "empty choice text"
        ai = q.get("answer_index")
        if not isinstance(ai, int) or not 0 <= ai <= 3:
            return False, "bad answer_index"
    return True, ""


def assign_ids(grade: str, idx: int, obj: dict, lexile_target: int) -> dict:
    pid = f"p_{grade}_{idx:02d}"
    return {
        "id": pid,
        "title": str(obj["title"]).strip()[:80],
        "lexile_target": lexile_target,
        "word_count": len(str(obj["text"]).split()),
        "text": str(obj["text"]).strip(),
        "questions": [
            {
                "id": f"{pid}_q{i+1}",
                "prompt": str(q["prompt"]).strip(),
                "choices": [str(c).strip() for c in q["choices"]],
                "answer_index": int(q["answer_index"]),
            }
            for i, q in enumerate(obj["questions"])
        ],
    }


def fallback_passage(grade: str, idx: int, lexile_target: int, theme: str) -> dict:
    """Minimal hand-written placeholder for when generation fails or --dry-run."""
    pid = f"p_{grade}_{idx:02d}"
    text = (
        f"This is a short story about {theme}. The day is calm and bright. "
        "Soft light fills the room. A small smile follows."
    )
    return {
        "id": pid,
        "title": f"Quiet Moment {idx}",
        "lexile_target": lexile_target,
        "word_count": len(text.split()),
        "text": text,
        "questions": [
            {
                "id": f"{pid}_q1",
                "prompt": "What is the day like in the story?",
                "choices": ["calm and bright", "cold and dark", "loud and busy", "windy and cold"],
                "answer_index": 0,
            },
            {
                "id": f"{pid}_q2",
                "prompt": "What fills the room?",
                "choices": ["loud noise", "soft light", "cold air", "thick fog"],
                "answer_index": 1,
            },
            {
                "id": f"{pid}_q3",
                "prompt": "What follows at the end of the story?",
                "choices": ["a tear", "a shout", "a small smile", "a long sleep"],
                "answer_index": 2,
            },
        ],
        "placeholder": True,
    }


def load_qwen():
    """Load Qwen3-4B via transformers. Imports are local so --dry-run avoids them."""
    print("[qwen] importing transformers...", flush=True)
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model_id = os.environ.get("READING_MODEL_ID", "Qwen/Qwen3-4B")
    print(f"[qwen] loading {model_id} (this can take ~30s on first run)...", flush=True)
    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        torch_dtype=torch.bfloat16,
        device_map="auto",
    )
    model.eval()
    print(f"[qwen] loaded on {next(model.parameters()).device}", flush=True)
    return tok, model


def generate_one(tok, model, prompt: str, max_new_tokens: int = 900) -> str:
    """Run a single chat-style generation and return the assistant text."""
    import torch

    messages = [
        {"role": "system", "content": "You are a careful children's book writer. Reply with valid JSON only."},
        {"role": "user", "content": prompt},
    ]
    text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tok([text], return_tensors="pt").to(model.device)

    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            repetition_penalty=1.05,
            pad_token_id=tok.eos_token_id,
        )

    new_tokens = out[0, inputs["input_ids"].shape[1] :]
    return tok.decode(new_tokens, skip_special_tokens=True)


def generate_grade(
    grade: str,
    *,
    tok,
    model,
    dry_run: bool,
    max_attempts: int = 3,
) -> list[dict]:
    band = LEXILE_BANDS[grade]
    target = (band[0] + band[1]) // 2

    passages: list[dict] = []
    theme_iter = list(THEMES)
    for idx in range(1, PASSAGES_PER_GRADE + 1):
        theme = theme_iter[(idx - 1) % len(theme_iter)]
        if dry_run:
            passages.append(fallback_passage(grade, idx, target, theme))
            continue

        prompt = build_prompt(grade, target, theme, idx)
        chosen: dict | None = None
        for attempt in range(max_attempts):
            t0 = time.time()
            try:
                raw = generate_one(tok, model, prompt)
            except Exception as exc:  # noqa: BLE001
                print(f"  [{grade}/{idx}] attempt {attempt+1}: generation error: {exc}", flush=True)
                continue
            obj = parse_json_object(raw)
            ok, why = (False, "no JSON") if obj is None else validate_passage(obj)
            dt = time.time() - t0
            if ok:
                print(f"  [{grade}/{idx}] ok in {dt:.1f}s (attempt {attempt+1})", flush=True)
                chosen = obj
                break
            print(f"  [{grade}/{idx}] attempt {attempt+1} rejected ({why}, {dt:.1f}s)", flush=True)

        if chosen is None:
            print(f"  [{grade}/{idx}] giving up; using placeholder", flush=True)
            passages.append(fallback_passage(grade, idx, target, theme))
        else:
            passages.append(assign_ids(grade, idx, chosen, target))
    return passages


def replace_flagged_from_audit(
    audit_path: Path,
    grades: list[str],
    *,
    tok,
    model,
    dry_run: bool,
) -> list[Path]:
    """Rewrite non-featured passages marked `regen: true` in reading_audit.json."""
    if not audit_path.is_file():
        print(f"missing {audit_path}; run tools/audit_reading_passages.py first", file=sys.stderr)
        return []
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    written: list[Path] = []
    for entry in audit.get("passages") or []:
        if not entry.get("regen"):
            continue
        grade = str(entry.get("grade") or "")
        if grade not in GRADES or (grades and grade not in grades):
            continue
        pid = str(entry.get("id") or "")
        m = re.match(r"^p_([K1-5])_(\d+)$", pid)
        if not m:
            print(f"skip bad passage id {pid!r}", file=sys.stderr)
            continue
        num = int(m.group(2))
        path = OUT_DIR / f"passages_{grade}.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        passages = list(payload.get("passages") or [])
        pos = next((i for i, p in enumerate(passages) if p.get("id") == pid), None)
        if pos is None:
            print(f"skip missing {pid} in {path.name}", file=sys.stderr)
            continue
        old = passages[pos]
        if old.get("featured"):
            print(f"skip featured {pid}", file=sys.stderr)
            continue
        lexile_target = int(old.get("lexile_target") or (LEXILE_BANDS[grade][0] + LEXILE_BANDS[grade][1]) // 2)
        theme = THEMES[(num - 1) % len(THEMES)]
        if dry_run:
            print(f"[dry-run] would regenerate {pid} (grade {grade}, theme={theme!r})", flush=True)
            continue
        prompt = build_prompt(grade, lexile_target, theme, num)
        chosen: dict | None = None
        for attempt in range(3):
            try:
                raw = generate_one(tok, model, prompt)
            except Exception as exc:  # noqa: BLE001
                print(f"  [{pid}] attempt {attempt+1}: {exc}", flush=True)
                continue
            obj = parse_json_object(raw)
            ok, why = (False, "no JSON") if obj is None else validate_passage(obj)
            if ok:
                chosen = obj
                break
            print(f"  [{pid}] attempt {attempt+1} rejected ({why})", flush=True)
        if chosen is None:
            new_p = fallback_passage(grade, num, lexile_target, theme)
        else:
            new_p = assign_ids(grade, num, chosen, lexile_target)
        new_p["id"] = pid
        new_p["lexile_target"] = lexile_target
        passages[pos] = new_p
        payload["passages"] = passages
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if path not in written:
            written.append(path)
        print(f"regenerated {pid} in {path.relative_to(ROOT)}", flush=True)
    return written


def write_grade(grade: str, passages: Iterable[dict]) -> Path:
    band = LEXILE_BANDS[grade]
    payload = {
        "grade": grade,
        "lexile_band": list(band),
        "passages": list(passages),
    }
    out = OUT_DIR / f"passages_{grade}.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grades", nargs="*", default=GRADES, help="grades to generate (default: all)")
    ap.add_argument("--dry-run", action="store_true", help="skip model load and write placeholders")
    ap.add_argument(
        "--regen-from-audit",
        action="store_true",
        help="replace passages flagged regen:true in tools/reading_audit.json (run audit script first)",
    )
    args = ap.parse_args()

    bad = [g for g in args.grades if g not in GRADES]
    if bad:
        print(f"unknown grades: {bad}", file=sys.stderr)
        return 2

    tok = model = None
    if not args.dry_run and not args.regen_from_audit:
        try:
            tok, model = load_qwen()
        except Exception as exc:  # noqa: BLE001
            print(f"[qwen] load failed: {exc}\nFalling back to placeholders.", file=sys.stderr)
            args.dry_run = True

    if args.regen_from_audit:
        if not args.dry_run and tok is None:
            try:
                tok, model = load_qwen()
            except Exception as exc:  # noqa: BLE001
                print(f"[qwen] load failed: {exc}\nFalling back to placeholders.", file=sys.stderr)
                args.dry_run = True
        audit_path = ROOT / "tools" / "reading_audit.json"
        written = replace_flagged_from_audit(
            audit_path,
            args.grades,
            tok=tok,
            model=model,
            dry_run=args.dry_run,
        )
        print("done. regen touched:")
        for p in written:
            print(f"  {p.relative_to(ROOT)}")
        if not written:
            print("  (dry-run: no files written)" if args.dry_run else "  (no matching regen flags or nothing to do)")
        return 0

    written: list[Path] = []
    for grade in args.grades:
        print(f"=== grade {grade} (target {sum(LEXILE_BANDS[grade])//2}L) ===", flush=True)
        passages = generate_grade(grade, tok=tok, model=model, dry_run=args.dry_run)
        out = write_grade(grade, passages)
        written.append(out)
        print(f"wrote {out.relative_to(ROOT)} ({len(passages)} passages)", flush=True)

    print("done. wrote:")
    for p in written:
        print(f"  {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
