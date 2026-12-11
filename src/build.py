"""Render the frozen four-by-four study from its verified machine-readable evidence."""
import hashlib
import html
import itertools
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text())


def table(headings, rows):
    def cell(tag, value):
        return f"<{tag}>{html.escape(str(value))}</{tag}>"
    columns = "".join(cell("th", h) for h in headings)
    body = "".join("<tr>"+"".join(cell("td", v) for v in row)+"</tr>" for row in rows)
    return f'<table class="datagrid"><thead><tr>{columns}</tr></thead><tbody>{body}</tbody></table>'


def references():
    items = read("ui/references.json")
    groups = []
    for external, label in [(True, "Literature & methods"), (False, "Data & reproducibility")]:
        links = []
        for key, slug, title, href, desc in items:
            if href.startswith("https://") != external:
                continue
            link = html.escape(href, quote=True)
            links.append(f'<div class="ref" id="ref-{slug}"><span>[{key}]</span><div>'
                         f'<a href="{link}">{html.escape(title)} ↗</a>'
                         f'<small>{html.escape(desc)}</small></div></div>')
        groups.append(f'<div class="refgroup"><h3>{label}</h3>{"".join(links)}</div>')
    return '<div class="refgroups">'+''.join(groups)+'</div>'


def build():
    data = read("results/census.json")
    audit = read("results/validation.json")
    digest = hashlib.sha256((ROOT/"results/census.json").read_bytes()).hexdigest()
    if digest != audit["censusSha256"] or data["n"] != 4:
        raise ValueError("This report requires a matching audit and the order-four study.")
    strata = data["strata"]
    # The hand calculation in the report uses the specific canonical witness.
    # Derive the lower-row cases; the two upper rows must be unrestricted.
    first = next(row for row in strata if row["violationGraphs"])
    graph = first["firstViolation"]["matrix"]
    available = [[j+1 for j,v in enumerate(row) if v>=0] for row in graph]
    pairs = [(a,b) for a in available[2] for b in available[3] if a!=b]
    witness_rows = []
    for perm in itertools.permutations(range(len(graph))):
        colours = [row[j] for row,j in zip(graph,perm)]
        if -1 not in colours:
            witness_rows.append((" ".join(str(j+1) for j in perm), " ".join(("B","R")[v] for v in colours), sum(colours)))
    strata_table = table(["Deleted","Labelled graphs","Matchable","Ordinary gap","Parity violation"],
                         [[r["deleted"], *(f'{r[k]:,}' for k in
                             ["instances","matchable","ordinaryGapGraphs","violationGraphs"])] for r in strata])
    actual_yes = sum(int(mask).bit_count()*count for row in strata for mask,count in row["spectra"].items())
    actual_no = (data["n"]+1)*data["total"]-actual_yes
    fp = sum(r["minMaxFalseTargets"] for r in strata)
    parity_fp = sum(r["parityFalseTargets"] for r in strata)
    ilp = audit["ilpVsEnumeration"]
    values = {
        "total":data["total"], "threshold":first["deleted"], "first_viols":first["violationGraphs"],
        "first_total":first["instances"], "all_viols":sum(r["violationGraphs"] for r in strata),
        "complete_total":strata[0]["instances"], "perms":data["matchingsPerCompleteGraph"],
        "baseline_gaps":strata[0]["ordinaryGapGraphs"], "baseline_violations":strata[0]["violationGraphs"],
        "baseline_fp":strata[0]["minMaxFalseTargets"], "parity_fp":parity_fp, "cycle_total":strata[8]["violationGraphs"],
        "target_calls":audit["targetDecisions"],"validation_graphs":audit["graphs"], "ilp_positive":ilp["tp"],
        "ilp_negative":ilp["tn"],"ilp_fp":ilp["fp"],"ilp_fn":ilp["fn"],"replicates":audit["replicatesPerStratum"],
        "lp_version":audit["lpSolveVersion"], "seed":str(audit["seed"]),
        "matrix":"       v1  v2  v3  v4\n"+"\n".join("u"+str(i+1)+"     "+"   ".join({-1:"·",0:"B",1:"R"}[v] for v in row) for i,row in enumerate(graph)),
        "witness_table":table(["Columns for rows 1–4","Selected colours","Red count"],witness_rows),
        "pairs":", ".join(f"({a},{b})" for a,b in pairs),
        "census_table":strata_table, "references":references(),
        "confusion_table":table(["Rule","True yes","False yes","True no","False no"],
            [[name, f"{actual_yes:,}", f"{errors:,}", f"{actual_no-errors:,}", "0"]
             for name,errors in [("Overall range",fp),("Parity-specific range",parity_fp)]]),
        "archive":json.dumps(data,separators=(",",":")),
    }
    if not all(len(available[i]) == data["n"] for i in (0,1)):
        raise ValueError("The canonical witness changed. Review the hand proof.")
    for template, destination in [("explorer","index"),("report","report")]:
        source = (ROOT/f"ui/{template}.html").read_text()
        def replace(match):
            value = values[match.group(1)]
            return f"{value:,}" if type(value) is int else str(value)
        (ROOT/f"{destination}.html").write_text(re.sub(r"@@(\w+)@@",replace,source))


if __name__ == "__main__":
    build()
