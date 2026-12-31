# Lille <3,5,5> Matrix Multiplication: 58-Mult, 208-Add/Sub, Depth-5/5/5 Integer SLP and Tight Output Lower Bound

**Author:** Zining Li (`Independent Researcher`, GitHub: `@kingsgold`)  
**Target Repository:** <https://github.com/kingsgold/lille-355-matmul-slp-depth5>  
**Release:** `v1.0.0` (`2026-12-31`)  
**License:** MIT (code) / CC-BY-4.0 (documentation and certificates)  

## Summary of Verified Results

Audited bilinear decomposition and low-depth SLP results for `<3,5,5>` matrix multiplication (`r03_pi`, `r07_codex`):
- **58 multiplications, 208 additions/subtractions, layered additive depth `5 / 5 / 5`** (full-path additive depth 9, integer `gamma = 107`, verified on 5,625 coefficients and 375 matrix-unit pairs, 31/31 negative controls).
- **Fixed-`W` output-layer tight lower bound**: treating the 58 products as independent inputs, the output map requires at least `95` binary add/sub gates, and at exactly `95` gates depth at least `5` (both achieved).
- Includes `r03_pi` `F_2` flip-component barrier (5,184 states, min exit 5 terms) and rational `gamma` reduction.

## Honest Scope & Open Boundaries

Global optimality of 208 total add/sub gates is not proved; lower depths with extra output-layer gates are not excluded; no runtime speedup benchmark claimed.

## Hygiene & Cold-Audit Record

- Packaged clean source/certificate files: `258` (3,471,499 bytes uncompressed; `1` `.lean` files scanned).
- Privacy/internal-path hits: `0` | Compiled binary hits: `0` | Forbidden Lean token hits (`sorry`/`admit`/`native_decide`/`axiom`): `0`.
- Local standalone check on staged bundle: `SYNTAX_AND_JSON_PASS` (`py_checked=80 err=0, json_checked=78 err=0; upstream cold audit receipts all_passed=True.`).
- Lean 4.36.0 / 4.37.1 proofs were previously cold-checked with `lean --trust=0` / `leanchecker -v` in isolated single-core verification runs.

## Reproduction

Inspect the per-round subdirectories included here and run their included verification scripts (Python 3 / C++17 / Lean 4.36.0+ as applicable). No proprietary datasets, internal paths, pre-built binaries, or external API keys are required.
