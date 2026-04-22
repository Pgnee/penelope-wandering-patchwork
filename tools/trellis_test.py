"""Quick TRELLIS sanity test — image to GLB on RTX 5090."""
import os
import sys
import time
import urllib.request

# Force unbuffered output
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

# Disable torch dynamo / compile (avoids gmp overflow with large symbolic shapes)
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")
os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
# Force sympy to use pure-python backend (gmpy2 overflows on TRELLIS SLAT shapes)
os.environ["SYMPY_GROUND_TYPES"] = "python"

# Set TRELLIS attention backend; try sdpa to bypass potential flash_attn issues on Blackwell
os.environ.setdefault("ATTN_BACKEND", "sdpa")
# spconv: try native algo (no autotune) which is more conservative
os.environ.setdefault("SPCONV_ALGO", "native")

sys.path.insert(0, os.path.expanduser("~/trellis"))

print("[1/6] Importing TRELLIS...", flush=True)
import torch
from PIL import Image
from trellis.pipelines import TrellisImageTo3DPipeline
print(f"  torch: {torch.__version__}, cuda: {torch.version.cuda}", flush=True)
print(f"  device: {torch.cuda.get_device_name(0)}, cap: {torch.cuda.get_device_capability(0)}", flush=True)

print("[2/6] Loading TRELLIS image-large pipeline (downloads model on first run)...", flush=True)
t0 = time.time()
pipe = TrellisImageTo3DPipeline.from_pretrained("JeffreyXiang/TRELLIS-image-large")
pipe.cuda()
print(f"  pipeline loaded in {time.time()-t0:.1f}s", flush=True)

print("[3/6] Downloading test image...", flush=True)
img_path = "/tmp/trellis_test.png"
if not os.path.exists(img_path):
    urllib.request.urlretrieve(
        "https://raw.githubusercontent.com/microsoft/TRELLIS/main/assets/example_image/T.png",
        img_path,
    )
img = Image.open(img_path)
print(f"  image loaded: {img.size}", flush=True)

print("[4/6] Running image-to-3D inference (sparse structure + structured latent)...", flush=True)
t0 = time.time()
outputs = pipe.run(
    img,
    seed=42,
    sparse_structure_sampler_params={"steps": 12, "cfg_strength": 7.5},
    slat_sampler_params={"steps": 12, "cfg_strength": 3.0},
)
print(f"  inference done in {time.time()-t0:.1f}s", flush=True)
print(f"  outputs keys: {list(outputs.keys())}", flush=True)

print("[5/6] Exporting to GLB (basic — without nvdiffrast texture baking)...", flush=True)
t0 = time.time()
import trimesh
import numpy as np
mesh = outputs["mesh"][0]
verts = mesh.vertices.detach().cpu().numpy()
faces = mesh.faces.detach().cpu().numpy()
# Sample vertex colours from the gaussian splat representation if available
gs = outputs["gaussian"][0]
gs_xyz = gs.get_xyz.detach().cpu().numpy()  # (N, 3)
# Use gaussian colour features (DC term, in SH) → RGB
gs_features = gs.get_features.detach().cpu().numpy()  # (N, K, 3)
gs_rgb = (gs_features[:, 0, :] * 0.28209479177387814 + 0.5).clip(0, 1)  # SH→RGB
# Nearest gaussian colour per vertex (simple, fast)
from scipy.spatial import cKDTree
tree = cKDTree(gs_xyz)
_, idx = tree.query(verts, k=1)
vert_colors = (gs_rgb[idx] * 255).astype(np.uint8)
vert_colors_rgba = np.hstack([vert_colors, np.full((len(vert_colors), 1), 255, dtype=np.uint8)])
out_mesh = trimesh.Trimesh(vertices=verts, faces=faces, vertex_colors=vert_colors_rgba, process=False)
out_dir = "/tmp/trellis_test_out"
os.makedirs(out_dir, exist_ok=True)
glb_path = os.path.join(out_dir, "test.glb")
out_mesh.export(glb_path)
print(f"  GLB exported in {time.time()-t0:.1f}s ({len(verts)} verts, {len(faces)} faces)", flush=True)

print("[6/6] Done!", flush=True)
print(f"  File: {glb_path}", flush=True)
print(f"  Size: {os.path.getsize(glb_path):,} bytes", flush=True)
print("---TRELLIS_TEST_OK---", flush=True)
