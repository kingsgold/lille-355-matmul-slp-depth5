#!/bin/bash
set -eu -o pipefail
# Historical script only: Alex's Colab-only directive supersedes local execution.
printf '%s\n' 'Local probe retired; use run.sh with a Colab account.' >&2
exit 2
cd "$(dirname "$0")"
mkdir "$1"
export TMPDIR="$PWD/$1"
python3 -I -B guard.py check
g++ -std=c++20 -Wall -Wextra -Werror -O3 graph.cpp -o "$1/graph"
"$1/graph" ../r02/inputs/lille.brent "$1" | tee "$1/walk.log"
