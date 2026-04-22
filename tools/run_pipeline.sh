#!/usr/bin/env bash
# Penelope asset pipeline launcher — sets all required env vars
# Usage:
#   ./tools/run_pipeline.sh                        # generate everything
#   ./tools/run_pipeline.sh --only owl             # one asset
#   ./tools/run_pipeline.sh --only stuffies_reading  # one category
#   ./tools/run_pipeline.sh --list                 # show what's in manifest

set -e
export CUDA_HOME=/usr/local/cuda-12.8
export PATH="$CUDA_HOME/bin:$PATH"
export LD_LIBRARY_PATH="$CUDA_HOME/lib64:$LD_LIBRARY_PATH"
export ATTN_BACKEND=sdpa
export SPCONV_ALGO=native
export TORCH_COMPILE_DISABLE=1
export TORCHDYNAMO_DISABLE=1
export SYMPY_GROUND_TYPES=python

source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate trellis

cd "$(dirname "$0")/.."
python -u tools/asset_pipeline.py "$@"
