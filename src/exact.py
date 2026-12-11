"""Exact matching on square matrices. See report.html for recurrence and proof."""
import argparse
import itertools
import json
from collections import Counter
from pathlib import Path


def validate(matrix):
    if not isinstance(matrix, list) or not matrix:
        raise ValueError("Expected a nonempty square list of rows.")
    for row in matrix:
        if not isinstance(row, list) or len(row) != len(matrix):
            raise ValueError("Each row must have n entries.")
        if any(type(v) is not int or v not in (-1, 0, 1) for v in row):
            raise ValueError("Use integer -1 (missing), 0 (blue), or 1 (red).")


def enumerate_matchings(matrix):
    validate(matrix)
    histogram = Counter()
    witness = {}
    for cols in itertools.permutations(range(len(matrix))):
        values = [row[col] for row, col in zip(matrix, cols)]
        if -1 in values:
            continue
        k = sum(values)
        histogram[k] += 1
        witness.setdefault(k, list(cols))
    return histogram, witness


def subset_dp(matrix):
    validate(matrix)
    n = len(matrix)
    # A Python integer represents all reachable counts for a used-column subset.
    reachable = [0] * (1 << n)
    reachable[0] = 1
    for used in range(len(reachable)-1):
        if not reachable[used]:
            continue
        row = matrix[used.bit_count()]
        for j, colour in enumerate(row):
            bit = 1 << j
            if colour >= 0 and not used & bit:
                reachable[used | bit] |= reachable[used] << colour
    return {k for k in range(n+1) if reachable[-1] & 1 << k}


def valid_witness(matrix, cols, k):
    if len(cols) != len(matrix) or sorted(cols) != list(range(len(matrix))):
        return False
    values = [row[j] for row, j in zip(matrix, cols)]
    return -1 not in values and sum(values) == k


def parity_holes(counts):
    return sorted({k for a, b in itertools.combinations(sorted(counts), 2)
                   if a % 2 == b % 2 for k in range(a+2, b, 2) if k not in counts})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrix", type=Path, help="JSON matrix or exported simulator instance")
    args = parser.parse_args()
    obj = json.loads(args.matrix.read_text())
    graph = obj["matrix"] if isinstance(obj, dict) else obj
    validate(graph)
    if len(graph) > 9:
        parser.error("The combined CLI limits factorial enumeration to n ≤ 9.")
    hist, witnesses = enumerate_matchings(graph)
    counts = subset_dp(graph)
    if set(hist) != counts:
        raise RuntimeError("Independent solvers disagree")
    print(json.dumps({"counts": sorted(counts), "multiplicities": hist,
                      "witnessColumnsZeroBased": witnesses, "parityHoles": parity_holes(counts)}, indent=2))
