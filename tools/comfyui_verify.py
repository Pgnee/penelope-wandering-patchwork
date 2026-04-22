#!/usr/bin/env python3
"""
Verify generated images meet quality criteria.

Usage:
  python3 comfyui_verify.py --dir threejs/portraits/ --min-size 256x256 --check-blank

Checks: file exists, dimensions match, not blank/solid color, file size reasonable.
Uses Pillow if available, falls back to PNG header parsing for basic checks.
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys


def read_png_dimensions(path: str) -> tuple[int, int] | None:
    """Read PNG width/height from IHDR chunk without Pillow."""
    try:
        with open(path, "rb") as f:
            sig = f.read(8)
            if sig != b"\x89PNG\r\n\x1a\n":
                return None
            f.read(4)  # chunk length
            chunk_type = f.read(4)
            if chunk_type != b"IHDR":
                return None
            w, h = struct.unpack(">II", f.read(8))
            return (w, h)
    except Exception:
        return None


def check_image_pillow(path: str, min_w: int, min_h: int, check_blank: bool) -> list[str]:
    """Full check using Pillow. Returns list of issues."""
    from PIL import Image
    issues = []

    img = Image.open(path)
    w, h = img.size

    if w < min_w or h < min_h:
        issues.append(f"too small: {w}x{h} (need {min_w}x{min_h})")

    if check_blank:
        # Sample pixels to detect blank/solid images
        pixels = list(img.getdata())
        if len(pixels) > 0:
            sample_size = min(1000, len(pixels))
            step = max(1, len(pixels) // sample_size)
            sample = pixels[::step]
            unique = set(sample)
            if len(unique) <= 3:
                issues.append(f"appears blank/solid (only {len(unique)} unique colors in sample)")

    return issues


def check_image_basic(path: str, min_w: int, min_h: int) -> list[str]:
    """Basic check without Pillow — just dimensions and file size."""
    issues = []

    dims = read_png_dimensions(path)
    if dims is None:
        issues.append("not a valid PNG file")
        return issues

    w, h = dims
    if w < min_w or h < min_h:
        issues.append(f"too small: {w}x{h} (need {min_w}x{min_h})")

    size_bytes = os.path.getsize(path)
    if size_bytes < 1024:
        issues.append(f"suspiciously small file: {size_bytes} bytes")

    return issues


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify generated images.")
    ap.add_argument("--dir", required=True, help="Directory of images to verify.")
    ap.add_argument("--files", nargs="*", help="Specific files to check (default: all PNGs in --dir).")
    ap.add_argument("--min-size", default="256x256", help="Minimum dimensions WxH.")
    ap.add_argument("--check-blank", action="store_true", help="Check for blank/solid images (requires Pillow).")
    ap.add_argument("--json", dest="json_out", default=None, help="Write JSON report to file.")
    ap.add_argument("--expected", type=int, default=0, help="Expected number of files (0 = no check).")
    args = ap.parse_args()

    min_w, min_h = map(int, args.min_size.split("x"))

    # Collect files
    if args.files:
        files = [os.path.join(args.dir, f) if not os.path.isabs(f) else f for f in args.files]
    else:
        files = sorted(
            os.path.join(args.dir, f)
            for f in os.listdir(args.dir)
            if f.lower().endswith(".png")
        )

    if not files:
        print("No PNG files found.", file=sys.stderr)
        if args.expected > 0:
            print(f"Expected {args.expected} files!", file=sys.stderr)
        sys.exit(1)

    # Try to use Pillow
    have_pillow = False
    try:
        from PIL import Image
        have_pillow = True
    except ImportError:
        if args.check_blank:
            print("WARNING: Pillow not available, --check-blank disabled.", file=sys.stderr)

    results = {"pass": [], "fail": {}, "missing": []}

    for path in files:
        name = os.path.basename(path)
        if not os.path.exists(path):
            results["missing"].append(name)
            continue

        if have_pillow:
            issues = check_image_pillow(path, min_w, min_h, args.check_blank)
        else:
            issues = check_image_basic(path, min_w, min_h)

        if issues:
            results["fail"][name] = issues
        else:
            results["pass"].append(name)

    # Check expected count
    if args.expected > 0 and len(files) < args.expected:
        print(f"WARNING: Expected {args.expected} files, found {len(files)}", file=sys.stderr)

    # Report
    total = len(results["pass"]) + len(results["fail"]) + len(results["missing"])
    print(f"\n=== Verification Report ===", file=sys.stderr)
    print(f"Total:   {total}", file=sys.stderr)
    print(f"Pass:    {len(results['pass'])}", file=sys.stderr)
    print(f"Fail:    {len(results['fail'])}", file=sys.stderr)
    print(f"Missing: {len(results['missing'])}", file=sys.stderr)

    if results["fail"]:
        print(f"\nFailed:", file=sys.stderr)
        for name, issues in results["fail"].items():
            print(f"  {name}: {'; '.join(issues)}", file=sys.stderr)

    if results["missing"]:
        print(f"\nMissing:", file=sys.stderr)
        for name in results["missing"]:
            print(f"  {name}", file=sys.stderr)

    if args.json_out:
        with open(args.json_out, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nJSON report: {args.json_out}", file=sys.stderr)

    # Output JSON to stdout too
    print(json.dumps(results, indent=2))

    # Exit code: 0 if all pass, 1 if any fail/missing
    if results["fail"] or results["missing"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
