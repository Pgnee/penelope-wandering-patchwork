# TRELLIS Local Install Log — RTX 5090 / Blackwell sm_120

## System

- OS: Nobara Fedora 43, Linux 6.19
- GPU: RTX 5090, 32GB VRAM, sm_120 (Blackwell)
- CUDA: 12.8 toolkit at `/usr/local/cuda-12.8`
- Driver: 595.58.03 (supports CUDA 12.8 / 13.0)
- Disk: 1.1 TB free at /home
- Conda: 26.1.1 at `~/miniconda3`
- TRELLIS repo: `~/trellis` (cloned with submodules)

## Environment

```bash
export CUDA_HOME=/usr/local/cuda-12.8
export PATH="$CUDA_HOME/bin:$PATH"
export LD_LIBRARY_PATH="$CUDA_HOME/lib64:$LD_LIBRARY_PATH"
export HF_TOKEN=hf_***  # set in shell, never written to repo
source $HOME/miniconda3/etc/profile.d/conda.sh
conda activate trellis
```

## Status — TRELLIS WORKING END-TO-END ON RTX 5090

| Step | Status |
|---|---|
| Miniconda install | ✅ Done |
| TRELLIS clone with submodules | ✅ Done |
| Conda env `trellis` (Python 3.10) | ✅ Done |
| PyTorch 2.8.0+cu128 (Blackwell) | ✅ Done — sm_120 verified |
| uv package manager | ✅ Done |
| gcc 13 in env (CUDA 12.8 compat) | ✅ Done |
| TRELLIS basic Python deps | ✅ Done |
| xformers (cu128 wheel) | ✅ Done — 0.0.32.post2 |
| flash-attn 2.8.3 (prebuilt wheel) | ✅ Done |
| spconv-cu120 | ✅ Done — 2.3.6 |
| kaolin 0.18.0 (torch-2.8.0_cu128) | ✅ Done |
| gmpy2 removed (forces python int backend) | ✅ Done |
| sympy 1.14.0 | ✅ Done |
| TRELLIS image-large weights | ✅ Done — cached at ~/.cache/huggingface |
| DINOv2 ViT-L weights | ✅ Done — cached |
| **Full image→GLB inference** | ✅ **WORKING — 2.2s per asset on RTX 5090** |
| nvdiffrast (optional, high-quality export) | ⏸️ Skipped — CUDA 12.8 noexcept incompat. Using simple vertex-colour GLB instead |

## Critical Configuration

```bash
# These env vars MUST be set:
export ATTN_BACKEND=sdpa            # NOT flash_attn (causes SIGFPE in SLAT stage)
export SPCONV_ALGO=native           # NOT auto (more conservative on Blackwell)
export TORCH_COMPILE_DISABLE=1      # avoids dynamo compile path
export TORCHDYNAMO_DISABLE=1
# gmpy2 must be UNINSTALLED (sympy must use python backend, not gmp)
```

## Performance

- Pipeline load (cached): 12.5s
- Sparse structure sampling (12 steps): 0.85s
- SLAT sampling (12 steps): 1.4s
- **Total inference: ~2.2 seconds per asset**
- GLB export (vertex-colour): 0.6s
- Mesh size: ~300k verts, ~600k faces, ~12 MB

## Resume Commands

```bash
# Activate env
source $HOME/miniconda3/etc/profile.d/conda.sh
conda activate trellis
export CUDA_HOME=/usr/local/cuda-12.8
export TORCH_CUDA_ARCH_LIST="12.0"  # Blackwell sm_120

# Test install
python -c "import torch; print(torch.cuda.get_device_capability(0))"  # should print (12, 0)
```

## Known Issues

- NVIDIA's pypi mirror has intermittent CRC errors (April 2026). Use uv instead of pip.
- TRELLIS `setup.sh` hardcoded for PyTorch 2.0–2.5; can't use directly.
- Most NVIDIA CUDA libs (kaolin, gsplat) lag behind Blackwell sm_120 by 6+ months. May need from-source builds.

## Downstream Asset Pipeline (cleanroom-80)

After TRELLIS produces a GLB, two scripts adapt the mesh for the runtime:

1. `tools/decimate_trellis_meshes.py` — walks every GLB under
   `threejs/models/` (skipping `room_shell` and `decor_plush_rug_2`),
   simplifies meshes >100k vertices via
   `trimesh.simplify_quadric_decimation(target_count=100_000)`, and
   re-attaches vertex colours via a `scipy.spatial.cKDTree` nearest-neighbour
   lookup (the simplifier strips `vertex_attributes` otherwise, leaving the
   stuffies grey).
2. `tools/slice_trellis_meshes.py` — for each stuffie GLB (excluding
   `caterpillar` and `frog`, whose TRELLIS output is degenerate), detects
   the upright axis, reorients to Y-up, then slices the single mesh into
   four named child meshes (`head`, `body`, `lArm`, `rArm`) using a
   Y-position split. The runtime detects sliced GLBs via
   `isSlicedGlb(root)` (any descendant named `head`) and uses the
   per-bone code path; un-sliced GLBs go through `applyTrellisAdapter()`
   which auto-scales to a target world height, drops feet to y=0, and
   synthesises a `headAnchor` for cosmetic attachment.

## Reading Pipeline (cleanroom-80)

The reading system in `study.html` uses three offline tools:

1. `tools/generate_reading_passages.py` — loads `Qwen/Qwen3-4B` via
   transformers and generates 9 passages × 6 grades (K–5), each with 3
   multiple-choice comprehension questions. Lexile bands K=200–300 up to
   5=900–1040. Output: `threejs/assets/reading/passages_{K,1,2,3,4,5}.json`.
2. `tools/merge_featured_stories.py` — idempotently merges the
   hand-authored Penelope/Floyd/Elenor cosy slice-of-life stories from
   `threejs/assets/reading/featured_stories.json` into the per-grade
   passage files, marking them `featured: true`.
3. `tools/whisper_service.py` — FastAPI server on `127.0.0.1:8011`. POST
   `/transcribe` accepts `audio/webm`, returns
   `{text, language, duration}`. Loads `faster-whisper` if available, else
   falls back to `openai-whisper`. Used by the `whisper` mic backend in
   the reading overlay; `webspeech` (browser-native) and `typed` (text
   input) backends require no service.

### Whisper smoke check (cleanroom-81)

With the service running (`conda activate trellis` then `python tools/whisper_service.py`), `curl -sS -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8011/docs` should print `200` (OpenAPI UI). If nothing is listening, curl errors with connection refused — expected on dev machines without the stack; reading falls back to WebSpeech when Whisper is unreachable.
