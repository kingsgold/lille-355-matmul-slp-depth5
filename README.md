# Depth-5, 208-Addition Integer SLP for <3,5,5> Matrix Multiplication

Author: Zining Li (Independent Researcher)
License: MIT (see `LICENSE`)

This repository packages a verified integer signed binary straight-line program (SLP) for non-commutative `<3,5,5>` matrix multiplication using 58 bilinear multiplications, 208 additions/subtractions, layered maximum addition depth 5, and full-path addition depth 9. It also includes tight lower bounds for the fixed output map `W` and two companion rational scalings of the original Sedoglavic-Smirnov decomposition.

## Headline Results

| Witness | U / V / W adds | Total adds | Layer depths | Max layer | Full-path adds | D | gamma |
|---|---:|---:|---|---:|---:|---:|---:|
| `lille` | 48 / 69 / 94 | 211 | 7 / 6 / 6 | 7 | 12 | 1 | 107 |
| `p52_Z_210` | 48 / 67 / 95 | 210 | 7 / 5 / 6 | 7 | 12 | 1 | 107 |
| `slp_208_depth9` | 48 / 65 / 95 | 208 | 6 / 6 / 9 | 9 | 12 | 1 | 107 |
| `slp_208_depth6` | 48 / 65 / 95 | 208 | 5 / 5 / 6 | 6 | 9 | 1 | 107 |
| `slp_208_depth5` | 48 / 65 / 95 | 208 | 5 / 5 / 5 | 5 | 9 | 1 | 107 |
| `scaled_D2` | n/a | n/a | n/a | n/a | n/a | 2 | 63 |
| `scaled_D6` | n/a | n/a | n/a | n/a | n/a | 6 | 61 |

Cost model for integer SLPs: each binary instruction computes `+x + y`, `+x - y`, `-x + y`, or `-x - y` at cost 1. Copying, sign negation, and output permutation cost 0; shifts and constant multiplications are disallowed. Layered depth resets to 0 at the start of each stage (`U`, `V`, `W`). Full-path depth carries arrival times through the 58 elementwise multiplications (taking `max(t_U, t_V)` without charging a layer for multiplication; counting multiplication as one layer raises full-path depth from 9 to 10). No SLP addition counts are claimed for `scaled_D2` or `scaled_D6`.

For the fixed 58-term output map `W` of `slp_208_depth5`, any signed binary SLP requires at least 95 additions, and any 95-addition SLP has output-layer depth at least 5. `LOWER_BOUND.md` gives the full combinatorial proof. Three independent checkers (`verifiers/incidence.cpp`, `verifiers/radix.cpp`, and `verifiers/cuts.py`) confirm all 50 finite relation tables and 186,250 candidate coefficient vectors (`177,988` primitive, `1,320` tautologies, `150` anchor matches, `192` adjacent matches, `4` stage-1 exceptions).

Unrolled binary-tree capacity bounds (`verifiers/bounds.py`) give stage floors `[3, 4, 4]`, fixed-terms full-path floor `7` (load `86` at output 4), and scheduled-inputs full-path floor `8` (load `170` at output 4, versus achieved `9`).

## Verification Boundary and Scope

- **Zero Lean formalization**: This package contains `0` `.lean` files and makes no Lean verification claim. All verification runs in standalone Python 3 (stdlib only) and freshly compiled C++17 (`g++ -std=c++17 -O1`).
- **What is proved**: Exact correctness of all 7 schemes over `Z` or `Q` (5,625 tensor entries each, plus direct execution on all 375 matrix-unit pairs for the 5 integer SLPs), provenance of `scaled_D2` and `scaled_D6`, exact 2-step integer lineage from `p52_Z_210` to `slp_208_depth9`, exact 10-register rewrite from `slp_208_depth6` to `slp_208_depth5`, fixed-`W` bounds (`>= 95` adds, depth `>= 5` at 95 adds), and rejection of 34 destructive negative controls.
- **What is not proved**: Global optimality of 208 additions across all three layers, impossibility of output depth `< 5` when using `>= 96` output additions, full-path depth `< 9` if input layers change, existence or non-existence of a 57-multiplication decomposition for `<3,5,5>`, and wall-clock runtime speedups on hardware.

## Reproduce

Requirements: Python 3.10+ (stdlib only) and `g++` with C++17 and `__int128` support.

```bash
env -i PATH="/usr/bin:/bin" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 -IB verify_all.py
```

Or run `bash reproduce_all.sh`. Compiled binaries and perturbed negative-control files are created in a temporary directory and cleaned up automatically.

## Package Layout

- `verify_all.py`: end-to-end verification harness (source hygiene, compilation, 7 witnesses, lineage/origin/rewrite/bounds, triple fixed-`W` check, 34 destructive negative controls).
- `reproduce_all.sh`: single-threaded reproducible wrapper.
- `LOWER_BOUND.md`: self-contained proof of the fixed-`W` addition and depth lower bounds.
- `witnesses/`: 7 schemes in `brent-v1` format with companion JSON programs or scaling exponents.
- `verifiers/`: independent exact Python and C++17 checkers (`verify_brent.py`, `evaluate.cpp`, `cold.py`, `scalar.py`, `origin.py`, `lineage.py`, `rewrite.py`, `bounds.py`, `incidence.cpp`, `radix.cpp`, `cuts.py`).

## Provenance

The baseline decomposition `witnesses/lille.brent` originates from Alexandre Sedoglavic and Alexey V. Smirnov (2021), *The tensor rank of 5x5 matrices multiplication is bounded by 98 and its border rank by 89* (`arXiv:2101.12568v2`), distributed via the Lille Fast Matrix Multiplication catalogue (`https://fmm.univ-lille.fr/3x5x5.html`).
