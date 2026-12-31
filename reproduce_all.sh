#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec env OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 -IB verify_all.py "$@"
