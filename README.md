# Sim

An independent computational study of exact matching under edge deletion. Download or clone this repository and open `index.html` in a browser to edit a graph. The [three-page research brief](research-brief.pdf) can also be read directly on GitHub. The full technical report is in `report.html`. Local files support the entire experiment interface. Internet access is needed only for external references.

## What the archive establishes

- **Literature result.** Karzanov’s parity condition holds for every red/blue colouring of a complete balanced bipartite graph. The 2024 paper extends the argument to additional graph classes. Numbered statements in the report refer to its full arXiv version. [Definition 5 and Section 4](https://arxiv.org/html/2401.03924v1#S4)
- **Exhaustively verified.** Enumeration and subset DP produced identical spectra for all 43,046,721 labelled four-by-four matrices over missing, blue and red. Among 65,536 complete colourings, 290 had an ordinary interior gap and zero had a same-parity gap. The first parity failure occurred at four edge deletions. [Census](results/census.json) · [Implementation](src/census.mjs)
- **Proven.** At eight deletions a violation on four vertices per side must consist of one alternating 8-cycle. The hand count gives 144 labelled violating colourings. [Proof and witness](report.html#witness)
- **Experimentally supported.** A third, binary integer solver agreed with the permutation oracle on all 527 tested graph–target decisions across 97 cases. All positive witnesses were checked in integer arithmetic. [Validation record](results/validation.json) · [Model](src/ilp.py)
- **Literature result.** Figures 4 and 5 of the full 2024 paper give eight-vertex counterexamples with feasible red counts {0, 1, 3, 4}, including a bipartite interval graph. This census determines the minimum deletion count for a violation in K₄,₄ and how many labelled configurations violate the property at each deletion count. [Published examples](https://arxiv.org/html/2401.03924v1#S4.SS2) · [Census witness](report.html#witness)

## Use the simulator

Select a graph family or the first violating instance. Select a spectrum row to choose the exact red target. The graph highlights a certified matching when one exists. Arrow controls page through multiple witnesses for that target. In **Edit matrix**, each click cycles one position through missing, blue and red. For the cycle, complete and nested families the size selector reconstructs the chosen family. For a custom graph or the four-by-four witness, resizing preserves the overlapping entries and fills new entries blue. **Export JSON** saves the current matrix, target, witness and spectrum. [Browser solvers](ui/solver.js) · [Interaction code](ui/explorer.js)

The census is a frozen finite experiment. Editing the live matrix changes its results and leaves the reference population available for comparison. Click a deletion stratum to inspect the population size, the number admitting a perfect matching, and the violation count. Expand the table to see every stratum. [Experiment design](report.html#design)

## Reproduce locally

The recorded run used Node.js 26.5.1, Python 3.15.2 and the double-precision lp_solve shared library 5.5.0.10. The reference code uses the Python standard library. For the integer-solver step install lp_solve 5.5 with its shared library. The binding uses the system library search or the path in the environment variable `LPSOLVE_LIBRARY`. This can point to an installed .so, .dylib or compatible DLL. [lp_solve API](https://lpsolve.sourceforge.net/5.5/lp_solveAPIreference.htm) · [Validation metadata](results/validation.json)

Run these commands in the extracted project directory. They create a separate local run so the archived evidence stays available for comparison.

```sh
mkdir -p rerun
node --version
python3 --version
node src/census.mjs 4 > rerun/census.json
python3 -B src/validate.py rerun/census.json > rerun/validation.json
node src/test.mjs
```

The census aborts on any spectrum disagreement, stratum size error or mismatch in the independently counted matching incidences. The validation script aborts on mismatched targets, inconclusive ILP status, bad certificates or failed invariants. The test suite checks the live solver against the saved validation corpus and a separate oracle on all 19,683 ternary three-by-three matrices. The full validation JSON includes interpreter and solver versions. Numeric census results are deterministic. The exact sampled matrices are also archived for inspection across Python versions. [Census](src/census.mjs) · [Validation protocol](src/validate.py) · [Regression suite](src/test.mjs)

Use the following to compare records. Environment metadata can differ. The second command compares the complete census without depending on serialization whitespace.

```sh
python3 -m json.tool rerun/validation.json
python3 -c "import json; from pathlib import Path; a,b=(json.loads(Path(p).read_text()) for p in ('rerun/census.json','results/census.json')); raise SystemExit(0 if a==b else 1)"
```

To solve an exported matrix from the terminal use `python3 src/exact.py matching-instance.json`. It accepts either a JSON matrix or the explorer export and returns counts, multiplicities, a witness for each count, and parity holes. The joint enumeration/DP CLI permits orders 1–9. The census CLI permits orders 1–4. The explorer permits orders 2–8. These explicit limits reflect their different enumeration and storage costs. [Exact solvers](src/exact.py) · [Live solver](ui/solver.js) · [Census](src/census.mjs)

The report and notebook can be rebuilt with `python3 -B src/build.py`. This reads the evidence under `results/` and checks the audit’s census checksum before rendering. To render a fresh order-four run, use a copy of the project and copy the two successful rerun JSON files into its `results/` directory first. The PDF can be regenerated with ReportLab installed using `python3 src/brief.py`. The presentation templates and reference catalogue are under `ui/`. [Builder](src/build.py) · [Sources](ui/references.json)

## Data conventions

- In the matrix, −1 denotes a missing edge, 0 blue and 1 red. Python and JSON witnesses list zero-based columns in consecutive row order. The UI and report display one-based vertex labels.
- Each census stratum stores counts of final **labelled** ternary matrices. `spectra` maps a decimal bit mask to a frequency. Bit *k* is set precisely when *k* is feasible. Mask zero means that the graph has no perfect matching.
- `ordinaryGapGraphs` and `violationGraphs` count graphs. `minMaxFalseTargets` and `parityFalseTargets` count individual infeasible graph–target pairs incorrectly accepted by each shortcut. `matchingIncidences` sums perfect-matching multiplicities over the entire stratum. [Report definitions](report.html#design) · [Archive](results/census.json)
- In the integer audit, a null entry in `ilpWitnessByTarget` records a solver infeasibility result that agreed with independent enumeration. Each array entry is a checked witness. The underlying matrices and solver versions are included. [Targets and witnesses](results/validation.json)

## Project credits

Sumat Dhuwariya, independent project. The code and report were prepared with AI assistance. The [literature and methods](ui/references.json) and [validation records](results/validation.json) document the basis for the study.
