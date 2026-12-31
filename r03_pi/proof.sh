#!/bin/bash
set -eu -o pipefail
cd "$(dirname "$0")"
[[ "${PWD##*/}" = s11_r03 ]] || { echo 'Colab staged directory only' >&2; exit 2; }
ulimit -c 0
mkdir "$1"
cp lean-toolchain lakefile.toml Barrier.lean "$1/"
cd "$1"
export TMPDIR="$PWD" LEAN_NUM_THREADS=1 LEAN_STACK_SIZE_KB=65536 MIMALLOC_ARENA_RESERVE=64MiB
lean --version | tee version.log
mkdir -p .lake/build/lib/lean
taskset -c 0 lake env lean -j1 -s65536 -o .lake/build/lib/lean/Barrier.olean Barrier.lean 2>&1 | tee compile.log
taskset -c 0 lake env leanchecker -v Barrier 2>&1 | tee checker.log
