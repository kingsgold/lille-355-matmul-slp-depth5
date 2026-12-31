"""Move the outgoing edges of W-register 94 past a cancellation.
Register numbers on the right refer to the depth-6 output layer. Unchanged
formulas are retained and renumbered in dependency order.
"""
import json
from pathlib import Path


EDITS = {
    95: [94, -44],
    96: [31, -75],
    97: [96, 65],
    98: [94, -83],
    114: [50, 44],
    115: [114, -63],
    116: [115, 97],
    117: [104, 116],
    127: [95, 126],
    132: [97, 98],
}


def change(p, edits):
    q = {"n": p["n"], "ops": []}
    keys = {i: i for i in range(1, p["n"] + 1)}

    def get(x):
        if x < 0:
            return -get(-x)
        if x not in keys:
            a, b = edits.get(x, p["ops"][x - p["n"] - 1])
            pair = [get(a), get(b)]
            q["ops"].append(pair)
            keys[x] = p["n"] + len(q["ops"])
        return keys[x]

    q["outputs"] = list(map(get, p["outputs"]))
    return q


def synth(base_json_path):
    u, v, w = json.loads(Path(base_json_path).read_text("ascii"))["programs"]
    return [u, v, change(w, EDITS)]
