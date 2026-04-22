#!/usr/bin/env python3
"""
Decimate every TRELLIS-generated GLB to ~100k vertices in-place.

TRELLIS produces ~414k verts / ~828k faces per mesh which is ~12 MB on disk
(~16 MB after compression). Decimation to ~100k verts cuts file size 3-4x and
GPU vertex throughput dramatically while keeping plush silhouettes intact.

Vertex colours are preserved (TRELLIS bakes diffuse into vertex_colors[]).

Usage:
    python tools/decimate_trellis_meshes.py
    python tools/decimate_trellis_meshes.py --target 100000
    python tools/decimate_trellis_meshes.py --only owl,cat
    python tools/decimate_trellis_meshes.py --dry-run
"""
from __future__ import annotations
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import trimesh

REPO_ROOT = Path(__file__).resolve().parent.parent
ROOTS = [
    REPO_ROOT / "threejs" / "models",
    REPO_ROOT / "threejs" / "models" / "hozy",
    REPO_ROOT / "threejs" / "models" / "cosmetics",
]

# Hand-authored / non-TRELLIS GLBs that must NEVER be touched. These have
# multi-mesh hierarchies, named bones, or empty geometry that breaks under a
# `force='mesh'` flatten + simplify pass.
EXCLUDE_STEMS = {
    "room_shell",          # procedural bedroom shell with named meshes/UVs
    "decor_plush_rug_2",   # legacy hand-authored rug
}


def find_glbs() -> list[Path]:
    """Top-level GLBs in the three target directories (no recursion across dirs)."""
    out: list[Path] = []
    for root in ROOTS:
        if not root.is_dir():
            continue
        for p in sorted(root.glob("*.glb")):
            if p.stem in EXCLUDE_STEMS:
                continue
            out.append(p)
    return out


def decimate_one(path: Path, target_verts: int, dry_run: bool) -> dict:
    info: dict = {"path": str(path.relative_to(REPO_ROOT)), "skipped": False}
    size_before = path.stat().st_size

    try:
        scene_or_mesh = trimesh.load(path, force="mesh", process=False)
    except Exception as exc:
        info.update(skipped=True, reason=f"load_error: {exc}")
        return info

    if not isinstance(scene_or_mesh, trimesh.Trimesh):
        info.update(skipped=True, reason="not_a_trimesh")
        return info

    mesh: trimesh.Trimesh = scene_or_mesh
    n_verts = len(mesh.vertices)
    n_faces = len(mesh.faces)
    info.update(verts_before=n_verts, faces_before=n_faces, bytes_before=size_before)

    if n_verts <= target_verts * 1.05:
        info.update(skipped=True, reason="already_under_target")
        return info

    target_faces = max(1024, int(target_verts * 2))

    t0 = time.time()
    try:
        simplified = mesh.simplify_quadric_decimation(face_count=target_faces)
    except Exception as exc:
        info.update(skipped=True, reason=f"decimate_error: {exc}")
        return info
    t_dec = time.time() - t0

    if simplified is None or len(simplified.vertices) == 0:
        info.update(skipped=True, reason="decimate_empty")
        return info

    # fast_simplification (the engine behind trimesh.simplify_quadric_decimation)
    # discards vertex colours and replaces them with a neutral gray. Re-attach
    # them by nearest-neighbor lookup against the original vertex set. This is
    # cheap and visually indistinguishable from "true" preservation because
    # decimation keeps surviving vertices at (or near) their original positions.
    vc_before = None
    try:
        vc_before = mesh.visual.vertex_colors
    except Exception:
        vc_before = None
    info["had_vcolors"] = vc_before is not None and len(vc_before) > 0

    if info["had_vcolors"]:
        try:
            from scipy.spatial import cKDTree
            tree = cKDTree(np.asarray(mesh.vertices, dtype=np.float64))
            _, idx = tree.query(np.asarray(simplified.vertices, dtype=np.float64), k=1)
            new_colors = np.asarray(vc_before)[idx]
            simplified.visual.vertex_colors = new_colors
            info["kept_vcolors"] = True
        except Exception as exc:
            info["kept_vcolors"] = False
            info["vcolor_error"] = str(exc)
    else:
        info["kept_vcolors"] = False
    info["verts_after"] = len(simplified.vertices)
    info["faces_after"] = len(simplified.faces)
    info["decimate_seconds"] = round(t_dec, 2)

    if dry_run:
        info["dry_run"] = True
        return info

    # Export through a Scene to preserve the original transform/coordinate frame.
    scene = trimesh.Scene()
    scene.add_geometry(simplified)
    tmp = path.with_suffix(".glb.tmp")
    scene.export(tmp, file_type="glb")
    tmp.replace(path)

    info["bytes_after"] = path.stat().st_size
    info["bytes_saved"] = size_before - info["bytes_after"]
    return info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=100_000, help="target vertex count")
    ap.add_argument("--only", default="", help="comma-separated stem names")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-cosmetics", action="store_true",
                    help="cosmetics are already small; skip them")
    args = ap.parse_args()

    only = {s.strip() for s in args.only.split(",") if s.strip()}

    glbs = find_glbs()
    if args.skip_cosmetics:
        glbs = [g for g in glbs if "cosmetics" not in g.parts]
    if only:
        glbs = [g for g in glbs if g.stem in only or g.stem.split("_", 1)[-1] in only]

    if not glbs:
        print("[decimate] no GLBs matched")
        return 1

    total_before = total_after = 0
    results: list[dict] = []
    for i, p in enumerate(glbs, 1):
        print(f"[decimate {i}/{len(glbs)}] {p.relative_to(REPO_ROOT)} ...", flush=True)
        r = decimate_one(p, args.target, args.dry_run)
        results.append(r)
        if r.get("skipped"):
            print(f"  skipped: {r.get('reason','?')}")
            continue
        v_pct = (1 - r["verts_after"] / r["verts_before"]) * 100
        b_after = r.get("bytes_after", r["bytes_before"])
        b_pct = (1 - b_after / r["bytes_before"]) * 100
        print(
            f"  {r['verts_before']:>7} -> {r['verts_after']:>7} verts (-{v_pct:.0f}%) | "
            f"{r['bytes_before']/1e6:>5.1f} -> {b_after/1e6:>5.1f} MB (-{b_pct:.0f}%) | "
            f"{r['decimate_seconds']:.2f}s | colours kept: {r.get('kept_vcolors')}"
        )
        total_before += r["bytes_before"]
        total_after += b_after

    print(f"\n[decimate] total disk: {total_before/1e6:.1f} MB -> {total_after/1e6:.1f} MB "
          f"(-{(1-total_after/max(total_before,1))*100:.1f}%)")

    log_path = REPO_ROOT / "tools" / "decimate_trellis_meshes.log.json"
    log_path.write_text(json.dumps(results, indent=2))
    print(f"[decimate] log -> {log_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
