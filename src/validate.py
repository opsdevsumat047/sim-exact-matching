"""Rebuild the independent validation record from the census and fixed seed."""
import argparse
import hashlib
import json
import platform
import random
from pathlib import Path

from exact import enumerate_matchings, parity_holes, subset_dp, valid_witness
from ilp import IntegerSolver


def check(truth, message):
    if not truth:
        raise AssertionError(message)


def validate_run(census_path, seed, replicates):
    census_bytes = census_path.read_bytes()
    census = json.loads(census_bytes)
    n = census["n"]
    rng = random.Random(seed)
    solver = IntegerSolver()
    cases = []

    def add(name, matrix):
        cases.append((name, matrix))

    def draw(n, d):
        missing = set(rng.sample(range(n*n), d))
        return [[-1 if i*n+j in missing else rng.randrange(2) for j in range(n)] for i in range(n)]

    for row in census["strata"]:
        d = row["deleted"]
        for i in range(replicates):
            add(f"stratum-{d}/draw-{i}", draw(n,d))
        if row["firstViolation"]:
            add(f"witness-{d}", row["firstViolation"]["matrix"])
            counts = subset_dp(row["firstViolation"]["matrix"])
            check(sorted(counts) == row["firstViolation"]["counts"], "stored witness spectrum")
            check(parity_holes(counts) == row["firstViolation"]["parityMissing"], "stored witness parity")

    for size in (2,3,4,6,8):
        add(f"alternating-cycle-{2*size}", [[1 if i==j else 0 if (i+1)%size==j else -1
                                              for j in range(size)] for i in range(size)])
    add("Hall obstruction", [[0,-1,-1],[1,-1,-1],[-1,0,1]])
    add("all red", [[1]*n for _ in range(n)])
    add("all blue", [[0]*n for _ in range(n)])
    for size in (5,6,7,8):
        for i in range(replicates):
            add(f"larger-{size}/draw-{i}", draw(size,rng.randrange(size*size+1)))

    records = []
    confusion = {"tp":0,"fp":0,"tn":0,"fn":0}
    for name, graph in cases:
        expected, witnesses = enumerate_matchings(graph)
        counts = subset_dp(graph)
        check(counts == set(expected), name+" spectrum")
        size = len(graph)
        for k, cols in witnesses.items():
            check(valid_witness(graph, cols, k), name+" witness")
        check(subset_dp([list(row) for row in zip(*graph)]) == counts, name+" transpose")
        complement = [[1-x if x >= 0 else -1 for x in row] for row in graph]
        check(subset_dp(complement) == {size-k for k in counts}, name+" colour swap")
        rows, cols = rng.sample(range(size),size), rng.sample(range(size),size)
        check(subset_dp([[graph[i][j] for j in cols] for i in rows]) == counts, name+" relabelling")
        reduced = [row[:] for row in graph]
        eligible = [(i,j) for i in range(size) for j in range(size) if graph[i][j] >= 0]
        if eligible:
            i,j = rng.choice(eligible)
            reduced[i][j] = -1
            check(subset_dp(reduced) <= counts, name+" deletion")
        calls = []
        for k in range(size+1):
            certificate = solver.decide(graph,k)
            feasible = certificate is not None
            actual = k in counts
            key = ("t" if feasible == actual else "f") + ("p" if feasible else "n")
            confusion[key] += 1
            check(feasible == actual, name+f" ILP k={k}")
            calls.append(certificate)
        records.append({"name":name,"matrix":graph,"feasible":sorted(counts),"ilpWitnessByTarget":calls})
    return {"seed":seed,"replicatesPerStratum":replicates,"n":n,
            "python":platform.python_version(),"lpSolveVersion":solver.version,
            "censusSha256":hashlib.sha256(census_bytes).hexdigest(),
            "graphs":len(records),"targetDecisions":sum(confusion.values()),
            "ilpVsEnumeration":confusion,"cases":records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("census",type=Path)
    parser.add_argument("--seed",type=int,default=20261211)
    parser.add_argument("--replicates",type=int,default=4)
    args = parser.parse_args()
    if args.replicates < 1:
        parser.error("Replicates must be positive")
    print(json.dumps(validate_run(args.census,args.seed,args.replicates),indent=2))
