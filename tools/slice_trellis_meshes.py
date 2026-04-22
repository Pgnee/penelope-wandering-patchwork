#!/usr/bin/env python3
"""
Slice each TRELLIS hero/reading stuffie GLB into named sub-meshes:

    head  body  lArm  rArm

Output is a *multi-mesh* GLB with each part exported as a named geometry.
Runtime in `threejs/index.html` detects "head" by name and switches to the
per-bone code path (head/arm wobble works, cosmetics anchor cleanly).

Approach (no Blender required — pure trimesh):

  1. Load mesh + vertex colours.
  2. Auto-detect upright orientation by locating the cluster of *dark*
     vertices (eyes/nose) and rotating so that cluster sits at +Y top.
  3. Bucket each face by centroid Y/X into four zones.
  4. Re-export as a multi-mesh GLB with the chosen orientation baked in.
  5. If detection looks suspect, write nothing and log a skip.

The frog and caterpillar are intentionally excluded (their geometries don't
fit a head/body/arms decomposition; runtime treats them via the adapter).

Usage:
    python tools/slice_trellis_meshes.py
    python tools/slice_trellis_meshes.py --only owl
    python tools/slice_trellis_meshes.py --dry-run
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

REPO_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = REPO_ROOT / "threejs" / "models"

# Stuffies that get sliced — hero + reading minus the two excluded shapes.
HERO_STUFFIES = ["bear", "bunny", "cat", "fox", "dragon", "unicorn"]
READING_STUFFIES = ["owl", "rabbit", "deer", "fennec"]  # caterpillar, frog excluded
SLICE_TARGETS = HERO_STUFFIES + READING_STUFFIES

# Y/X thresholds (after orientation detection) for the four named zones.
HEAD_Y = 0.66       # top 34% -> head
BODY_Y = 0.33       # middle 33% -> body
# Below 33% -> arms. Split L/R at X = 0 (centred bbox).


def detect_upright_axis(mesh: trimesh.Trimesh) -> tuple[int, int]:
    """Return (axis, sign) so that rotating the mesh so this axis becomes +Y
    puts the head (= dark-vertex centroid) on top.

    Strategy: find vertices whose RGB sum is < 0.4 (eyes/nose/mouth) and ask
    where they cluster. The cluster position relative to the mesh centroid
    tells us which way is "up" in the mesh's native frame.

    Fallback: longest axis becomes Y-up.
    """
    if mesh.visual.vertex_colors is None or len(mesh.visual.vertex_colors) == 0:
        ext = mesh.extents
        axis = int(np.argmax(ext))
        return axis, 1

    vc = mesh.visual.vertex_colors[:, :3].astype(np.float32) / 255.0  # (N,3)
    brightness = vc.sum(axis=1)  # 0..3
    dark_mask = brightness < 0.4
    if dark_mask.sum() < 50:
        ext = mesh.extents
        axis = int(np.argmax(ext))
        return axis, 1

    centroid = mesh.vertices.mean(axis=0)
    dark_pos = mesh.vertices[dark_mask].mean(axis=0)
    delta = dark_pos - centroid

    # Pick axis with the largest absolute offset; sign tells us which way.
    axis = int(np.argmax(np.abs(delta)))
    sign = int(np.sign(delta[axis]) or 1)
    return axis, sign


def reorient_to_y_up(mesh: trimesh.Trimesh, axis: int, sign: int) -> trimesh.Trimesh:
    """Rotate the mesh so that (axis, sign) becomes +Y. Vertex colours are
    preserved (they live in mesh.visual)."""
    if axis == 1 and sign == 1:
        return mesh

    # Build a permutation rotation that maps (axis, sign) -> +Y.
    # This is a discrete 90° rotation, so produces clean axis-aligned output.
    new_verts = mesh.vertices.copy()
    if axis == 0:  # X is up
        if sign > 0:
            # +X -> +Y: rotate -90° around Z
            new_verts = np.column_stack([-mesh.vertices[:, 1], mesh.vertices[:, 0], mesh.vertices[:, 2]])
        else:
            # -X -> +Y: rotate +90° around Z
            new_verts = np.column_stack([mesh.vertices[:, 1], -mesh.vertices[:, 0], mesh.vertices[:, 2]])
    elif axis == 2:  # Z is up
        if sign > 0:
            # +Z -> +Y: rotate +90° around X
            new_verts = np.column_stack([mesh.vertices[:, 0], mesh.vertices[:, 2], -mesh.vertices[:, 1]])
        else:
            # -Z -> +Y: rotate -90° around X
            new_verts = np.column_stack([mesh.vertices[:, 0], -mesh.vertices[:, 2], mesh.vertices[:, 1]])
    elif axis == 1 and sign < 0:
        # -Y -> +Y: 180° around X
        new_verts = np.column_stack([mesh.vertices[:, 0], -mesh.vertices[:, 1], -mesh.vertices[:, 2]])

    out = trimesh.Trimesh(
        vertices=new_verts,
        faces=mesh.faces,
        vertex_colors=mesh.visual.vertex_colors,
        process=False,
    )
    return out


def slice_one(path: Path, dry_run: bool) -> dict:
    info: dict = {"path": str(path.relative_to(REPO_ROOT))}
    try:
        mesh = trimesh.load(path, force="mesh", process=False)
    except Exception as exc:
        return {**info, "skipped": True, "reason": f"load_error: {exc}"}

    if not isinstance(mesh, trimesh.Trimesh):
        return {**info, "skipped": True, "reason": "not_a_trimesh"}

    n_verts_in = len(mesh.vertices)
    info["verts_in"] = n_verts_in

    # Bail out on degenerate meshes (e.g. flat frog).
    ext = mesh.extents
    if ext.min() < 0.05:
        return {**info, "skipped": True, "reason": f"degenerate_extents:{ext.tolist()}"}

    axis, sign = detect_upright_axis(mesh)
    info["upright_axis"] = ["x", "y", "z"][axis]
    info["upright_sign"] = sign

    mesh = reorient_to_y_up(mesh, axis, sign)

    # Recentre on origin in X/Z so the L/R split at x=0 is meaningful.
    bbox = mesh.bounds
    mid_xz = np.array([(bbox[0, 0] + bbox[1, 0]) / 2, 0.0, (bbox[0, 2] + bbox[1, 2]) / 2])
    mesh.vertices -= mid_xz

    bbox = mesh.bounds
    size = bbox[1] - bbox[0]
    y_min = bbox[0, 1]
    y_head = y_min + size[1] * HEAD_Y
    y_body = y_min + size[1] * BODY_Y

    # Bucket faces by centroid into the four zones.
    face_centroids = mesh.triangles.mean(axis=1)
    fy = face_centroids[:, 1]
    fx = face_centroids[:, 0]

    head_mask = fy >= y_head
    body_mask = (fy >= y_body) & (fy < y_head)
    arm_mask = fy < y_body
    larm_mask = arm_mask & (fx < 0)
    rarm_mask = arm_mask & (fx >= 0)

    parts = {
        "head": head_mask,
        "body": body_mask,
        "lArm": larm_mask,
        "rArm": rarm_mask,
    }
    counts = {k: int(v.sum()) for k, v in parts.items()}
    info["face_counts"] = counts

    # Sanity check: if any zone has <500 faces, the slice is suspect — skip.
    bad = [k for k, c in counts.items() if c < 500]
    if bad:
        return {**info, "skipped": True, "reason": f"empty_zones:{bad}"}

    if dry_run:
        return {**info, "dry_run": True}

    # Build a Scene with each named sub-mesh.
    scene = trimesh.Scene()
    for name, mask in parts.items():
        face_idx = np.where(mask)[0]
        if len(face_idx) == 0:
            continue
        sub = mesh.submesh([face_idx], append=True)
        if not isinstance(sub, trimesh.Trimesh):
            continue
        scene.add_geometry(sub, geom_name=name, node_name=name)

    tmp = path.with_suffix(".glb.tmp")
    scene.export(tmp, file_type="glb")
    tmp.replace(path)

    info["bytes_after"] = path.stat().st_size
    info["sliced"] = True
    return info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma-separated stuffie names")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    only = {s.strip() for s in args.only.split(",") if s.strip()}
    targets = SLICE_TARGETS
    if only:
        targets = [t for t in SLICE_TARGETS if t in only]

    if not targets:
        print("[slice] no targets matched")
        return 1

    results: list[dict] = []
    for i, name in enumerate(targets, 1):
        path = MODELS_DIR / f"{name}.glb"
        if not path.exists():
            print(f"[slice {i}/{len(targets)}] {name}: NOT FOUND ({path.relative_to(REPO_ROOT)})")
            continue
        print(f"[slice {i}/{len(targets)}] {name}.glb ...", flush=True)
        r = slice_one(path, args.dry_run)
        r["name"] = name
        results.append(r)
        if r.get("skipped"):
            print(f"  skipped: {r.get('reason','?')}")
            continue
        fc = r.get("face_counts", {})
        print(f"  upright via {r['upright_axis']}{'+' if r['upright_sign']>0 else '-'}, "
              f"head={fc.get('head',0)} body={fc.get('body',0)} "
              f"lArm={fc.get('lArm',0)} rArm={fc.get('rArm',0)} faces")

    log = REPO_ROOT / "tools" / "slice_trellis_meshes.log.json"
    log.write_text(json.dumps(results, indent=2))
    print(f"\n[slice] log -> {log.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
