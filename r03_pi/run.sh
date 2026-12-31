#!/bin/bash
set -eu -o pipefail
export PATH="$HOME/.cargo/bin:$HOME/.elan/bin:$HOME/.local/bin:$PATH"
cd "$(dirname "$0")"
account="${1:?Usage: run.sh ACCOUNT}"
exec env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 nice -n 10 prlimit --as=3221225472 -- taskset -c 0 python3 -I -B ship.py audit "$account"
