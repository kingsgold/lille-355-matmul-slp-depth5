#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo 'Compiling a fresh copy of the repository verifier'
g++ -std=c++17 -O1 ../verifier/evaluate.cpp -o work/check_early
work/check_early ../r06_codex/results/integer.brent 3 5 5 58 Z
python3 -IB cold.py runs/pivot5_9
if test -f runs/ready; then
    bash batch.sh
fi
