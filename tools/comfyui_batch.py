#!/usr/bin/env python3
"""
Batch-generate images via ComfyUI from a CSV file.

Usage:
  python3 comfyui_batch.py --csv stuffie_prompts.csv --output-dir threejs/portraits/

Each CSV row produces one image. Columns: id, positive_prompt (required).
Optional columns: negative_prompt, seed, steps, cfg.

Stdlib only. Imports comfyui_generate.py from same directory.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time

# Import from sibling module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comfyui_generate import (
    DEFAULT_NEGATIVE,
    build_workflow,
    copy_output_image,
    pick_checkpoint,
    queue_prompt,
    wait_for_completion,
)

DEFAULT_SERVER = "http://127.0.0.1:8188"


def main() -> None:
    ap = argparse.ArgumentParser(description="Batch-generate images via ComfyUI from CSV.")
    ap.add_argument("--csv", required=True, help="CSV file with id and positive_prompt columns.")
    ap.add_argument("--output-dir", required=True, help="Directory for output images.")
    ap.add_argument("--checkpoint", default=None, help="Checkpoint (auto-detected if omitted).")
    ap.add_argument("--prefix", default="", help="Prepended to each positive prompt.")
    ap.add_argument("--negative", default=DEFAULT_NEGATIVE, help="Default negative prompt.")
    ap.add_argument("--steps", type=int, default=28, help="Default sampling steps.")
    ap.add_argument("--cfg", type=float, default=7.0, help="Default CFG scale.")
    ap.add_argument("--width", type=int, default=1024, help="Image width.")
    ap.add_argument("--height", type=int, default=1024, help="Image height.")
    ap.add_argument("--sampler", default="dpmpp_2m", help="Sampler name.")
    ap.add_argument("--scheduler", default="karras", help="Scheduler name.")
    ap.add_argument("--server", default=DEFAULT_SERVER, help="ComfyUI server URL.")
    ap.add_argument("--lora", default=None, help="LoRA filename.")
    ap.add_argument("--lora-strength", type=float, default=0.8, help="LoRA strength.")
    ap.add_argument("--timeout", type=float, default=600.0, help="Max seconds per image.")
    ap.add_argument("--sleep", type=float, default=0.5, help="Seconds between jobs.")
    ap.add_argument("--dry-run", action="store_true", help="Print first prompt and exit.")
    ap.add_argument("--skip-existing", action="store_true", help="Skip if output file exists.")
    ap.add_argument("--ext", default=".png", help="Output file extension.")
    ap.add_argument("--resize", default=None, help="Resize output to WxH (requires Pillow).")
    args = ap.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        raise SystemExit("CSV is empty.")

    required = {"id", "positive_prompt"}
    missing = required - set(rows[0].keys())
    if missing:
        raise SystemExit(f"CSV missing columns: {missing}. Has: {list(rows[0].keys())}")

    ckpt = args.checkpoint or pick_checkpoint(args.server)

    if args.dry_run:
        row = rows[0]
        pos = f"{args.prefix} {row['positive_prompt'].strip()}" if args.prefix else row["positive_prompt"].strip()
        neg = row.get("negative_prompt", args.negative).strip()
        print(f"ID: {row['id']}")
        print(f"\nPositive:\n{pos}")
        print(f"\nNegative:\n{neg}")
        print(f"\nCheckpoint: {ckpt}")
        print(f"Total rows: {len(rows)}")
        return

    results = {"success": [], "failed": [], "skipped": []}

    for i, row in enumerate(rows):
        row_id = row["id"].strip()
        out_path = os.path.join(args.output_dir, f"{row_id}{args.ext}")

        if args.skip_existing and os.path.exists(out_path):
            print(f"[{i+1}/{len(rows)}] SKIP {row_id} (exists)")
            results["skipped"].append(row_id)
            continue

        pos = row["positive_prompt"].strip()
        if args.prefix:
            pos = f"{args.prefix} {pos}"
        neg = row.get("negative_prompt", "").strip() or args.negative
        seed = int(row.get("seed", -1))
        steps = int(row.get("steps", args.steps))
        cfg = float(row.get("cfg", args.cfg))

        wf = build_workflow(
            positive=pos,
            negative=neg,
            checkpoint=ckpt,
            width=args.width,
            height=args.height,
            steps=steps,
            cfg=cfg,
            seed=seed,
            sampler=args.sampler,
            scheduler=args.scheduler,
            prefix=f"batch_{row_id}",
            lora=args.lora,
            lora_strength=args.lora_strength,
        )

        print(f"[{i+1}/{len(rows)}] Generating {row_id}...", file=sys.stderr)

        try:
            pid = queue_prompt(args.server, wf)
            entry = wait_for_completion(args.server, pid, timeout=args.timeout)
            if not entry:
                print(f"  TIMEOUT: {row_id}", file=sys.stderr)
                results["failed"].append(row_id)
                continue

            saved = copy_output_image(args.server, entry, out_path)
            if not saved:
                print(f"  NO OUTPUT: {row_id}", file=sys.stderr)
                results["failed"].append(row_id)
                continue

            # Optional resize
            if args.resize:
                try:
                    from PIL import Image
                    w, h = map(int, args.resize.split("x"))
                    img = Image.open(out_path)
                    img = img.resize((w, h), Image.LANCZOS)
                    img.save(out_path)
                    print(f"  Resized to {w}x{h}", file=sys.stderr)
                except ImportError:
                    print("  WARNING: Pillow not installed, skipping resize", file=sys.stderr)

            results["success"].append(row_id)
            print(f"  OK: {out_path}", file=sys.stderr)

        except Exception as e:
            print(f"  ERROR: {row_id}: {e}", file=sys.stderr)
            results["failed"].append(row_id)

        if args.sleep > 0 and i < len(rows) - 1:
            time.sleep(args.sleep)

    # Summary
    print(f"\n=== Batch Complete ===", file=sys.stderr)
    print(f"Success: {len(results['success'])}", file=sys.stderr)
    print(f"Failed:  {len(results['failed'])}", file=sys.stderr)
    print(f"Skipped: {len(results['skipped'])}", file=sys.stderr)
    if results["failed"]:
        print(f"Failed IDs: {', '.join(results['failed'])}", file=sys.stderr)

    # Output JSON summary
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
