from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.chart import ScatterChart, LineChart, BarChart, Reference, Series
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter as CL

wb = Workbook()
F = "Arial"
BLUE = Font(name=F, color="0000FF"); BLACK = Font(name=F); GREEN = Font(name=F, color="008000")
BOLD = Font(name=F, bold=True); TITLE = Font(name=F, bold=True, size=14, color="1F3864")
SUB = Font(name=F, bold=True, size=11, color="1F3864"); NOTE = Font(name=F, italic=True, size=9, color="595959")
HDR_FILL = PatternFill("solid", fgColor="1F3864"); HDR_FONT = Font(name=F, bold=True, color="FFFFFF")
YEL = PatternFill("solid", fgColor="FFFF00"); KEY = PatternFill("solid", fgColor="E2EFDA")
thin = Side(style="thin", color="BFBFBF"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
M3 = '0.000'; M2 = '0.00'; PCT = '0.0%'; USD = '$#,##0;($#,##0);-'; USDK = '$#,##0.0,"K";($#,##0.0,"K");-'

def title(ws, t, sub=None):
    ws["A1"] = t; ws["A1"].font = TITLE
    if sub: ws["A2"] = sub; ws["A2"].font = NOTE
def hdr(ws, row, col, labels, width=None):
    for j, l in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=l); c.font = HDR_FONT; c.fill = HDR_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BOX
def put(ws, ref, v, font=BLACK, fmt=None, fill=None, bold=False):
    c = ws[ref]; c.value = v; c.font = Font(name=F, bold=bold, color=font.color) if bold else font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    c.border = BOX; return c
def note(ws, ref, text): ws[ref] = text; ws[ref].font = NOTE
def widths(ws, d):
    for k, v in d.items(): ws.column_dimensions[k].width = v
def fix_chart(ch):
    ch.roundedCorners = False
    if ch.legend is not None: ch.legend.overlay = False
    try:
        ch.x_axis.delete = False; ch.y_axis.delete = False
    except Exception: pass

ALTS = ["Replace entire cable plant", "Existing fiber optics + coax (hybrid)", "UTP cable", "Data network (IP)", "Web TV"]
CODES = ["REP", "HYB", "UTP", "DN", "WEB"]
C0 = [1.84, 1.50, 1.00, 0.38, 0.10]; PS = [.97, .98, .90, .60, .10]; PO = [.98, .98, .80, .20, .40]
FC = [2.5, 2.5, 2.5, 2.5, 3.5]; T3 = [2.71, 2.47, 1.83, 1.00, 2.14]; MAT = [1, 1, 1, 0, 0]

# ================= README =================
ws = wb.active; ws.title = "README"
title(ws, "Bucknell Cable TV Decision — Decision Analysis Model (Group 4)",
      "SIE 522 Term Project · Base paper: Willoughby & Zappe (2017), Journal of Modelling in Management 12(2), 291–302")
rows = [
 ("Sheet", "Section in report", "Purpose"),
 ("Inputs", "2a–2c", "All 2004 inputs from the paper (Tables 1–3) plus model parameters"),
 ("1_Calibration", "3.2.1", "Tests three payoff structures and the $M-per-scaled-unit factor that reproduce the paper's Table 3"),
 ("2_Original_Tree", "3.2.1", "Original decision tree: path probabilities, path costs, EMV rollback, ranking vs Table 3"),
 ("3_Risk_Dominance", "3.2.2", "Cumulative risk profiles, first-order stochastic dominance tests, exponential utility (CE, risk premium)"),
 ("4_Diagnosis", "3.2.3", "One-way sensitivity on P(success) of the data network, break-even test, EVPI in the original model"),
 ("5_Reformulated", "3.2.4", "Sequential model: a failed installation is followed by a fallback installation; break-even and two-way strategy region"),
 ("6_VOI_Pilot", "3.2.5a", "EVPI and EVII (Bayes' rule) of the 70-room pilot study; sensitivity to pilot reliability"),
 ("7_MC_Sim / 7_MC_Summary", "3.2.6a", "Monte Carlo simulation (5,000 iterations, native Excel): Beta probabilities, triangular costs"),
 ("8_MultiAttribute", "3.2.7a-b", "Additive utility model with swing weights; sensitivity of the ranking to the cost weight"),
 ("9_Today", "3.2.11", "Contemporary alternatives (A0, A6–A10): NPV of costs, adoption uncertainty, value of a student survey, multiattribute ranking"),
 ("10_Tree_Today", "3b.8", "Cost-only decision tree for A6–A10 with the option to switch once adoption is known (value of flexibility)"),
]
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        c = ws.cell(row=4 + i, column=1 + j, value=v); c.font = HDR_FONT if i == 0 else BLACK; c.border = BOX
        if i == 0: c.fill = HDR_FILL
r0 = 4 + len(rows) + 1
ws.cell(row=r0, column=1, value="Color convention").font = SUB
leg = [("Blue text", "Hard-coded input (from the paper or a documented team assumption)", BLUE, None),
       ("Black text", "Formula", BLACK, None), ("Green text", "Link to another sheet", GREEN, None),
       ("Yellow fill", "Key assumption — change it to test the model", BLUE, YEL),
       ("Light-green fill", "Key result", BLACK, KEY)]
for k, (a, b, fnt, fl) in enumerate(leg):
    c = ws.cell(row=r0 + 1 + k, column=1, value=a); c.font = fnt
    if fl: c.fill = fl
    ws.cell(row=r0 + 1 + k, column=2, value=b).font = BLACK
r1 = r0 + 8
ws.cell(row=r1, column=1, value="Units and notes").font = SUB
for k, t in enumerate([
 "All 2004 costs are in $ millions ($M). The paper reports installation costs and EMVs only in scaled form (UTP = 1.00) for confidentiality;",
 "failure costs ($2.5M; $3.5M for Web TV) and the obsolescence cost ($2.0M) are reported unscaled. 1_Calibration derives the factor that makes them consistent.",
 "Monte Carlo sheets use RAND(): values change on every recalculation (F9). The report quotes one run; the Python notebook gives converged values.",
 "Today's sheet (9_Today) uses current market data where available (sources in cell notes) and clearly labelled team assumptions elsewhere.",
 "Sources: Willoughby & Zappe (2017) manuscript, Tables 1–3, Figs. 2–5; Bucknell IT KB article 527; campus TV contract reports cited in 9_Today."]):
    ws.cell(row=r1 + 1 + k, column=1, value=t).font = BLACK
widths(ws, {"A": 26, "B": 20, "C": 110})

# ================= Inputs =================
I = wb.create_sheet("Inputs")
title(I, "Inputs — 2004 decision (Willoughby & Zappe, 2017)", "Blue = data from the paper or documented assumption. Yellow = key assumption.")
hdr(I, 4, 1, ["#", "Alternative", "Code", "Scaled install cost (Table 1)", "P(successful installation) (Table 2)",
              "P(obsolescence | success) (Table 2)", "Failure cost ($M)", "Paper scaled EMV (Table 3)", "Mature technology? (1 = yes)"])
for i in range(5):
    r = 5 + i
    put(I, f"A{r}", i + 1); put(I, f"B{r}", ALTS[i]); put(I, f"C{r}", CODES[i])
    put(I, f"D{r}", C0[i], BLUE, M2); put(I, f"E{r}", PS[i], BLUE, M2); put(I, f"F{r}", PO[i], BLUE, M2)
    put(I, f"G{r}", FC[i], BLUE, M2); put(I, f"H{r}", T3[i], BLUE, M2); put(I, f"I{r}", MAT[i], BLUE)
I["D4"].comment = Comment("Source: paper Table 1. Costs scaled so that UTP = 1.00 (confidentiality).", "Group 4")
I["G4"].comment = Comment("Source: paper text — $2.5M for alternatives 1–4, $3.5M for Web TV (unscaled).", "Group 4")
I["H4"].comment = Comment("Source: paper Table 3 — EMVs scaled so the data network = 1.00.", "Group 4")
I["I4"].comment = Comment("Team classification based on the paper's description: data network and Web TV are 'cutting-edge'; the rest are proven technologies.", "Group 4")
hdr(I, 11, 1, ["", "Parameter", "Value", "Unit", "Source / justification"])
params = [
 ("Obsolescence cost", 2.0, "$M", "Paper (unscaled)", False),
 ("Scale factor s ($M per scaled unit)", 1.2, "$M/unit", "Calibrated in 1_Calibration: reproduces Table 3 (SSE minimum ≈ 1.19–1.20)", True),
 ("Extra penalty after a failed installation (reformulated model)", 0.0, "$M", "Team assumption; base case 0 (only write-off + fallback). Tested in 5_Reformulated", True),
 ("Pilot reliability: P(pilot OK | full installation succeeds)", 0.90, "prob.", "Team assumption (sensitivity in 6_VOI_Pilot)", True),
 ("Pilot reliability: P(pilot OK | full installation fails)", 0.20, "prob.", "Team assumption (sensitivity in 6_VOI_Pilot)", True),
 ("Risk tolerance R (exponential utility)", 1.0, "$M", "Team assumption; CE reported for a range of R in 3_Risk_Dominance", True),
 ("Monte Carlo: Beta concentration κ (α+β)", 20, "-", "Team assumption: probabilities ~ Beta with mean = paper value", True),
 ("Monte Carlo: cost spread (±% around base)", 0.25, "%", "Team assumption: symmetric triangular distribution", True),
]
for k, (n, v, u, s, key) in enumerate(params):
    r = 12 + k
    put(I, f"B{r}", n); put(I, f"C{r}", v, BLUE, PCT if u == "%" else (M2 if isinstance(v, float) else None), YEL if key else None)
    put(I, f"D{r}", u); put(I, f"E{r}", s)
widths(I, {"A": 4, "B": 58, "C": 10, "D": 16, "E": 70, "F": 14, "G": 12, "H": 14, "I": 12})
I.row_dimensions[4].height = 48
# named refs
OBS = "Inputs!$C$12"; S = "Inputs!$C$13"; PEN = "Inputs!$C$14"; PAS = "Inputs!$C$15"; PAF = "Inputs!$C$16"
RT = "Inputs!$C$17"; KAP = "Inputs!$C$18"; SPR = "Inputs!$C$19"
def iref(col, i): return f"Inputs!${col}${5+i}"
Cc = lambda i: iref("D", i); Ps = lambda i: iref("E", i); Po = lambda i: iref("F", i); Fc = lambda i: iref("G", i)
RNG = lambda col: f"Inputs!${col}$5:${col}$9"

# ================= 1_Calibration =================
K = wb.create_sheet("1_Calibration")
title(K, "3.2.1 Model reconstruction — which payoff structure reproduces the paper's Table 3?",
      "EMV_i(s) for three candidate structures; SSE = Σ (EMV_i/EMV_DN − Table3_i)². The structure with SSE ≈ 0 is the paper's model.")
put(K, "A4", "Structure A", bold=True); put(K, "B4", "Installation cost always paid: EMV = s·C + (1−Ps)·F + Ps·Po·O")
put(K, "A5", "Structure B", bold=True); put(K, "B5", "Failure replaces installation: EMV = Ps·(s·C + Po·O) + (1−Ps)·F")
put(K, "A6", "Structure C", bold=True); put(K, "B6", "Obsolescence unconditional: EMV = s·C + (1−Ps)·F + Po·O")
hdr(K, 8, 1, ["s ($M / scaled unit)", "SSE — Structure A", "SSE — Structure B", "SSE — Structure C"])
C_, P_, O_, F_, T_ = RNG("D"), RNG("E"), RNG("F"), RNG("G"), RNG("H")
dn = 3
def emvA(s, i=None):
    if i is None: return f"({s}*{C_}+(1-{P_})*{F_}+{P_}*{O_}*{OBS})"
    return f"({s}*{Cc(i)}+(1-{Ps(i)})*{Fc(i)}+{Ps(i)}*{Po(i)}*{OBS})"
def emvB(s, i=None):
    if i is None: return f"({P_}*({s}*{C_}+{O_}*{OBS})+(1-{P_})*{F_})"
    return f"({Ps(i)}*({s}*{Cc(i)}+{Po(i)}*{OBS})+(1-{Ps(i)})*{Fc(i)})"
def emvC(s, i=None):
    if i is None: return f"({s}*{C_}+(1-{P_})*{F_}+{O_}*{OBS})"
    return f"({s}*{Cc(i)}+(1-{Ps(i)})*{Fc(i)}+{Po(i)}*{OBS})"
srow0 = 9; svals = [round(0.5 + 0.05 * k, 2) for k in range(41)]
for k, sv in enumerate(svals):
    r = srow0 + k; put(K, f"A{r}", sv, BLUE, M2)
    for col, fn in zip("BCD", (emvA, emvB, emvC)):
        put(K, f"{col}{r}", f"=SUMPRODUCT(({fn(f'$A{r}')}/{fn(f'$A{r}', dn)}-{T_})^2)", fmt='0.0000')
last = srow0 + len(svals) - 1
hdr(K, 8, 6, ["Result", "Structure A", "Structure B", "Structure C"])
put(K, "F9", "Minimum SSE", bold=True); put(K, "F10", "s at minimum", bold=True)
for col, src in zip("GHI", "BCD"):
    put(K, f"{col}9", f"=MIN({src}{srow0}:{src}{last})", fmt='0.0000', fill=KEY)
    put(K, f"{col}10", f"=INDEX($A${srow0}:$A${last},MATCH({col}9,{src}{srow0}:{src}{last},0))", fmt=M2, fill=KEY)
note(K, "F11", "Structure B fits Table 3 almost exactly (SSE ≈ 0.0001) at s ≈ 1.2 → the paper's model; s is used in Inputs!C13.")
hdr(K, 13, 6, ["Alternative", "Paper Table 3", "A (scaled)", "B (scaled)", "C (scaled)"])
for i in range(5):
    r = 14 + i
    put(K, f"F{r}", f"={iref('B', i)}", GREEN); put(K, f"G{r}", f"={iref('H', i)}", GREEN, M2)
    for col, fn, sc in zip("HIJ", (emvA, emvB, emvC), ("G10", "H10", "I10")):
        put(K, f"{col}{r}", f"={fn(sc.replace(sc, '$'+sc[0]+'$'+sc[1:]), i)}/{fn('$'+sc[0]+'$'+sc[1:], dn)}", fmt=M2)
widths(K, {"A": 18, "B": 18, "C": 18, "D": 18, "E": 3, "F": 36, "G": 14, "H": 14, "I": 14, "J": 14})
ch = ScatterChart(); ch.title = "Calibration: SSE vs scale factor s"; ch.style = 2
ch.x_axis.title = "s ($M per scaled unit)"; ch.y_axis.title = "SSE"
xs = Reference(K, min_col=1, min_row=srow0, max_row=last)
for col, nm in zip((2, 3, 4), ("Structure A", "Structure B", "Structure C")):
    sr = Series(Reference(K, min_col=col, min_row=srow0, max_row=last), xs, title=nm); sr.marker.symbol = "none"; ch.series.append(sr)
ch.y_axis.scaling.max = 0.5; ch.y_axis.scaling.min = 0; fix_chart(ch); ch.height = 8; ch.width = 16
K.add_chart(ch, "F21")

# ================= 2_Original_Tree =================
T = wb.create_sheet("2_Original_Tree")
title(T, "3.2.1 Original decision tree (paper's model, Structure B) — expected-cost rollback",
      "Path costs in $M. Failed installation → failure cost. Successful → installation cost (+ obsolescence cost if obsolete).")
hdr(T, 4, 1, ["Alternative", "Path", "Probability", "Cost ($M)", "Prob × Cost"])
paths = []
r = 5
for i in range(5):
    rows_i = []
    for pname, pf, cf in [("Installation fails", f"=1-{Ps(i)}", f"={Fc(i)}"),
                          ("Succeeds, becomes obsolete", f"={Ps(i)}*{Po(i)}", f"={S}*{Cc(i)}+{OBS}"),
                          ("Succeeds, not obsolete", f"={Ps(i)}*(1-{Po(i)})", f"={S}*{Cc(i)}")]:
        put(T, f"A{r}", f"={iref('B', i)}", GREEN); put(T, f"B{r}", pname)
        put(T, f"C{r}", pf, fmt='0.0000'); put(T, f"D{r}", cf, fmt=M3); put(T, f"E{r}", f"=C{r}*D{r}", fmt=M3)
        rows_i.append(r); r += 1
    paths.append(rows_i)
hdr(T, 4, 7, ["Alternative", "Code", "EMV ($M)", "Scaled EMV (÷ DN)", "Paper Table 3", "Difference", "Rank", "Prob. check"])
for i in range(5):
    rr = 5 + i; a, b = paths[i][0], paths[i][-1]
    put(T, f"G{rr}", f"={iref('B', i)}", GREEN); put(T, f"H{rr}", f"={iref('C', i)}", GREEN)
    put(T, f"I{rr}", f"=SUM(E{a}:E{b})", fmt=M3, fill=KEY); put(T, f"J{rr}", f"=I{rr}/$I$8", fmt=M2)
    put(T, f"K{rr}", f"={iref('H', i)}", GREEN, M2); put(T, f"L{rr}", f"=J{rr}-K{rr}", fmt='0.000')
    put(T, f"M{rr}", f"=RANK(I{rr},$I$5:$I$9,1)"); put(T, f"N{rr}", f"=SUM(C{a}:C{b})", fmt=M2)
put(T, "G11", "Optimal alternative (min EMV)", bold=True)
put(T, "I11", "=INDEX($G$5:$G$9,MATCH(MIN($I$5:$I$9),$I$5:$I$9,0))", fill=KEY)
put(T, "G12", "Optimal EMV ($M)", bold=True); put(T, "I12", "=MIN($I$5:$I$9)", fmt=M3, fill=KEY)
put(T, "G13", "Max |difference| vs Table 3", bold=True); put(T, "I13", "=MAX(L5:L9)-MIN(0,MIN(L5:L9))*0+MAX(-MIN(L5:L9),0)*0", fmt='0.000')
T["I13"] = "=MAX(MAX(L5:L9),-MIN(L5:L9))"; T["I13"].number_format = '0.000'; T["I13"].font = BLACK
widths(T, {"A": 34, "B": 26, "C": 12, "D": 11, "E": 12, "F": 3, "G": 34, "H": 8, "I": 11, "J": 12, "K": 12, "L": 11, "M": 7, "N": 10})

def EMVO(i): return f"'2_Original_Tree'!$I${5+i}"

# ================= 3_Risk_Dominance =================
R_ = wb.create_sheet("3_Risk_Dominance")
title(R_, "3.2.2 Risk profiles, stochastic dominance and risk attitude",
      "Lower cost is better. A dominates B (first order) if P(cost_A ≤ x) ≥ P(cost_B ≤ x) for every x.")
hdr(R_, 4, 1, ["Cost x ($M)"] + [f"P(cost ≤ x) — {c}" for c in CODES])
g0 = 5; grid = [round(0.05 * k, 2) for k in range(0, 91)]
for k, x in enumerate(grid):
    rr = g0 + k; put(R_, f"A{rr}", x, BLUE, M2)
    for i in range(5):
        a, b = paths[i][0], paths[i][-1]
        put(R_, f"{CL(2+i)}{rr}", f"=SUMPRODUCT(('2_Original_Tree'!$D${a}:$D${b}<=$A{rr}+1E-9)*'2_Original_Tree'!$C${a}:$C${b})", fmt='0.000')
gl = g0 + len(grid) - 1
# exact dominance check at all 15 outcome values
hdr(R_, 4, 8, ["Outcome cost x (all 15 path costs)"] + [f"CDF {c}" for c in CODES])
allp = [rr for p in paths for rr in p]
for k, pr in enumerate(allp):
    rr = 5 + k; put(R_, f"H{rr}", f"='2_Original_Tree'!D{pr}", GREEN, M3)
    for i in range(5):
        a, b = paths[i][0], paths[i][-1]
        put(R_, f"{CL(9+i)}{rr}", f"=SUMPRODUCT(('2_Original_Tree'!$D${a}:$D${b}<=$H{rr}+1E-9)*'2_Original_Tree'!$C${a}:$C${b})", fmt='0.000')
hdr(R_, 22, 8, ["Test", "Result"])
put(R_, "H23", "Does DN dominate (1st order)…", bold=True)
for k, i in enumerate([0, 1, 2, 4]):
    rr = 24 + k; put(R_, f"H{rr}", f"…{ALTS[i]}?")
    col = CL(9 + i)
    put(R_, f"I{rr}", f'=IF(SUMPRODUCT(--($L$5:$L$19<{col}$5:{col}$19-1E-9))=0,"Yes","No")', fill=KEY)
note(R_, "H29", "Checked at every possible outcome value (CDFs are step functions, so this test is exact).")
# Exponential utility
hdr(R_, 31, 8, ["Risk tolerance R ($M)"] + [f"CE {c} ($M)" for c in CODES] + ["Preferred", "Risk premium DN ($M)"])
Rvals = [0.25, 0.5, 1, 2, 5, 10, 100]
for k, rv in enumerate(Rvals + [None]):
    rr = 32 + k
    if rv is None: put(R_, f"H{rr}", f"={RT}", GREEN, M2)
    else: put(R_, f"H{rr}", rv, BLUE, M2)
    for i in range(5):
        a, b = paths[i][0], paths[i][-1]
        put(R_, f"{CL(9+i)}{rr}", f"=$H{rr}*LN(SUMPRODUCT('2_Original_Tree'!$C${a}:$C${b},EXP('2_Original_Tree'!$D${a}:$D${b}/$H{rr})))", fmt=M3)
    put(R_, f"N{rr}", f'=INDEX({{"{CODES[0]}","{CODES[1]}","{CODES[2]}","{CODES[3]}","{CODES[4]}"}},MATCH(MIN(I{rr}:M{rr}),I{rr}:M{rr},0))', fill=KEY)
    put(R_, f"O{rr}", f"=L{rr}-{EMVO(3)}", fmt=M3)
note(R_, "H40", "Costs: U(x) = −exp(x/R). CE = R·ln Σ p·exp(c/R). Smaller R = more risk averse. Last row uses Inputs!C17.")
widths(R_, {"A": 11, "B": 13, "C": 13, "D": 13, "E": 13, "F": 13, "G": 3, "H": 36, "I": 11, "J": 11, "K": 11, "L": 11, "M": 11, "N": 11, "O": 14})
ch = ScatterChart(); ch.title = "Cumulative risk profiles (cost, $M)"; ch.style = 2
ch.x_axis.title = "Cost ($M)"; ch.y_axis.title = "P(cost ≤ x)"
xs = Reference(R_, min_col=1, min_row=g0, max_row=gl)
for i in range(5):
    sr = Series(Reference(R_, min_col=2 + i, min_row=g0, max_row=gl), xs, title=CODES[i]); sr.marker.symbol = "none"; ch.series.append(sr)
ch.y_axis.scaling.min = 0; ch.y_axis.scaling.max = 1; fix_chart(ch); ch.height = 9; ch.width = 18
R_.add_chart(ch, "H42")

# ================= 4_Diagnosis =================
D = wb.create_sheet("4_Diagnosis")
title(D, "3.2.3 Diagnosing the original model — can P(success) of the data network change the decision?",
      "One-way sensitivity on P(successful installation) of the data network, all other inputs at base values.")
put(D, "A4", "DN cost if installation succeeds (expected over obsolescence, $M)", bold=True)
put(D, "E4", f"={S}*{Cc(3)}+{Po(3)}*{OBS}", fmt=M3)
put(D, "A5", "DN cost if installation fails ($M)", bold=True); put(D, "E5", f"={Fc(3)}", GREEN, M3)
put(D, "A6", "Best alternative other than DN (EMV, $M)", bold=True)
put(D, "E6", f"=MIN({EMVO(0)},{EMVO(1)},{EMVO(2)},{EMVO(4)})", fmt=M3)
put(D, "A7", "Best other alternative", bold=True)
put(D, "E7", f"=INDEX('2_Original_Tree'!$G$5:$G$9,MATCH(E6,'2_Original_Tree'!$I$5:$I$9,0))")
put(D, "A8", "Break-even P(success) for DN", bold=True)
put(D, "E8", '=IF((E5-E6)/(E5-E4)<0,"None — DN optimal for every P in [0,1]",(E5-E6)/(E5-E4))', fill=KEY)
put(D, "A9", "EVPI on DN installation outcome ($M)", bold=True)
put(D, "E9", f"='2_Original_Tree'!I12-({Ps(3)}*MIN(E4,E6)+(1-{Ps(3)})*MIN(E5,E6))", fmt=M3, fill=KEY)
note(D, "A10", "Key finding: even a certain failure (cost 2.5) is cheaper than the expected cost of the best alternative (UTP ≈ 2.77),")
note(D, "A11", "so the data network's P(success) — the most influential input in the paper's tornado — can never change the decision, and information about it is worth $0.")
hdr(D, 13, 1, ["P(success) DN", "EMV DN ($M)", "Best other EMV ($M)", "Optimal"])
for k in range(21):
    rr = 14 + k; p = round(0.05 * k, 2); put(D, f"A{rr}", p, BLUE, M2)
    put(D, f"B{rr}", f"=$A{rr}*$E$4+(1-$A{rr})*$E$5", fmt=M3); put(D, f"C{rr}", "=$E$6", fmt=M3)
    put(D, f"D{rr}", '=IF(B{0}<=C{0},"Data network",$E$7)'.format(rr))
widths(D, {"A": 18, "B": 16, "C": 18, "D": 40, "E": 34})
ch = ScatterChart(); ch.title = "Original model: EMV vs P(success) of data network"; ch.style = 2
ch.x_axis.title = "P(successful installation), data network"; ch.y_axis.title = "Expected cost ($M)"
xs = Reference(D, min_col=1, min_row=14, max_row=34)
for col, nm in ((2, "Data network"), (3, "Best other (UTP)")):
    sr = Series(Reference(D, min_col=col, min_row=14, max_row=34), xs, title=nm); sr.marker.symbol = "none"; ch.series.append(sr)
ch.y_axis.scaling.min = 0; fix_chart(ch); ch.height = 8; ch.width = 16; D.add_chart(ch, "F13")

# ================= 5_Reformulated =================
RF = wb.create_sheet("5_Reformulated")
title(RF, "3.2.4 Reformulated sequential model — a failed installation must be followed by a fallback installation",
      "Failure cost = write-off of own installation + extra penalty + expected cost of the best proven (mature) alternative under the original model.")
hdr(RF, 4, 1, ["Alternative", "Code", "Success cost (exp. over obsolescence, $M)", "Fallback EMV ($M)",
               "Failure cost ($M)", "Reformulated EMV ($M)", "Rank", "Original EMV ($M)"])
for i in range(5):
    rr = 5 + i
    put(RF, f"A{rr}", f"={iref('B', i)}", GREEN); put(RF, f"B{rr}", f"={iref('C', i)}", GREEN)
    put(RF, f"C{rr}", f"={S}*{Cc(i)}+{Po(i)}*{OBS}", fmt=M3)
    put(RF, f"D{rr}", f"=_xlfn.MINIFS('2_Original_Tree'!$I$5:$I$9,Inputs!$I$5:$I$9,1,Inputs!$A$5:$A$9,\"<>\"&{iref('A', i)})", fmt=M3)
    put(RF, f"E{rr}", f"={S}*{Cc(i)}+{PEN}+D{rr}", fmt=M3)
    put(RF, f"F{rr}", f"={Ps(i)}*C{rr}+(1-{Ps(i)})*E{rr}", fmt=M3, fill=KEY)
    put(RF, f"G{rr}", f"=RANK(F{rr},$F$5:$F$9,1)"); put(RF, f"H{rr}", f"={EMVO(i)}", GREEN, M3)
RF["D4"].comment = Comment("Fallback = cheapest proven technology (Replace, Hybrid or UTP, excluding itself) evaluated with the original model. After a failed cutting-edge installation the university reverts to a proven technology.", "Group 4")
put(RF, "A11", "Optimal alternative", bold=True); put(RF, "C11", "=INDEX($A$5:$A$9,MATCH(MIN($F$5:$F$9),$F$5:$F$9,0))", fill=KEY)
put(RF, "A12", "Optimal EMV ($M)", bold=True); put(RF, "C12", "=MIN($F$5:$F$9)", fmt=M3, fill=KEY)
put(RF, "A13", "Best alternative other than DN", bold=True); put(RF, "C13", "=INDEX($A$5:$A$9,MATCH(MIN(F5,F6,F7,F9),$F$5:$F$9,0))")
put(RF, "A14", "Best other EMV ($M)", bold=True); put(RF, "C14", "=MIN(F5,F6,F7,F9)", fmt=M3)
put(RF, "A15", "Break-even P(success) for DN", bold=True)
put(RF, "C15", '=IF((E8-C14)/(E8-C8)<0,"None",IF((E8-C14)/(E8-C8)>1,"DN never optimal",(E8-C14)/(E8-C8)))', fmt=M3, fill=KEY)
note(RF, "A16", "Now P(success) of the data network matters: below the break-even the decision switches. This is what makes the pilot study valuable (6_VOI_Pilot).")
hdr(RF, 18, 1, ["P(success) DN", "Reformulated EMV DN ($M)", "Best other ($M)", "Optimal"])
for k in range(21):
    rr = 19 + k; put(RF, f"A{rr}", round(0.05 * k, 2), BLUE, M2)
    put(RF, f"B{rr}", f"=$A{rr}*$C$8+(1-$A{rr})*$E$8", fmt=M3); put(RF, f"C{rr}", "=$C$14", fmt=M3)
    put(RF, f"D{rr}", '=IF(B{0}<=C{0},"Data network",$C$13)'.format(rr))
ch = ScatterChart(); ch.title = "Reformulated model: EMV vs P(success) of data network"; ch.style = 2
ch.x_axis.title = "P(successful installation), data network"; ch.y_axis.title = "Expected cost ($M)"
xs = Reference(RF, min_col=1, min_row=19, max_row=39)
for col, nm in ((2, "Data network"), (3, "Best other")):
    sr = Series(Reference(RF, min_col=col, min_row=19, max_row=39), xs, title=nm); sr.marker.symbol = "none"; ch.series.append(sr)
ch.y_axis.scaling.min = 0; fix_chart(ch); ch.height = 8; ch.width = 16; RF.add_chart(ch, "J18")
# Strategy region: P(success DN) x extra penalty
put(RF, "A42", "Two-way strategy region: P(success) of DN (rows) × extra failure penalty in $M (columns)", bold=True)
note(RF, "A43", "Helper rows: reformulated EMV of each non-DN alternative as a function of the penalty (its own P(success) unchanged).")
pens = [round(0.25 * k, 2) for k in range(13)]
put(RF, "A44", "Penalty ($M) →", bold=True)
for j, pv in enumerate(pens): put(RF, f"{CL(2+j)}44", pv, BLUE, M2)
others = [0, 1, 2, 4]
for k, i in enumerate(others):
    rr = 45 + k; put(RF, f"A{rr}", f"EMV {CODES[i]}")
    for j in range(13):
        col = CL(2 + j)
        # F at penalty 0 equals F(base) - (1-Ps)*PEN ; add (1-Ps)*pen
        put(RF, f"{col}{rr}", f"=($F${5+i}-(1-{Ps(i)})*{PEN})+(1-{Ps(i)})*{col}$44", fmt=M3)
put(RF, "A49", "Best other EMV"); put(RF, "A50", "Best other code")
for j in range(13):
    col = CL(2 + j)
    put(RF, f"{col}49", f"=MIN({col}45:{col}48)", fmt=M3)
    put(RF, f"{col}50", f'=INDEX({{"REP";"HYB";"UTP";"WEB"}},MATCH({col}49,{col}45:{col}48,0))')
put(RF, "A52", "P(success) DN ↓", bold=True)
for j in range(13): put(RF, f"{CL(2+j)}52", f"={CL(2+j)}44", fmt=M2, bold=True)
for k in range(21):
    rr = 53 + k; p = round(0.05 * k, 2); put(RF, f"A{rr}", p, BLUE, M2)
    for j in range(13):
        col = CL(2 + j)
        put(RF, f"{col}{rr}", f'=IF($A{rr}*$C$8+(1-$A{rr})*($E$8-{PEN}+{col}$52)<={col}$49,"DN",{col}$50)')
rng = "B53:N73"
for code, color in [("DN", "70AD47"), ("WEB", "FFC000"), ("UTP", "5B9BD5"), ("HYB", "A5A5A5"), ("REP", "C00000")]:
    RF.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{code}"'], fill=PatternFill("solid", fgColor=color)))
widths(RF, {"A": 30, "B": 14, "C": 18, "D": 16, "E": 14, "F": 16, "G": 7, "H": 14})
for j in range(9, 15): RF.column_dimensions[CL(j)].width = 8
RF.row_dimensions[4].height = 45

# ================= 6_VOI_Pilot =================
V = wb.create_sheet("6_VOI_Pilot")
title(V, "3.2.5a Value of the pilot study (70 rooms, 31 Mar – 4 May 2004) — EVPI and EVII with Bayes' rule",
      "Decision after the information: deploy the data network or the best alternative, using the reformulated model.")
lab = [
 ("Prior P(DN installation succeeds)", f"={Ps(3)}", M2, GREEN),
 ("DN cost | success ($M)", "='5_Reformulated'!C8", M3, GREEN),
 ("DN cost | failure ($M)", "='5_Reformulated'!E8", M3, GREEN),
 ("Best alternative other than DN ($M)", "='5_Reformulated'!C14", M3, GREEN),
 ("Optimal EMV without information ($M)", "='5_Reformulated'!C12", M3, GREEN),
]
for k, (n, f, fm, fo) in enumerate(lab):
    put(V, f"A{4+k}", n, bold=True); put(V, f"D{4+k}", f, fo, fm)
put(V, "A10", "Perfect information (clairvoyant reveals the outcome before deploying)", bold=True)
put(V, "A11", "EV with perfect information ($M)"); put(V, "D11", "=D4*MIN(D5,D7)+(1-D4)*MIN(D6,D7)", fmt=M3)
put(V, "A12", "EVPI ($M)", bold=True); put(V, "D12", "=D8-D11", fmt=M3, fill=KEY)
put(V, "A13", "EVPI in the ORIGINAL model ($M)"); put(V, "D13", "='4_Diagnosis'!E9", GREEN, M3)
put(V, "A15", "Imperfect information: the pilot", bold=True)
put(V, "A16", "P(pilot OK | success)"); put(V, "D16", f"={PAS}", GREEN, M2)
put(V, "A17", "P(pilot OK | failure)"); put(V, "D17", f"={PAF}", GREEN, M2)
hdr(V, 19, 1, ["", "Success", "Failure", "Marginal P(signal)", "Posterior P(success | signal)", "EMV DN | signal ($M)", "Best action | signal", "Expected cost | signal ($M)"])
put(V, "A20", "Pilot OK", bold=True); put(V, "A21", "Pilot not OK", bold=True); put(V, "A22", "Prior", bold=True)
put(V, "B20", "=D4*D16", fmt='0.000'); put(V, "C20", "=(1-D4)*D17", fmt='0.000')
put(V, "B21", "=D4*(1-D16)", fmt='0.000'); put(V, "C21", "=(1-D4)*(1-D17)", fmt='0.000')
put(V, "B22", "=B20+B21", fmt='0.000'); put(V, "C22", "=C20+C21", fmt='0.000')
for rr in (20, 21):
    put(V, f"D{rr}", f"=B{rr}+C{rr}", fmt='0.000'); put(V, f"E{rr}", f"=IF(D{rr}=0,0,B{rr}/D{rr})", fmt='0.000')
    put(V, f"F{rr}", f"=E{rr}*$D$5+(1-E{rr})*$D$6", fmt=M3)
    put(V, f"G{rr}", f'=IF(F{rr}<=$D$7,"Deploy data network","Best alternative")')
    put(V, f"H{rr}", f"=MIN(F{rr},$D$7)", fmt=M3)
put(V, "A24", "EV with the pilot ($M)"); put(V, "D24", "=D20*H20+D21*H21", fmt=M3)
put(V, "A25", "EVII of the pilot ($M)", bold=True); put(V, "D25", "=D8-D24", fmt=M3, fill=KEY)
put(V, "A26", "EVII of the pilot ($)"); put(V, "D26", "=D25*1000000", fmt=USD, fill=KEY)
put(V, "A27", "EVPI ($)"); put(V, "D27", "=D12*1000000", fmt=USD, fill=KEY)
note(V, "A28", "Interpretation: maximum amount worth paying for the pilot (EVII) and for perfect information (EVPI). In the original model both are $0.")
put(V, "A30", "Sensitivity of EVII ($K) to pilot reliability: P(OK | success) in rows × P(OK | failure) in columns", bold=True)
bvals = [round(0.05 * k, 2) for k in range(11)]; avals = [round(0.5 + 0.05 * k, 2) for k in range(11)]
put(V, "A31", "P(OK|S) ↓  /  P(OK|F) →", bold=True)
for j, bv in enumerate(bvals): put(V, f"{CL(2+j)}31", bv, BLUE, M2)
for k, av in enumerate(avals):
    rr = 32 + k; put(V, f"A{rr}", av, BLUE, M2)
    for j in range(11):
        col = CL(2 + j); a = f"$A{rr}"; b = f"{col}$31"
        f = (f"=($D$8-MIN({a}*$D$4*$D$5+{b}*(1-$D$4)*$D$6,({a}*$D$4+{b}*(1-$D$4))*$D$7)"
             f"-MIN((1-{a})*$D$4*$D$5+(1-{b})*(1-$D$4)*$D$6,((1-{a})*$D$4+(1-{b})*(1-$D$4))*$D$7))*1000")
        put(V, f"{col}{rr}", f, fmt='0.0')
from openpyxl.formatting.rule import ColorScaleRule
V.conditional_formatting.add("B32:L42", ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="63BE7B"))
widths(V, {"A": 40, "B": 11, "C": 11, "D": 14, "E": 16, "F": 14, "G": 22, "H": 16})
for j in range(9, 13): V.column_dimensions[CL(j)].width = 9
V.row_dimensions[19].height = 45

# ================= 7_MC_Sim =================
NIT = 5000
MS = wb.create_sheet("7_MC_Sim")
title(MS, f"3.2.6a Monte Carlo simulation — {NIT:,} iterations (native Excel: RAND, BETAINV)",
      "Probabilities ~ Beta(mean = paper value, α+β = κ). Costs ~ symmetric triangular (base ± spread) via (RAND()+RAND())/2. Press F9 to re-run.")
cols = (["Iter"] + [f"Ps {c}" for c in CODES] + [f"Po {c}" for c in CODES] + [f"C {c}" for c in CODES] +
        ["F (alts 1–4)", "F (Web TV)", "Obs. cost"] + [f"EMVo {c}" for c in CODES] + ["Best (orig.)"] +
        [f"EMVr {c}" for c in CODES] + ["Best (reform.)", "Δ orig: DN − best other", "Δ reform: DN − best other"])
hdr(MS, 4, 1, cols)
codes_arr = '{"REP","HYB","UTP","DN","WEB"}'
tri = lambda base: f"={base}*(1-{SPR})+2*{base}*{SPR}*(RAND()+RAND())/2"
for n in range(NIT):
    rr = 5 + n; c = MS.cell
    c(row=rr, column=1, value=n + 1)
    for i in range(5):
        c(row=rr, column=2 + i, value=f"=BETAINV(RAND(),{Ps(i)}*{KAP},(1-{Ps(i)})*{KAP})")
        c(row=rr, column=7 + i, value=f"=BETAINV(RAND(),{Po(i)}*{KAP},(1-{Po(i)})*{KAP})")
        c(row=rr, column=12 + i, value=tri(Cc(i)))
    c(row=rr, column=17, value=tri("Inputs!$G$5")); c(row=rr, column=18, value=tri("Inputs!$G$9")); c(row=rr, column=19, value=tri(OBS))
    for i in range(5):  # original EMV: cols 20-24 (T..X)
        Pc, Oc, Cx = CL(2 + i), CL(7 + i), CL(12 + i); Fx = "R" if i == 4 else "Q"
        c(row=rr, column=20 + i, value=f"={Pc}{rr}*({S}*{Cx}{rr}+{Oc}{rr}*S{rr})+(1-{Pc}{rr})*{Fx}{rr}")
    c(row=rr, column=25, value=f"=INDEX({codes_arr},MATCH(MIN(T{rr}:X{rr}),T{rr}:X{rr},0))")
    fb = {0: f"MIN(U{rr},V{rr})", 1: f"MIN(T{rr},V{rr})", 2: f"MIN(T{rr},U{rr})", 3: f"MIN(T{rr}:V{rr})", 4: f"MIN(T{rr}:V{rr})"}
    for i in range(5):  # reform cols 26-30 (Z..AD)
        Pc, Oc, Cx = CL(2 + i), CL(7 + i), CL(12 + i)
        c(row=rr, column=26 + i, value=f"={Pc}{rr}*({S}*{Cx}{rr}+{Oc}{rr}*S{rr})+(1-{Pc}{rr})*({S}*{Cx}{rr}+{PEN}+{fb[i]})")
    c(row=rr, column=31, value=f"=INDEX({codes_arr},MATCH(MIN(Z{rr}:AD{rr}),Z{rr}:AD{rr},0))")
    c(row=rr, column=32, value=f"=W{rr}-MIN(T{rr},U{rr},V{rr},X{rr})")
    c(row=rr, column=33, value=f"=AC{rr}-MIN(Z{rr},AA{rr},AB{rr},AD{rr})")
for col in range(2, 34):
    for rr in range(5, 5 + NIT):
        cell = MS.cell(row=rr, column=col); cell.font = BLACK
        if col not in (25, 31): cell.number_format = '0.000'
for col in range(1, 34): MS.column_dimensions[CL(col)].width = 10
MS.freeze_panes = "B5"; MS.row_dimensions[4].height = 40
L = 4 + NIT

# ================= 7_MC_Summary =================
MM = wb.create_sheet("7_MC_Summary")
title(MM, "3.2.6a Monte Carlo results — distribution of expected cost and robustness of the decision",
      f"{NIT:,} iterations from 7_MC_Sim. Values change on recalculation (F9); report one run and cross-check with the Python notebook.")
hdr(MM, 4, 1, ["Alternative", "Mean EMV orig. ($M)", "SD", "P5", "P95", "P(optimal) orig.",
               "Mean EMV reform. ($M)", "SD", "P5", "P95", "P(optimal) reform."])
for i in range(5):
    rr = 5 + i; co, crf = CL(20 + i), CL(26 + i)
    put(MM, f"A{rr}", f"={iref('B', i)}", GREEN)
    for col, f in zip("BCDE", ["AVERAGE", "STDEV", "P5", "P95"]):
        rg = f"'7_MC_Sim'!{co}5:{co}{L}"
        put(MM, f"{col}{rr}", f"=PERCENTILE({rg},0.05)" if f == "P5" else (f"=PERCENTILE({rg},0.95)" if f == "P95" else f"={f}({rg})"), fmt=M3)
    put(MM, f"F{rr}", f"=COUNTIF('7_MC_Sim'!$Y$5:$Y${L},\"{CODES[i]}\")/{NIT}", fmt=PCT, fill=KEY)
    for col, f in zip("GHIJ", ["AVERAGE", "STDEV", "P5", "P95"]):
        rg = f"'7_MC_Sim'!{crf}5:{crf}{L}"
        put(MM, f"{col}{rr}", f"=PERCENTILE({rg},0.05)" if f == "P5" else (f"=PERCENTILE({rg},0.95)" if f == "P95" else f"={f}({rg})"), fmt=M3)
    put(MM, f"K{rr}", f"=COUNTIF('7_MC_Sim'!$AE$5:$AE${L},\"{CODES[i]}\")/{NIT}", fmt=PCT, fill=KEY)
# simulation tornado
put(MM, "A12", "Simulation-based sensitivity: correlation of each input with Δ reform (EMV DN − best other). Positive = input hurts DN.", bold=True)
hdr(MM, 13, 1, ["Input", "Correlation", "|Correlation|", "", "Rank", "Input (sorted)", "Correlation (sorted)"])
inputs = cols[1:19]
for k, nm in enumerate(inputs):
    rr = 14 + k; colL = CL(2 + k)
    put(MM, f"A{rr}", nm)
    put(MM, f"B{rr}", f"=CORREL('7_MC_Sim'!{colL}5:{colL}{L},'7_MC_Sim'!$AG$5:$AG${L})", fmt='0.000')
    put(MM, f"C{rr}", f"=ABS(B{rr})+ROW()*1E-12", fmt='0.000')
    put(MM, f"E{rr}", k + 1, BLUE)
    put(MM, f"F{rr}", f"=INDEX($A$14:$A$31,MATCH(LARGE($C$14:$C$31,E{rr}),$C$14:$C$31,0))")
    put(MM, f"G{rr}", f"=INDEX($B$14:$B$31,MATCH(LARGE($C$14:$C$31,E{rr}),$C$14:$C$31,0))", fmt='0.000')
# histogram reform DN vs best other
put(MM, "I12", "Histogram of reformulated EMV ($M)", bold=True)
hdr(MM, 13, 9, ["Bin upper ($M)", "DN", "WEB", "UTP"])
binsv = [round(0.25 * k, 2) for k in range(1, 25)]
for k, bv in enumerate(binsv):
    rr = 14 + k; put(MM, f"I{rr}", bv, BLUE, M2)
    for col, sc in zip("JKL", ("AC", "AD", "AB")):
        lo = f"I{rr-1}" if k > 0 else "0"
        put(MM, f"{col}{rr}", f"=COUNTIFS('7_MC_Sim'!${sc}$5:${sc}${L},\">\"&{lo},'7_MC_Sim'!${sc}$5:${sc}${L},\"<=\"&I{rr})/{NIT}", fmt=PCT)
widths(MM, {"A": 34, "B": 14, "C": 10, "D": 10, "E": 10, "F": 14, "G": 16, "H": 10, "I": 14, "J": 10, "K": 10, "L": 10})
MM.row_dimensions[4].height = 40
bc = BarChart(); bc.type = "bar"; bc.title = "Simulation tornado: correlation with Δ (DN − best other)"; bc.style = 2
bc.add_data(Reference(MM, min_col=7, min_row=13, max_row=31), titles_from_data=True)
bc.set_categories(Reference(MM, min_col=6, min_row=14, max_row=31)); bc.y_axis.title = "Correlation"
bc.x_axis.scaling.orientation = "maxMin"; bc.legend = None; fix_chart(bc); bc.height = 10; bc.width = 16
MM.add_chart(bc, "A34")
hc = BarChart(); hc.title = "Reformulated EMV distribution"; hc.style = 2
hc.add_data(Reference(MM, min_col=10, max_col=12, min_row=13, max_row=37), titles_from_data=True)
hc.set_categories(Reference(MM, min_col=9, min_row=14, max_row=37)); hc.x_axis.title = "EMV ($M, bin upper bound)"; hc.y_axis.title = "Share of iterations"
fix_chart(hc); hc.height = 10; hc.width = 18; MM.add_chart(hc, "I40")

# ================= 8_MultiAttribute =================
MA = wb.create_sheet("8_MultiAttribute")
title(MA, "3.2.7 Multiple objectives — additive utility model with swing weights (2004 alternatives)",
      "Attributes the paper mentions but did not model. Scores 0–1 (best = 1). Blue = data from the paper or team judgment (see notes).")
attrs = ["Expected cost ($M, reformulated)", "Channel capacity (channels)", "Viewing experience (constructed scale)",
         "Service dependability (constructed scale)", "Installation disruption (constructed scale, 1 = least)"]
hdr(MA, 4, 1, ["Raw attribute levels"] + CODES + ["Source / basis"])
raw = [None, [110, 110, 77, 270, 30], [1.0, 1.0, 1.0, 0.8, 0.0], [1.0, 1.0, 0.7, 0.5, 0.0], [0.0, 0.5, 0.3, 1.0, 1.0]]
src = ["Linked to 5_Reformulated",
       "Paper: UTP max 77, data network up to 270. Team assumption: coax plants ~110 (750 MHz analog), Web TV ~30",
       "Paper: Web TV limited to PC monitor, no remote (0); set-top box TV (0.8); standard TV with remote (1)",
       "Paper: data network and Web TV 'cutting-edge' with possible early technical issues; proven technologies = 1",
       "Team judgment: full rewiring (0) … uses existing network (1)"]
for k, a in enumerate(attrs):
    rr = 5 + k; put(MA, f"A{rr}", a)
    for i in range(5):
        col = CL(2 + i)
        if k == 0: put(MA, f"{col}{rr}", f"='5_Reformulated'!F{5+i}", GREEN, M3)
        else: put(MA, f"{col}{rr}", raw[k][i], BLUE, M2 if raw[k][i] < 5 else None)
    put(MA, f"G{rr}", src[k])
hdr(MA, 11, 1, ["Single-attribute scores (0–1)"] + CODES + ["Method"])
meth = ["Proportional score: (max − x)/(max − min)", "Proportional score: (x − min)/(max − min)", "Constructed scale (direct)",
        "Constructed scale (direct)", "Constructed scale (direct)"]
for k in range(5):
    rr = 12 + k; put(MA, f"A{rr}", attrs[k])
    for i in range(5):
        col = CL(2 + i)
        if k == 0: f = f"=(MAX($B5:$F5)-{col}5)/(MAX($B5:$F5)-MIN($B5:$F5))"
        elif k == 1: f = f"=({col}6-MIN($B6:$F6))/(MAX($B6:$F6)-MIN($B6:$F6))"
        else: f = f"={col}{5+k}"
        put(MA, f"{col}{rr}", f, fmt=M2)
    put(MA, f"G{rr}", meth[k])
hdr(MA, 18, 1, ["Swing-weight assessment", "Swing (worst → best)", "Rank", "Rate (0–100)", "Weight"])
swing = [("Expected cost", "4.19 → 1.80 $M", 1, 100), ("Channel capacity", "30 → 270 channels", 4, 40),
         ("Viewing experience", "PC monitor → TV with remote", 3, 50), ("Service dependability", "cutting-edge → proven", 2, 60),
         ("Installation disruption", "full rewiring → none", 5, 30)]
for k, (n, sw, rk, rt) in enumerate(swing):
    rr = 19 + k; put(MA, f"A{rr}", n); put(MA, f"B{rr}", sw); put(MA, f"C{rr}", rk, BLUE)
    put(MA, f"D{rr}", rt, BLUE, fill=YEL); put(MA, f"E{rr}", f"=D{rr}/SUM($D$19:$D$23)", fmt='0.000')
put(MA, "A24", "Total", bold=True); put(MA, "D24", "=SUM(D19:D23)"); put(MA, "E24", "=SUM(E19:E23)", fmt='0.000')
note(MA, "A25", "Weights are the team's judgment acting as a proxy for the Task Force; their influence is tested below and in the Python ternary map.")
hdr(MA, 27, 1, ["Overall utility"] + CODES + ["Preferred"])
put(MA, "A28", "U = Σ w·u", bold=True)
for i in range(5):
    col = CL(2 + i); put(MA, f"{col}28", f"=SUMPRODUCT($E$19:$E$23,{col}12:{col}16)", fmt='0.000', fill=KEY)
put(MA, "G28", f'=INDEX($B$4:$F$4,MATCH(MAX(B28:F28),B28:F28,0))', fill=KEY)
hdr(MA, 30, 1, ["Weight on cost"] + [f"U {c}" for c in CODES] + ["Preferred"])
for k in range(21):
    rr = 31 + k; w = round(0.05 * k, 2); put(MA, f"A{rr}", w, BLUE, M2)
    for i in range(5):
        col = CL(2 + i)
        f = f"=$A{rr}*{col}$12+(1-$A{rr})*SUMPRODUCT($E$20:$E$23,{col}$13:{col}$16)/(1-$E$19)"
        put(MA, f"{col}{rr}", f, fmt='0.000')
    put(MA, f"G{rr}", f"=INDEX($B$4:$F$4,MATCH(MAX(B{rr}:F{rr}),B{rr}:F{rr},0))")
note(MA, "A52", "Other weights keep their relative proportions as the cost weight varies (one-way sensitivity on weights).")
widths(MA, {"A": 44, "B": 22, "C": 10, "D": 12, "E": 10, "F": 10, "G": 90})
ch = ScatterChart(); ch.title = "Utility vs weight on cost"; ch.style = 2
ch.x_axis.title = "Weight on expected cost"; ch.y_axis.title = "Overall utility"
xs = Reference(MA, min_col=1, min_row=31, max_row=51)
for i in range(5):
    sr = Series(Reference(MA, min_col=2 + i, min_row=31, max_row=51), xs, title=CODES[i]); sr.marker.symbol = "none"; ch.series.append(sr)
ch.y_axis.scaling.min = 0; ch.y_axis.scaling.max = 1; fix_chart(ch); ch.height = 9; ch.width = 16; MA.add_chart(ch, "I27")

# ================= 9_Today =================
TD = wb.create_sheet("9_Today")
title(TD, "3.2.11 Re-framing the decision for today — contemporary alternatives (not available in 2003–2004)",
      "Costs are recurring today, so alternatives are compared by present value (PV) over the contract horizon. Blue = sourced data or labelled team assumption.")
hdr(TD, 4, 1, ["Parameter", "Value", "Unit", "Source / basis"])
tp = [
 ("Residents in university housing (N)", 3000, "beds", "Team assumption: paper reports ≈3,500 students, the majority living on campus"),
 ("Planning horizon (T)", 5, "years", "Team assumption: campus TV contracts typically run 3–5 years (e.g., GW signed a 3-year Xfinity On Campus deal)"),
 ("Discount rate (r)", 0.05, "%", "Team assumption"),
 ("A6 managed streaming: price per bed per month", 10.0, "$/bed/mo", "UF: $791,677/yr for ≈7,000 residents ≈ $9.4; UW–Madison SpectrumU: $12.50/user/mo"),
 ("A6 P(vendor discontinues/changes service within horizon)", 0.20, "prob.", "Team judgment: BU, UW–Madison and Western WA discontinued campus streaming; GW switched provider"),
 ("A6 transition cost if discontinued", 50000, "$", "Team assumption"),
 ("A7 self-hosted IPTV: up-front headend & integration", 300000, "$", "Team assumption (labelled)"),
 ("A7 content licensing per bed per month", 7.0, "$/bed/mo", "Team assumption (labelled)"),
 ("A7 operations per year", 40000, "$/yr", "Team assumption (labelled)"),
 ("A8 common-area screens (lounges)", 40, "lounges", "Team assumption"),
 ("A8 live-TV streaming subscription per lounge per month", 82.99, "$/mo", "YouTube TV base plan, 2026 list price"),
 ("A8 streaming device per lounge (one-off)", 100, "$", "Team assumption"),
 ("A9 subsidy per opted-in resident per month", 27.50, "$/mo", "Team design: 50% of YouTube TV Entertainment plan ($54.99/mo)"),
 ("A9 administration per year", 15000, "$/yr", "Team assumption"),
 ("A10 licensed on-demand library per year (added to A8)", 20000, "$/yr", "Team assumption (e.g., Swank residence-life streaming)"),
 ("Adoption — Low scenario", 0.12, "%", "UF: <12% of residents used university cable"),
 ("Adoption — Mid scenario", 0.25, "%", "Houston: <1 in 5 residents; Western WA: 14% (rounded up for mid case)"),
 ("Adoption — High scenario", 0.50, "%", "Early Xfinity On Campus campuses: just under 50% used the service"),
 ("P(Low)", 0.35, "prob.", "Team subjective probability"),
 ("P(Mid)", 0.40, "prob.", "Team subjective probability"),
 ("P(High)", 0.25, "prob.", "Team subjective probability"),
]
for k, (n, v, u, s) in enumerate(tp):
    rr = 5 + k; put(TD, f"A{rr}", n)
    fm = PCT if u == "%" else (USD if u in ("$", "$/yr") else ('$#,##0.00' if "$/" in u else None))
    put(TD, f"B{rr}", v, BLUE, fm, YEL if k in (0, 1, 2, 3, 12, 15, 16, 17) else None); put(TD, f"C{rr}", u); put(TD, f"D{rr}", s)
N_, T_, r_ = "$B$5", "$B$6", "$B$7"
put(TD, "A27", "Annuity factor (PV of $1/yr for T years)", bold=True); put(TD, "B27", f"=(1-(1+{r_})^-{T_})/{r_}", fmt='0.000')
put(TD, "A28", "Expected adoption E[a]", bold=True); put(TD, "B28", "=B20*B23+B21*B24+B22*B25", fmt=PCT)
put(TD, "A29", "Check: scenario probabilities sum to 1"); put(TD, "B29", "=B23+B24+B25", fmt=M2)
# alternatives table
hdr(TD, 31, 1, ["Alternative", "Description", "PV cost | Low ($)", "PV cost | Mid ($)", "PV cost | High ($)", "Expected PV cost ($)",
                "Expected in-room active users", "Cost per active user-year ($)"])
alts_t = [
 ("A0 Status quo / no university TV", "No service provided; students use their own subscriptions"),
 ("A6 Managed campus streaming", "Xfinity On Campus / SpectrumU / Stream2 / Philo Edu over campus Wi-Fi, per-bed contract"),
 ("A7 Self-hosted campus IPTV", "University-run headend + multicast; carries the campus channel"),
 ("A8 Common areas only + BYOD", "Live TV in lounges; residents stream on own devices (Bucknell today)"),
 ("A9 Opt-in subsidized streaming", "University subsidizes 50% of a commercial plan for residents who opt in"),
 ("A10 A8 + licensed on-demand library", "Lounges + campus-wide on-demand movie/TV library"),
]
def pv_cost(k, a):
    AF = "$B$27"
    if k == 0: return "0"
    if k == 1: return f"({N_}*$B$8*12*{AF}+$B$9*$B$10/(1+{r_})^({T_}/2))"
    if k == 2: return f"($B$11+({N_}*$B$12*12+$B$13)*{AF})"
    if k == 3: return f"($B$14*$B$16+$B$14*$B$15*12*{AF})"
    if k == 4: return f"(({a})*{N_}*$B$17*12*{AF}+$B$18*{AF})"
    if k == 5: return f"($B$14*$B$16+$B$14*$B$15*12*{AF}+$B$19*{AF})"
for k, (n, d) in enumerate(alts_t):
    rr = 32 + k; put(TD, f"A{rr}", n, bold=True); put(TD, f"B{rr}", d)
    for col, a in zip("CDE", ("$B$20", "$B$21", "$B$22")):
        put(TD, f"{col}{rr}", f"={pv_cost(k, a)}", fmt=USD)
    put(TD, f"F{rr}", f"=$B$23*C{rr}+$B$24*D{rr}+$B$25*E{rr}", fmt=USD, fill=KEY)
    if k in (1, 2, 4): put(TD, f"G{rr}", f"=$B$28*{N_}", fmt='#,##0'); put(TD, f"H{rr}", f"=F{rr}/(G{rr}*{T_})", fmt='$#,##0.00')
    else: put(TD, f"G{rr}", "n/a"); put(TD, f"H{rr}", "n/a")
note(TD, "A38", "A6 includes the expected transition cost (P × cost, discounted to mid-horizon). Wi-Fi capacity upgrades are excluded: residents stream under every alternative, so they do not differ across options.")
# A6 vs A9 break-even
put(TD, "A40", "Key trade-off for in-room provision: A6 (pay per bed) vs A9 (pay per user)", bold=True)
put(TD, "A41", "Break-even adoption (A9 cheaper below this)"); put(TD, "B41", "=($B$8*12*$B$27*" + N_ + "+$B$9*$B$10/(1+$B$7)^($B$6/2)-$B$18*$B$27)/(" + N_ + "*$B$17*12*$B$27)", fmt=PCT, fill=KEY)
hdr(TD, 43, 1, ["Adoption a", "PV cost A6 ($)", "PV cost A9 ($)", "Cheaper"])
for k in range(21):
    rr = 44 + k; a = round(0.05 * k, 2); put(TD, f"A{rr}", a, BLUE, PCT)
    put(TD, f"B{rr}", f"=$D$33", fmt=USD)
    put(TD, f"C{rr}", f"=$A{rr}*{N_}*$B$17*12*$B$27+$B$18*$B$27", fmt=USD)
    put(TD, f"D{rr}", f'=IF(C{rr}<B{rr},"A9 opt-in","A6 per bed")')
TD["B44"].value = f"={pv_cost(1, 'x')}"
for k in range(1, 21): TD[f"B{44+k}"].value = "=$B$44"
ch = ScatterChart(); ch.title = "PV cost vs adoption: per-bed contract (A6) vs opt-in subsidy (A9)"; ch.style = 2
ch.x_axis.title = "Adoption (share of residents using in-room service)"; ch.y_axis.title = "PV cost ($)"
xs = Reference(TD, min_col=1, min_row=44, max_row=64)
for col, nm in ((2, "A6 per bed"), (3, "A9 opt-in")):
    sr = Series(Reference(TD, min_col=col, min_row=44, max_row=64), xs, title=nm); sr.marker.symbol = "none"; ch.series.append(sr)
fix_chart(ch); ch.height = 8; ch.width = 16; TD.add_chart(ch, "F43")
# VOI of a survey
put(TD, "A67", "Value of information: a student survey on adoption before choosing A6 vs A9 (mirror of the 2004 pilot)", bold=True)
hdr(TD, 68, 1, ["Scenario", "Prior", "PV cost A6 ($)", "PV cost A9 ($)", "Best with perfect info ($)"])
for k, (nm, ar, pr) in enumerate([("Low", "C", 23), ("Mid", "D", 24), ("High", "E", 25)]):
    rr = 69 + k; put(TD, f"A{rr}", nm); put(TD, f"B{rr}", f"=$B${pr}", fmt=M2)
    put(TD, f"C{rr}", f"={ar}33", fmt=USD); put(TD, f"D{rr}", f"={ar}36", fmt=USD); put(TD, f"E{rr}", f"=MIN(C{rr},D{rr})", fmt=USD)
put(TD, "A72", "Expected PV cost without information (best of A6, A9)"); put(TD, "E72", "=MIN(SUMPRODUCT(B69:B71,C69:C71),SUMPRODUCT(B69:B71,D69:D71))", fmt=USD)
put(TD, "A73", "Expected PV cost with perfect information"); put(TD, "E73", "=SUMPRODUCT(B69:B71,E69:E71)", fmt=USD)
put(TD, "A74", "EVPI of adoption ($)", bold=True); put(TD, "E74", "=E72-E73", fmt=USD, fill=KEY)
put(TD, "A76", "Survey reliability matrix P(survey says column | true scenario row) — team assumption", bold=True)
hdr(TD, 77, 1, ["True \\ Survey says", "Low", "Mid", "High", "Row check"])
rel = [[0.8, 0.15, 0.05], [0.1, 0.8, 0.1], [0.05, 0.15, 0.8]]
for k, nm in enumerate(["Low", "Mid", "High"]):
    rr = 78 + k; put(TD, f"A{rr}", nm)
    for j in range(3): put(TD, f"{CL(2+j)}{rr}", rel[k][j], BLUE, M2, YEL)
    put(TD, f"E{rr}", f"=SUM(B{rr}:D{rr})", fmt=M2)
hdr(TD, 82, 1, ["Survey says", "P(signal)", "Σ P(true)·P(signal|true)·Cost A6 ($)", "Σ … Cost A9 ($)", "Best action", "Contribution ($)"])
for j, nm in enumerate(["Low", "Mid", "High"]):
    rr = 83 + j; col = CL(2 + j)
    put(TD, f"A{rr}", nm)
    put(TD, f"B{rr}", f"=SUMPRODUCT($B$69:$B$71,{col}$78:{col}$80)", fmt='0.000')
    put(TD, f"C{rr}", f"=SUMPRODUCT($B$69:$B$71,{col}$78:{col}$80,$C$69:$C$71)", fmt=USD)
    put(TD, f"D{rr}", f"=SUMPRODUCT($B$69:$B$71,{col}$78:{col}$80,$D$69:$D$71)", fmt=USD)
    put(TD, f"E{rr}", f'=IF(D{rr}<C{rr},"A9 opt-in","A6 per bed")'); put(TD, f"F{rr}", f"=MIN(C{rr},D{rr})", fmt=USD)
put(TD, "A86", "Expected PV cost with the survey"); put(TD, "F86", "=SUM(F83:F85)", fmt=USD)
put(TD, "A87", "EVII of the survey ($)", bold=True); put(TD, "F87", "=E72-F86", fmt=USD, fill=KEY)
note(TD, "A88", "Symmetry with 2004: the pilot resolved a technical uncertainty; today the decisive uncertainty is demand, and a survey is the information source.")
# multiattribute today
put(TD, "A91", "Multiattribute evaluation of today's alternatives (additive utility, swing weights)", bold=True)
tattrs = ["Expected PV cost (proportional score)", "In-room access to live TV at no/low personal cost", "Content breadth (live + on demand)",
          "Campus channel capability", "Equity (students who cannot afford subscriptions)", "Vendor / contract robustness"]
tcodes = ["A0", "A6", "A7", "A8", "A9", "A10"]
hdr(TD, 92, 1, ["Attribute (score 0–1)"] + tcodes + ["Swing rate", "Weight"])
tsc = [None, [0, 1, 1, 0.2, 0.6, 0.4], [0, 1, 0.7, 0.9, 0.9, 1.0], [0, 0.5, 1, 0, 0, 0], [0, 1, 1, 0.3, 0.5, 0.5], [1, 0.4, 0.6, 0.9, 0.8, 0.7]]
trate = [100, 70, 40, 30, 50, 30]
for k, a in enumerate(tattrs):
    rr = 93 + k; put(TD, f"A{rr}", a)
    for i in range(6):
        col = CL(2 + i)
        if k == 0: put(TD, f"{col}{rr}", f"=(MAX($F$32:$F$37)-$F${32+i})/(MAX($F$32:$F$37)-MIN($F$32:$F$37))", fmt=M2)
        else: put(TD, f"{col}{rr}", tsc[k][i], BLUE, M2)
    put(TD, f"H{rr}", trate[k], BLUE, fill=YEL); put(TD, f"I{rr}", f"=H{rr}/SUM($H$93:$H$98)", fmt='0.000')
put(TD, "A99", "Overall utility", bold=True)
for i in range(6):
    col = CL(2 + i); put(TD, f"{col}99", f"=SUMPRODUCT($I$93:$I$98,{col}93:{col}98)", fmt='0.000', fill=KEY)
put(TD, "A100", "Preferred today", bold=True); put(TD, "B100", "=INDEX($B$92:$G$92,MATCH(MAX(B99:G99),B99:G99,0))", fill=KEY)
note(TD, "A101", "Scores 2–6 are team judgments based on the cited evidence (channel counts, Bucknell's current policy, discontinued campus contracts). Weight sensitivity: Python ternary map.")
widths(TD, {"A": 52, "B": 22, "C": 16, "D": 16, "E": 16, "F": 18, "G": 16, "H": 16, "I": 10})
TD.row_dimensions[31].height = 40; TD.row_dimensions[82].height = 40
TD["D8"].comment = Comment("Sources: The Alligator (UF, 2020) — $791,677 contract for ~7,000 residents; UW–Madison IT — SpectrumU $12.50/user/month.", "Group 4")
TD["D15"].comment = Comment("Source: YouTube TV base plan $82.99/month (2026).", "Group 4")
TD["D17"].comment = Comment("YouTube TV Entertainment plan $54.99/month (Feb 2026 plans).", "Group 4")
TD["D20"].comment = Comment("Sources: UF (The Alligator, 2020); University of Houston SHRL (2019); Western Washington (The Front); NextTV on early Xfinity On Campus adoption.", "Group 4")

# ================= 10_Tree_Today =================
TT = wb.create_sheet("10_Tree_Today")
title(TT, "Decision tree for today's alternatives: expected PV cost, with the option to switch once adoption is known",
      "Cost-only criterion. A0 (no university TV) is excluded on purpose: it costs $0 and would win trivially; the tree compares options that involve spending.")
L = "'9_Today'!"
put(TT, "A4", "Switching assumptions (team)", bold=True)
put(TT, "A5", "Year in which adoption becomes known and a switch can take effect after (t0)"); put(TT, "B5", 1, BLUE, '0', YEL)
put(TT, "A6", "A6 early-termination fee (months of per-bed fees)"); put(TT, "B6", 3, BLUE, '0', YEL)
put(TT, "A7", "One-off setup cost when switching into A6 ($)"); put(TT, "B7", 25000, BLUE, USD, YEL)
put(TT, "A8", "Policy rule: downgrading to lounges only (A8) is considered only when adoption is low; A6 and A9 may switch between each other when it pays.")
TT["A8"].font = NOTE
put(TT, "A10", "Derived", bold=True)
put(TT, "A11", "Discount factor at t0"); put(TT, "B11", f"=1/(1+{L}$B$7)^$B$5", fmt='0.0000')
put(TT, "A12", "Annuity factor, years 1 to t0"); put(TT, "B12", f"=(1-(1+{L}$B$7)^-$B$5)/{L}$B$7", fmt='0.0000')
put(TT, "A13", "Annuity factor, years t0+1 to T"); put(TT, "B13", f"={L}$B$27-B12", fmt='0.0000')
put(TT, "A14", "A6 yearly fees ($)"); put(TT, "B14", f"={L}$B$5*{L}$B$8*12", fmt=USD)
put(TT, "A15", "A6 expected transition cost, PV ($)"); put(TT, "B15", f"={L}$B$9*{L}$B$10/(1+{L}$B$7)^({L}$B$6/2)", fmt=USD)
put(TT, "A16", "A7 yearly cost after the headend ($)"); put(TT, "B16", f"={L}$B$5*{L}$B$12*12+{L}$B$13", fmt=USD)
put(TT, "A17", "A8 yearly cost ($)"); put(TT, "B17", f"={L}$B$14*{L}$B$15*12", fmt=USD)
put(TT, "A18", "A8 devices, one-off ($)"); put(TT, "B18", f"={L}$B$14*{L}$B$16", fmt=USD)
for k, (nm, ref) in enumerate([("Low", "$B$20"), ("Mid", "$B$21"), ("High", "$B$22")]):
    put(TT, f"A{19+k}", f"A9 yearly cost at {nm.lower()} adoption ($)"); put(TT, f"B{19+k}", f"={L}{ref}*{L}$B$5*{L}$B$17*12+{L}$B$18", fmt=USD)
put(TT, "A22", "A8 cost from t0 on, PV ($)"); put(TT, "B22", "=B18*B11+B17*B13", fmt=USD)
hdr(TT, 24, 1, ["Alternative", "Adoption", "Probability", "Action once adoption is known", "Path PV cost ($)", "Best at this node ($)", "Chosen"])
P = {"Low": f"{L}$B$23", "Mid": f"{L}$B$24", "High": f"{L}$B$25"}
A9Y = {"Low": "$B$19", "Mid": "$B$20", "High": "$B$21"}
rows = [
 ("A6 Managed streaming (per bed)", "Low", "Keep A6", f"={L}C33"),
 ("", "", "Switch to A9 (pay per user)", f"=$B$14*$B$12+$B$6*$B$14/12*$B$11+{A9Y['Low']}*$B$13"),
 ("", "", "Switch to A8 (lounges only)", f"=$B$14*$B$12+$B$6*$B$14/12*$B$11+$B$22"),
 ("", "Mid", "Keep A6", f"={L}D33"),
 ("", "", "Switch to A9 (pay per user)", f"=$B$14*$B$12+$B$6*$B$14/12*$B$11+{A9Y['Mid']}*$B$13"),
 ("", "High", "Keep A6", f"={L}E33"),
 ("A7 Campus IPTV (university-run)", "Low", "Keep A7", f"={L}C34"),
 ("", "", "Switch to A8 (lounges only)", f"={L}$B$11+$B$16*$B$12+$B$22"),
 ("", "Mid", "Keep A7", f"={L}D34"),
 ("", "High", "Keep A7", f"={L}E34"),
 ("A8 Lounges + own devices", "", "", f"={L}F35"),
 ("A9 Opt-in subsidy (per user)", "Low", "Keep A9", f"={L}C36"),
 ("", "", "Switch to A8 (lounges only)", f"={A9Y['Low']}*$B$12+$B$22"),
 ("", "Mid", "Keep A9", f"={L}D36"),
 ("", "High", "Keep A9", f"={L}E36"),
 ("", "", "Switch to A6 (per bed)", f"={A9Y['High']}*$B$12+$B$7*$B$11+$B$14*$B$13+$B$15"),
 ("A10 Lounges + on-demand library", "", "", f"={L}F37"),
]
r = 25; groups = []
for alt, ad, act, f in rows:
    put(TT, f"A{r}", alt, bold=bool(alt))
    if alt: groups.append([alt, []])
    if ad or not act:                       # a new chance outcome (or a single-path alternative)
        groups[-1][1].append([ad, r, r])
        put(TT, f"B{r}", ad); put(TT, f"C{r}", f"={P[ad]}" if ad else 1, GREEN if ad else BLUE, M2)
    else:                                   # another action under the same outcome
        groups[-1][1][-1][2] = r; put(TT, f"B{r}", ""); put(TT, f"C{r}", "")
    put(TT, f"D{r}", act); put(TT, f"E{r}", f, fmt=USD); put(TT, f"F{r}", ""); put(TT, f"G{r}", "")
    r += 1
for alt, nodes in groups:
    for ad, r1, r2 in nodes:
        put(TT, f"F{r1}", f"=MIN(E{r1}:E{r2})", fmt=USD)
        for rr in range(r1, r2 + 1):
            put(TT, f"G{rr}", f'=IF(E{rr}=MIN($E${r1}:$E${r2}),"✓","")')
hdr(TT, 44, 1, ["Alternative", "Expected PV cost, no switching ($)", "Expected PV cost, with switching ($)", "Value of flexibility ($)", "Rank (with switching)"])
summ = []
for k, (alt, nodes) in enumerate(groups):
    rr = 45 + k; put(TT, f"A{rr}", alt, bold=True)
    put(TT, f"B{rr}", f"={L}F{33 + k}", GREEN, USD)
    put(TT, f"C{rr}", "=" + "+".join(f"C{n[1]}*F{n[1]}" for n in nodes), fmt=USD, fill=KEY)
    put(TT, f"D{rr}", f"=B{rr}-C{rr}", fmt=USD)
    put(TT, f"E{rr}", f"=RANK(C{rr},$C$45:$C$49,1)", fmt='0')
put(TT, "A51", "Lowest expected cost (tree's choice)", bold=True); put(TT, "B51", "=INDEX($A$45:$A$49,MATCH(MIN($C$45:$C$49),$C$45:$C$49,0))", fill=KEY)
put(TT, "A52", "Lowest expected cost among in-room options (A6, A7, A9)", bold=True)
put(TT, "B52", '=IF(C48=MIN(C45,C46,C48),A48,IF(C45<C46,A45,A46))', fill=KEY)
note(TT, "A54", "Reading: on cost alone the tree picks lounges only (A8), the option that offers the least. That is why the report turns to a multiattribute evaluation (9_Today, rows 91–100).")
note(TT, "A55", "Path costs above are PVs over the 5-year horizon at the 9_Today discount rate.")
widths(TT, {"A": 44, "B": 22, "C": 22, "D": 30, "E": 18, "F": 20, "G": 10})
TT.row_dimensions[24].height = 32; TT.row_dimensions[44].height = 32

for wsx in wb.worksheets:
    wsx.sheet_view.showGridLines = False
    if wsx.title != "7_MC_Sim":
        for row in wsx.iter_rows():
            for c in row:
                if c.value is not None and c.font is not None and c.font.name != F:
                    c.font = Font(name=F, bold=c.font.bold, italic=c.font.italic, color=c.font.color, size=c.font.size)
wb.save("Group4_Decision_Model.xlsx")
print("saved")
