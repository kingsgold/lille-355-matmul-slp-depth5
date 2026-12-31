#!/usr/bin/env python3
"""Self-contained cold verification harness for the <3,5,5> SLP release."""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
ABS_PATH_RE = re.compile(
    r"(?:/[h]ome/|/[U]sers/|/[t]mp/|/[p]rivate/[t]mp/|[f]ile:///|[A-Za-z]:\\[U]sers\\)"
)
PRIVATE_IP_RE = re.compile(
    r"\b(?:10\.\d{1,3}|127\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01])|"
    r"100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d{1,3}\.\d{1,3}\b"
)
DISALLOWED_DIRS = {"__pycache__", ".git", ".lake", ".venv", "node_modules"}
DISALLOWED_SUFFIXES = {".o", ".so", ".pyc", ".pyo", ".olean", ".a", ".exe", ".dll", ".dylib"}
MAX_FILE_BYTES = 2 * 1024 * 1024

EXPECTED_FINITE = {
    "tables": 50,
    "depth": 7,
    "leaves": 186250,
    "primitive": 177988,
    "tautology": 1320,
    "anchor": 150,
    "adjacent": 192,
    "exception": 4,
}
FINITE_LABELS = [
    "tables",
    "depth",
    "leaves",
    "primitive",
    "tautology",
    "anchor",
    "adjacent",
    "exception",
]

WITNESSES = [
    ("lille", 1, "107", 211, [48, 69, 94], [7, 6, 6], 7, 12),
    ("p52_Z_210", 1, "107", 210, [48, 67, 95], [7, 5, 6], 7, 12),
    ("scaled_D2", 2, "63", None, None, None, None, None),
    ("scaled_D6", 6, "61", None, None, None, None, None),
    ("slp_208_depth9", 1, "107", 208, [48, 65, 95], [6, 6, 9], 9, 12),
    ("slp_208_depth6", 1, "107", 208, [48, 65, 95], [5, 5, 6], 6, 9),
    ("slp_208_depth5", 1, "107", 208, [48, 65, 95], [5, 5, 5], 5, 9),
]

TARGET_ARRIVALS = [8, 9, 6, 9, 8, 6, 7, 8, 8, 7, 7, 7, 8, 8, 7]
TARGET_LAYER_DEPTHS = [5, 5, 4, 5, 5, 4, 4, 5, 4, 4, 4, 4, 5, 5, 4]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def check_hygiene(root):
    file_count = 0
    max_bytes = 0
    for dirpath, dirnames, filenames in os.walk(root):
        for dname in dirnames:
            need(dname not in DISALLOWED_DIRS, f"disallowed directory: {dname}")
            full_d = Path(dirpath) / dname
            need(not full_d.is_symlink(), f"symlink directory: {full_d.name}")
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            rel = fpath.relative_to(root).as_posix()
            need(not fpath.is_symlink(), f"symlink file: {rel}")
            low = fname.lower()
            need(low != "status.md" and not low.startswith("readme_for_"), f"disallowed file: {rel}")
            need(fpath.suffix.lower() not in DISALLOWED_SUFFIXES, f"disallowed suffix: {rel}")
            size = fpath.stat().st_size
            need(size <= MAX_FILE_BYTES, f"file exceeds 2 MiB: {rel}")
            raw = fpath.read_bytes()
            need(all(b < 128 for b in raw), f"non-ASCII byte in: {rel}")
            text = raw.decode("ascii")
            need(not EMAIL_RE.search(text), f"email pattern in: {rel}")
            need(not ABS_PATH_RE.search(text), f"absolute path pattern in: {rel}")
            need(not PRIVATE_IP_RE.search(text), f"private IP pattern in: {rel}")
            file_count += 1
            if size > max_bytes:
                max_bytes = size
    return {"files_scanned": file_count, "max_file_bytes": max_bytes, "issues": 0}


def run_exact(argv, expected_stdout):
    proc = subprocess.run(argv, check=True, capture_output=True, text=True)
    need(proc.stdout.strip() == expected_stdout and not proc.stderr, f"unexpected output from {argv[0]}")
    return expected_stdout


def qualify_target(metrics):
    need(metrics["products"] == 58 and metrics["D"] == 1 and metrics["gamma"] == "107", "scheme")
    need(metrics["counts"] == [48, 65, 95] and metrics["additions"] == 208, "cost")
    need(metrics["depths"] == [5, 5, 5] and metrics["max_layer"] == 5, "layer cap")
    need(metrics["full_path_additions"] <= 9, "path cap")


def verify_witness(cold, eval_exe, stem, D):
    info = cold["measure"](stem, D)
    brent_path = str(stem) + ".brent"
    ring = "Z" if D == 1 else "Q"
    args = [brent_path, "3", "5", "5", "58", ring]
    info["repo_python"] = run_exact(
        [sys.executable, "-IB", str(ROOT / "verifiers" / "verify_brent.py"), *args],
        "OK 5625",
    )
    info["cold_cpp"] = run_exact([str(eval_exe), *args], f"OK 5625 {2 if D == 6 else 1}")
    if D == 1:
        run_exact(
            [sys.executable, "-IB", str(ROOT / "verifiers" / "scalar.py"), str(stem) + ".json"],
            "OK 375",
        )
        info["unit_pairs"] = 375
    return info


def run_circuit_controls(cold, scalar, target_stem, depth6_stem, d2_stem):
    data = target_stem.with_suffix(".brent").read_text("ascii")
    terms = cold["decode"](data, 1)
    doc = cold["read_doc"](target_stem.with_suffix(".json"))
    verdicts = {}

    def reject(label, reason, action):
        try:
            action()
        except (ValueError, ArithmeticError) as exc:
            need(str(exc) == reason, f"unexpected failure for {label}: {exc}")
            verdicts[label] = reason
        else:
            raise RuntimeError(f"negative control accepted: {label}")

    reject("drop term", "rank", lambda: cold["decode"]("\n".join(data.splitlines()[:-1]), 1))
    reject("wrong dimensions", "header", lambda: cold["decode"](data.replace("3 5 5", "5 3 5", 1), 1))
    reject("fractional coefficient", "coefficient", lambda: cold["decode"](data.replace(" 1 ", " 1/2 ", 1), 1))
    for j in range(3):
        bad = copy.deepcopy(terms)
        bad[0][j] = tuple(-v for v in bad[0][j])
        reject("negate term 1 " + "UVW"[j], "Brent", lambda b=bad: cold["contract"](b, 1))
    wrong = copy.deepcopy(terms)
    wrong[0][1], wrong[1][1] = wrong[1][1], wrong[0][1]
    reject("swap V factors", "Brent", lambda: cold["contract"](wrong, 1))

    def trial(label, reason, mutate, stage=0, run_scalar=False):
        prog = copy.deepcopy(doc)
        mutate(prog["programs"][stage])
        reject(label, reason, lambda: cold["circuit"](terms, prog))
        if run_scalar:
            reject("execute " + label, "unit product", lambda: scalar["test"](prog))

    for stage in range(3):
        trial(
            "reverse sign " + "UVW"[stage],
            "linear map",
            lambda p: p["outputs"].__setitem__(0, -p["outputs"][0]),
            stage,
            True,
        )
    for label, idx in [
        ("zero", 0),
        ("forward", 16),
        ("negative forward", -16),
        ("boolean", True),
        ("floating", 1.0),
    ]:
        trial(label, "reference", lambda p, v=idx: p["ops"][0].__setitem__(0, v))
    trial("ternary", "binary", lambda p: p["ops"][0].append(1))

    bad_bill = copy.deepcopy(doc)
    bad_bill["counts"][2] -= 1
    reject("undercount", "billing", lambda: cold["circuit"](terms, bad_bill))

    bad_dead = copy.deepcopy(doc)
    bad_dead["counts"][2] += 1
    bad_dead["programs"][2]["ops"].append([1, -1])
    reject("dead sum", "unused", lambda: cold["circuit"](terms, bad_dead))

    reject("depth6 as proposed improvement", "layer cap", lambda: qualify_target(cold["measure"](depth6_stem, 1)))
    reject("wrong LCM", "denominator", lambda: cold["decode"](d2_stem.with_suffix(".brent").read_text("ascii"), 6))
    return verdicts


def run_boundary_controls(eval_exe, inc_exe, rad_exe, cuts, build_dir, target_brent):
    rows = target_brent.read_text("ascii").splitlines()
    verdicts = {}
    for label, line_idx, col_idx in [
        ("path relation", 1, 0),
        ("support at output 4", 50, 3),
        ("forbidden ancestor", 24, 3),
    ]:
        bad = rows.copy()
        prefix, tail = bad[line_idx].rsplit("|", 1)
        vec = list(map(int, tail.split()))
        vec[col_idx] = -vec[col_idx] if line_idx == 1 else 1 - vec[col_idx]
        bad[line_idx] = prefix + "| " + " ".join(map(str, vec))
        bad_file = build_dir / f"perturbed_{line_idx}.brent"
        bad_file.write_text("\n".join(bad) + "\n", "ascii")

        for prog, expected_err in ((inc_exe, "incidence test failed"), (rad_exe, "radix mismatch")):
            proc = subprocess.run([str(prog), str(bad_file)], text=True, capture_output=True)
            need(
                proc.returncode == 1 and proc.stderr.strip() == expected_err,
                f"accepted corrupt relation in {prog.name}: {label}",
            )
            verdicts[f"{prog.name} {label}"] = "rejected"

        try:
            cuts["check"](bad_file)
        except AssertionError:
            verdicts[f"tuple {label}"] = "rejected"
        else:
            raise RuntimeError(f"accepted corrupt relation in tuple checker: {label}")

        if line_idx == 1:
            for name, argv in [
                ("repo_python", [sys.executable, "-IB", str(ROOT / "verifiers" / "verify_brent.py")]),
                ("cold_cpp", [str(eval_exe)]),
            ]:
                proc = subprocess.run(
                    [*argv, str(bad_file), "3", "5", "5", "58", "Z"],
                    text=True,
                    capture_output=True,
                )
                need(
                    proc.returncode == 1 and proc.stderr.startswith("MISMATCH"),
                    f"missing Brent mismatch in {name}",
                )
                verdicts[f"{name} perturbed W"] = "MISMATCH"
    return verdicts


def verify_all():
    hygiene = check_hygiene(ROOT)
    vdir = ROOT / "verifiers"
    wdir = ROOT / "witnesses"

    cold = runpy.run_path(str(vdir / "cold.py"))
    scalar = runpy.run_path(str(vdir / "scalar.py"))
    origin = runpy.run_path(str(vdir / "origin.py"))
    lineage = runpy.run_path(str(vdir / "lineage.py"))
    rewrite = runpy.run_path(str(vdir / "rewrite.py"))
    bounds = runpy.run_path(str(vdir / "bounds.py"))
    cuts = runpy.run_path(str(vdir / "cuts.py"))

    with tempfile.TemporaryDirectory(prefix="s11_verify_") as tmp:
        build_dir = Path(tmp)
        eval_exe = build_dir / "evaluate"
        inc_exe = build_dir / "incidence"
        rad_exe = build_dir / "radix"
        for src, dst in [
            (vdir / "evaluate.cpp", eval_exe),
            (vdir / "incidence.cpp", inc_exe),
            (vdir / "radix.cpp", rad_exe),
        ]:
            subprocess.run(["g++", "-std=c++17", "-O1", str(src), "-o", str(dst)], check=True)

        results = {}
        for name, D, gamma, adds, counts, depths, max_layer, full_path in WITNESSES:
            metrics = verify_witness(cold, eval_exe, wdir / name, D)
            need(metrics["products"] == 58 and metrics["coefficients"] == 5625, f"shape mismatch: {name}")
            need(metrics["D"] == D and metrics["gamma"] == gamma, f"gamma mismatch: {name}")
            need(metrics.get("additions") == adds, f"additions mismatch: {name}")
            need(metrics.get("counts") == counts, f"counts mismatch: {name}")
            need(metrics.get("depths") == depths, f"depths mismatch: {name}")
            need(metrics.get("max_layer") == max_layer, f"max_layer mismatch: {name}")
            need(metrics.get("full_path_additions") == full_path, f"full_path mismatch: {name}")
            results[name] = metrics

        target = results["slp_208_depth5"]
        depth6 = results["slp_208_depth6"]
        qualify_target(target)
        need(target["output_arrivals"] == TARGET_ARRIVALS, "target output arrivals mismatch")
        need(target["output_layer_depths"] == TARGET_LAYER_DEPTHS, "target output layer depths mismatch")
        need(target["output_arrivals"] == depth6["output_arrivals"], "arrival times changed from depth-6")
        deltas = [a - b for a, b in zip(depth6["output_layer_depths"], target["output_layer_depths"], strict=True)]
        need(deltas == [int(i in (4, 9)) for i in range(1, 16)], "unexpected output depth deltas")
        need(target["amplification"] == depth6["amplification"], "amplification changed from depth-6")

        # Provenance of scaled rational schemes from lille.brent.
        base_terms = [[list(v) for v in t] for t in cold["decode"]((wdir / "lille.brent").read_text("ascii"), 1)]
        for name, D in (("scaled_D2", 2), ("scaled_D6", 6)):
            cand_terms = [[list(v) for v in t] for t in cold["decode"]((wdir / f"{name}.brent").read_text("ascii"), D)]
            proof = json.loads((wdir / f"{name}.json").read_text("ascii"))
            need(origin["reversal_and_scaling"](base_terms, cand_terms, proof), f"origin check failed: {name}")
            d_check, g_check = origin["stats"](cand_terms)
            need(d_check == D and g_check == results[name]["amplification"], f"origin stats mismatch: {name}")

        # Exact 2-step integer lineage and byte identity across the 208-add witnesses.
        rec = lineage["recover"](wdir / "p52_Z_210.brent")
        rows9 = lineage["integer_rows"](wdir / "slp_208_depth9.brent")
        need(rec == rows9, "lineage recovery mismatch")
        b9 = (wdir / "slp_208_depth9.brent").read_bytes()
        b6 = (wdir / "slp_208_depth6.brent").read_bytes()
        b5 = (wdir / "slp_208_depth5.brent").read_bytes()
        need(b9 == b6 == b5, "208-add decomposition files differ")

        # Exact 10-register local rewrite from depth-6 to depth-5.
        doc6 = json.loads((wdir / "slp_208_depth6.json").read_text("ascii"))
        doc5 = json.loads((wdir / "slp_208_depth5.json").read_text("ascii"))
        need(rewrite["synth"](wdir / "slp_208_depth6.json") == doc5["programs"], "rewrite synthesis mismatch")
        need(doc6["programs"][:2] == doc5["programs"][:2], "U or V program changed")

        # Unrolled binary-tree capacity bounds.
        cap = bounds["lower"](lineage["integer_rows"](wdir / "slp_208_depth5.brent"), doc5)
        need(cap["layer_floors"] == [3, 4, 4], "layer floor mismatch")
        need(cap["fixed_terms_path_floor"] == 7 and max(cap["fixed_terms_load"]) == 86, "fixed terms bound mismatch")
        need(
            cap["scheduled_inputs_path_floor"] == 8 and max(cap["scheduled_inputs_load"]) == 170,
            "scheduled inputs bound mismatch",
        )

        # Triple independent verification of the fixed-W finite relation tables.
        checked_by = {}
        target_brent = wdir / "slp_208_depth5.brent"
        for label, exe in (("incidence", inc_exe), ("radix", rad_exe)):
            proc = subprocess.run([str(exe), str(target_brent)], check=True, capture_output=True, text=True)
            tokens = proc.stdout.split()
            need(
                len(tokens) == 9
                and tokens[0] == "OK"
                and not proc.stderr
                and dict(zip(FINITE_LABELS, map(int, tokens[1:]))) == EXPECTED_FINITE,
                f"finite relation mismatch in {label}",
            )
            checked_by[label] = True
        need(cuts["check"](target_brent) == EXPECTED_FINITE, "finite relation mismatch in tuple checker")
        checked_by["tuple"] = True

        neg_circuit = run_circuit_controls(
            cold, scalar, wdir / "slp_208_depth5", wdir / "slp_208_depth6", wdir / "scaled_D2"
        )
        neg_boundary = run_boundary_controls(eval_exe, inc_exe, rad_exe, cuts, build_dir, target_brent)
        neg = {}
        neg.update(neg_circuit)
        neg.update(neg_boundary)
        need(len(neg) == 34, f"expected 34 negative controls, got {len(neg)}")

    return {
        "all_passed": True,
        "hygiene": hygiene,
        "lean_files": 0,
        "witnesses_verified": len(results),
        "witnesses": results,
        "provenance": {"scaled_D2": True, "scaled_D6": True, "lineage_p52_to_208": True, "rewrite_d6_to_d5": True},
        "capacity_bounds": cap,
        "output_lower_bound": {
            "scope": "fixed W of slp_208_depth5 only, signed binary sums",
            "distinct_nonunit": 46,
            "min_additions": 95,
            "min_depth_at_95": 5,
            "finite_relations": EXPECTED_FINITE,
            "checked_by": checked_by,
        },
        "controls_rejected": len(neg),
        "negative_controls": neg,
    }


def main():
    parser = argparse.ArgumentParser(description="Verify <3,5,5> SLP release package.")
    parser.add_argument("--json", type=Path, help="Optional output path for JSON report.")
    args = parser.parse_args()
    report = verify_all()
    payload = json.dumps(report, indent=2) + "\n"
    if args.json is not None:
        args.json.write_text(payload, "ascii")
    else:
        sys.stdout.write(payload)


if __name__ == "__main__":
    main()
