"""Build the shareable research brief with ReportLab. See README for the full study."""
from pathlib import Path
import hashlib
import itertools
import json
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

root = Path(__file__).resolve().parents[1]
load = lambda path: json.loads((root/path).read_text())
census, audit = load("results/census.json"), load("results/validation.json")
assert census["n"] == 4 and hashlib.sha256((root/"results/census.json").read_bytes()).hexdigest() == audit["censusSha256"]
sources = {slug:link for _,slug,_,link,_ in load("ui/references.json")}
strata = census["strata"]
first = next(r for r in strata if r["violationGraphs"])
ink, teal, sage, line = [colors.HexColor(c) for c in ["#172d28","#16594d","#e9efdf","#c6d0bd"]]
doc = SimpleDocTemplate(str(root/"research-brief.pdf"),pagesize=A4,leftMargin=48,rightMargin=48,
                        topMargin=54,bottomMargin=46,title="Exact matching under edge deletion",
                        author="Sim | Independent computational study")
styles = {}
def style(name,font,size,leading,colour=ink,**settings):
    styles[name]=ParagraphStyle(name,fontName=font,fontSize=size,leading=leading,textColor=colour,**settings)
style("title","Times-Roman",35,38,spaceAfter=10)
style("head","Times-Roman",21,24,spaceBefore=10,spaceAfter=5)
style("sub","Helvetica-Bold",11,14,spaceBefore=9,spaceAfter=3)
style("tag","Helvetica-Bold",8,11,teal,spaceBefore=6,spaceAfter=5)
style("body","Helvetica",10,14.5,spaceAfter=6)
style("small","Helvetica",8.4,12,spaceAfter=4)
style("code","Courier",8.3,12,spaceAfter=4)
story=[]
def para(kind,content):story.append(Paragraph(content,styles[kind]))
def ref(slug,label,fragment=""):return f'<a href="{escape(sources[slug]+fragment)}" color="#16594d"><u>{escape(label)}</u></a>'
def table(headers,rows,widths,size=9):
    data=[headers]+rows
    t=Table(data,colWidths=widths,repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONTNAME",(0,0),(-1,-1),"Helvetica"),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,-1),size),("TEXTCOLOR",(0,0),(-1,-1),ink),
        ("BACKGROUND",(0,0),(-1,0),sage),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f7f8f2")]),
        ("LINEBELOW",(0,-1),(-1,-1),.5,line),("ALIGN",(1,0),(-1,-1),"RIGHT"),
        ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),
        ("TOPPADDING",(0,0),(-1,-1),2.8),("BOTTOMPADDING",(0,0),(-1,-1),2.8)]))
    story.extend([t,Spacer(1,7)])
def header(canvas,document):
    w,h=A4
    canvas.setFillColor(teal);canvas.rect(0,h-5,w,5,fill=1,stroke=0)
    canvas.setFont("Helvetica-Bold",9);canvas.drawString(48,h-32,"Sim")
    canvas.setFont("Helvetica",9);canvas.drawRightString(w-48,h-32,"Independent computational study  /  December 2026")
    canvas.setStrokeColor(line);canvas.line(48,34,w-48,34)
    canvas.setFont("Helvetica",8);canvas.drawString(48,22,"Exact matching under structural constraints")
    canvas.drawRightString(w-48,22,str(document.page))

para("tag","RESEARCH BRIEF  /  GRAPH THEORY")
para("title","Exact matching under edge deletion")
para("body","How many eligible edges must be removed from a complete four-by-four bipartite graph before a colouring can violate Karzanov's parity condition?")
para("head","Finding")
para("body",f"<b>{first['deleted']} deletions suffice.</b> Below that deletion count, every colouring passed. At the first failing stratum, {first['violationGraphs']:,} of {first['instances']:,} labelled configurations had a missing same-parity target. Two exact algorithms agreed on every spectrum in the full population.")
table(["Exhaustively verified","Count"],[
    ["Labelled matrices with red, blue or absent edges",f"{census['total']:,}"],
    ["Colourings of the complete support",f"{strata[0]['instances']:,}"],
    ["Complete colourings with any interior gap",f"{strata[0]['ordinaryGapGraphs']:,}"],
    ["Complete colourings violating the parity condition",f"{strata[0]['violationGraphs']:,}"],
    ["Violating configurations across all deletion counts",f"{sum(r['violationGraphs'] for r in strata):,}"]],[355,130])
para("small","Evidence files in the companion archive: results/census.json and src/census.mjs.")
para("head","What counts as a failure?")
para("body","A perfect matching pairs every left vertex with a distinct right vertex. Its red count is the number of selected red edges. Collect all attainable counts into a set S. A parity violation requires attainable endpoints of the same parity and an absent count of that parity strictly between them.")
para("body","For S = {0, 2}, the target 1 is impossible and the parity condition holds. For S = {0, 4}, target 2 is impossible and violates the condition. For the empty set, every target is infeasible and the universally quantified parity condition holds vacuously.")
para("tag","LITERATURE RESULT")
para("body","The complete balanced bipartite case follows from Karzanov's characterization. The 2024 paper extends the property to chain, unit interval and complete multipartite graphs. Its proof uses alternating-cycle modifications to replace a bracketing pair with one of smaller rank until an endpoint supplies the target. The graph-class assumption enters through the existence of those modifications. "+ref("dense","El Maalouly, Haslebacher & Wulf, Sec. 4 and Appendix B.1."))
para("small","Figures 4 and 5 give eight-vertex graphs with feasible counts {0, 1, 3, 4}, including a bipartite interval graph. The census determines the minimum number of deletions for a violation in K<sub>4,4</sub> and the number of violating colourings at each deletion count. "+ref("dense","Published examples, Sec. 4.2.","#S4.SS2"))
story.append(PageBreak())
para("tag","EXHAUSTIVELY VERIFIED  /  EXPERIMENTAL DESIGN")
para("title","The deletion census")
para("body","Fix d missing positions, colour every remaining position red or blue, and count each final labelled matrix once. The stratum size is C(16,d) times 2 raised to (16-d). Matchable counts only configurations admitting a perfect matching. Each of the last two columns counts graphs with at least one gap.")
table(["Deleted","Labelled graphs","Matchable","Ordinary gap","Parity violation"],
      [[str(r["deleted"])]+[f"{r[k]:,}" for k in ["instances","matchable","ordinaryGapGraphs","violationGraphs"]] for r in strata],
      [58,120,104,101,102],8.6)
para("head","Why the eight-deletion row can be counted by hand")
para("tag","PROVEN")
para("body","At order four the only possible same-parity hole is 2 bracketed by 0 and 4. The corresponding all-blue and all-red perfect matchings are disjoint, requiring at least eight edges. If exactly eight remain, their union is either a single alternating 8-cycle or two alternating 4-cycles.")
para("body","In two 4-cycles one can switch a single component to obtain exactly two red edges. In an 8-cycle the first choice forces the other three edges, giving only counts 0 and 4. Choose the red matching in 4! ways. Relative to it the blue matching must be one cyclic permutation of the four rows, giving 3! possibilities. Each colouring identifies both matchings uniquely. Thus 4! × 3! = 144, in agreement with the census.")
para("small","The same eight-edge requirement explains the zeros beyond eight deletions. The full histogram for every deletion count and a witness for each failing stratum are in results/census.json.")
story.append(PageBreak())
para("tag","VERIFICATION  /  COUNTEREXAMPLE ANALYSIS")
para("title","From an instance to a certificate")
para("body","In the first failing stratum, take the following four rows in column order. R is red, B is blue and a dot denotes an absent edge. The right column lists every feasible assignment as the chosen column numbers in row order, grouped by red count.")
matrix=first["firstViolation"]["matrix"]
assignments={}
for p in itertools.permutations(range(4)):
    values=[r[j] for r,j in zip(matrix,p)]
    if -1 not in values:assignments.setdefault(sum(values),[]).append("".join(str(j+1) for j in p))
table(["Row","Edge colours","Red count","Assignments"],
      [[str(i+1),"   ".join({-1:".",0:"B",1:"R"}[v] for v in matrix[i]),str(k),", ".join(assignments[k])]
       for i,k in enumerate(sorted(assignments))],[48,110,93,234])
para("body","The last two rows admit three distinct-column choices. Each leaves two ways to assign the unrestricted first two rows. These six assignments exhaust the graph and certify the absence of target 2.")
para("head","Independent checks")
para("body","Permutation enumeration rejects bijections containing absent edges. Subset DP stores all red counts reachable after assigning the first |T| rows to the column set T. Appending an unused eligible column shifts the counts by its colour. Removing the last assignment proves the recurrence by induction. These solvers take O(n · n!) and O(n² 2<super>n</super>) time respectively with explicit Boolean count states. See src/exact.py and src/census.mjs.")
para("body","The integer model uses binary edge variables, row and column sums of one, zero bounds on absent edges, and a red-edge sum equal to the target. Every feasible solver output was rechecked as a discrete coloured permutation. "+ref("assign","Assignment formulation.")+" "+ref("status","lp_solve status codes."))
positive=sum(int(m).bit_count()*f for r in strata for m,f in r["spectra"].items())
negative=5*census["total"]-positive
ilp=audit["ilpVsEnumeration"]
table(["Decision rule","True yes","False yes","True no","False no"],[
    [name,f"{positive:,}",f"{errors:,}",f"{negative-errors:,}","0"]
    for name,errors in [("Overall range",sum(r["minMaxFalseTargets"] for r in strata)),
                        ("Parity range",sum(r["parityFalseTargets"] for r in strata))]]+
    [["ILP audit only",str(ilp["tp"]),str(ilp["fp"]),str(ilp["tn"]),str(ilp["fn"])]],[106,105,87,104,83],8.6)
para("small",f"The range rules cover all five targets for every labelled graph. The ILP row covers {audit['targetDecisions']} decisions on {audit['graphs']} constructed and seeded test cases. Their denominators differ. Evidence: results/census.json and results/validation.json.")
para("head","Limits and provenance")
para("body","Density alone cannot determine an individual graph's spectrum. The census counts labelled configurations and includes graphs lacking a perfect matching. The mixed ILP audit measures agreement on its test cases. The paper's polynomial-time graph-class algorithm lies outside the implementation. See report.html for the claim-by-claim evidence and README.md for reproduction commands.")
para("small","This independent study used AI assistance in preparing the code, report and simulator. "+ref("background","STACS 2023 problem formulation."))
doc.build(story,onFirstPage=header,onLaterPages=header)
