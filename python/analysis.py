# %% [markdown]
# # Bucknell Cable TV Decision, Extended Decision Analysis (Python)
# **SIE 522 · Term Project · Group 4** · Base paper: Willoughby & Zappe (2017), *Journal of Modelling in Management* 12(2), 291–302.
#
# This notebook complements the Excel model (`Group4_Decision_Model.xlsx`). Excel holds the transparent, formula-level models;
# Python carries the analyses that need scale: high-resolution strategy regions, Bayesian pre-posterior analysis of the pilot size,
# large-scale Monte Carlo with convergence and correlated inputs, value-of-information rankings, weight-space maps, and an
# independent re-implementation used to verify the Excel results.
#
# | Section | Report section | Content |
# |---|---|---|
# | 1 | 3.2.1 | Inputs, model functions, calibration of the payoff structure |
# | 2 | 3.2.1 / 3.2.4 | Decision trees and influence diagrams (Graphviz) |
# | 3 | 3.2.2 | Risk profiles, stochastic dominance, certainty equivalents |
# | 4 | 3.2.3 / 3.2.4 | Diagnosis of the original model and the reformulated model |
# | 5 | 3.2.4 / 3.2.6c | High-resolution strategy regions (paper's three regions under both models) |
# | 6 | 3.2.5 | Value of the pilot and optimal pilot size (Beta-Binomial pre-posterior analysis) |
# | 7 | 3.2.6b | Monte Carlo at scale: convergence, correlated inputs, regression-based sensitivity |
# | 8 | 3.2.8 | Information tornado: EVPI of chance events and EVPPI of uncertain inputs |
# | 9 | 3.2.7 | Multiattribute analysis: weight-space (ternary) maps |
# | 10 | 3.2.11 | Today's alternatives: adoption uncertainty, optimal survey size, weight-space map |
# | 11 | 3.2.9 | Verification against the Excel model |
# | 12 | Annex | Export of key results |
#
# **Reproducibility:** all random draws use a fixed seed (522). Figures are written to `figures/` at 300 dpi.

# %%
import json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from scipy import stats, optimize, special
warnings.filterwarnings("ignore")

FIG = Path("figures"); FIG.mkdir(exist_ok=True)
SEED = 522
rng = np.random.default_rng(SEED)

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
mpl.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.labelcolor": INK2,
    "axes.edgecolor": "#b8b7b2", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2,
    "legend.frameon": False, "figure.dpi": 110, "lines.linewidth": 2, "text.color": INK,
})
# Fixed categorical order (color follows the entity in every figure)
CODES = ["REP", "HYB", "UTP", "DN", "WEB"]
NAMES = {"REP": "Replace cable plant", "HYB": "Fiber + coax hybrid", "UTP": "UTP cable", "DN": "Data network", "WEB": "Web TV"}
COL = {"DN": "#2a78d6", "WEB": "#eb6834", "UTP": "#1baf7a", "HYB": "#eda100", "REP": "#e87ba4"}

def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.show()

# %% [markdown]
# ## 1. Inputs, model functions and calibration (3.2.1)
# Inputs are the paper's Tables 1–2. Installation costs are scaled (UTP = 1.00); failure and obsolescence costs are in $M.
# The **original model** (the paper's, "Structure B"): a failed installation costs F; a successful one costs the installation
# (s·C) plus the obsolescence cost O if the technology becomes obsolete.
# The **reformulated model**: a failed installation is written off and followed by the cheapest *proven* alternative
# (original-model EMV), plus an optional extra penalty.

# %%
A = pd.DataFrame({
    "code": CODES,
    "C":      [1.84, 1.50, 1.00, 0.38, 0.10],   # scaled installation cost (Table 1)
    "Ps":     [0.97, 0.98, 0.90, 0.60, 0.10],   # P(successful installation) (Table 2)
    "Po":     [0.98, 0.98, 0.80, 0.20, 0.40],   # P(obsolescence | success) (Table 2)
    "F":      [2.5, 2.5, 2.5, 2.5, 3.5],        # failure cost, $M
    "table3": [2.71, 2.47, 1.83, 1.00, 2.14],   # paper's scaled EMVs (Table 3)
    "mature": [True, True, True, False, False],
}).set_index("code")
OBS, S, PEN = 2.0, 1.2, 0.0
C0, PS0, PO0, F0 = (A[c].values.astype(float) for c in ["C", "Ps", "Po", "F"])
MATURE = A["mature"].values
IDN, IWEB, IUTP = CODES.index("DN"), CODES.index("WEB"), CODES.index("UTP")

def emv_original(C=C0, Ps=PS0, Po=PO0, F=F0, s=S, O=OBS):
    """Paper's model. Works on scalars or arrays with alternatives on the last axis."""
    return Ps * (s * C + Po * O) + (1 - Ps) * F

def fallback(orig):
    """Cheapest proven (mature) alternative other than i, evaluated with the original model."""
    orig = np.asarray(orig, float)
    fb = np.empty_like(orig)
    for i in range(orig.shape[-1]):
        m = MATURE.copy(); m[i] = False
        fb[..., i] = orig[..., m].min(axis=-1)
    return fb

def emv_reformulated(C=C0, Ps=PS0, Po=PO0, F=F0, s=S, O=OBS, pen=PEN):
    orig = emv_original(C, Ps, Po, F, s, O)
    return Ps * (s * C + Po * O) + (1 - Ps) * (s * C + pen + fallback(orig))

base = pd.DataFrame({"EMV original ($M)": emv_original(), "EMV reformulated ($M)": emv_reformulated()}, index=CODES)
base["Scaled (÷DN)"] = base["EMV original ($M)"] / base.loc["DN", "EMV original ($M)"]
base["Paper Table 3"] = A["table3"]
base.round(3)

# %%
# Calibration: which structure, and which $M-per-scaled-unit factor s, reproduce Table 3?
def structA(s): return s * C0 + (1 - PS0) * F0 + PS0 * PO0 * OBS
def structB(s): return emv_original(s=s)
def structC(s): return s * C0 + (1 - PS0) * F0 + PO0 * OBS
def sse(fn, s):
    e = fn(s); return float(np.sum((e / e[IDN] - A["table3"].values) ** 2))
cal = {}
for nm, fn in [("A: installation always paid", structA), ("B: failure replaces installation", structB),
               ("C: obsolescence unconditional", structC)]:
    r = optimize.minimize_scalar(lambda s: sse(fn, s), bounds=(0.1, 5), method="bounded")
    cal[nm] = (r.x, r.fun)
cal_df = pd.DataFrame(cal, index=["s* ($M/unit)", "min SSE"]).T
display(cal_df.style.format("{:.4f}"))

ss = np.linspace(0.5, 2.5, 401)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for (nm, fn), c in zip([("Structure A", structA), ("Structure B (paper's model)", structB), ("Structure C", structC)],
                       ["#b8b7b2", COL["DN"], "#7c7b76"]):
    ax.plot(ss, [sse(fn, s) for s in ss], color=c, label=nm, lw=2.4 if "B" in nm else 1.6)
sB = cal["B: failure replaces installation"][0]
ax.axvline(sB, color=COL["DN"], lw=1, ls=":")
ax.annotate(f"s* = {sB:.3f} $M per scaled unit\nSSE = {cal['B: failure replaces installation'][1]:.5f}",
            xy=(sB, 0.003), xytext=(1.78, 0.008), color=INK, fontsize=8.5, va="bottom", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.set(ylim=(0, 0.5), xlabel="Scale factor s ($M per scaled unit)", ylabel="Squared error vs Table 3",
       title="Fit of three payoff structures to the paper's Table 3")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=8.5); save(fig, "fig01_calibration")

# %% [markdown]
# ## 2. Decision trees and influence diagrams (3.2.1, 3.2.4, 3.2.5)

# %%
import graphviz
def money(x): return f"${x:.2f}M"
HI = COL["DN"]
def draw_tree(root, xcols, figsize, title, fname):
    leaves = [0]
    def layout(nd, d):
        nd["x"] = xcols[d]
        if not nd.get("children"):
            nd["y"] = -leaves[0]; leaves[0] += 1
        else:
            for ch in nd["children"]: layout(ch, d + 1)
            nd["y"] = (nd["children"][0]["y"] + nd["children"][-1]["y"]) / 2
    layout(root, 0)
    fig, ax = plt.subplots(figsize=figsize)
    def draw(nd):
        for ch in nd.get("children", []):
            hi = ch.get("hi", False); col, lw = (HI, 2.4) if hi else ("#9a9994", 1.1)
            xs, xe = nd["x"], ch["x"]; xm = xs + 0.16 * (xe - xs)
            ax.plot([xs, xm, xe], [nd["y"], ch["y"], ch["y"]], color=col, lw=lw, zorder=1, solid_capstyle="butt")
            xt = (xm + xe) / 2
            ax.text(xt, ch["y"] + 0.13, ch["label"], ha="center", va="bottom", fontsize=8.5, color=INK, fontweight="bold" if hi and nd is root else "normal")
            if ch.get("below"): ax.text(xt, ch["y"] - 0.13, ch["below"], ha="center", va="top", fontsize=8, color=INK2)
            draw(ch)
        t = nd["type"]
        if t == "D": ax.scatter(nd["x"], nd["y"], marker="s", s=150, c="#cde2fb", edgecolors=INK, linewidths=1, zorder=3)
        elif t == "C": ax.scatter(nd["x"], nd["y"], marker="o", s=110, c="#f3f2ee", edgecolors=INK, linewidths=1, zorder=3)
        else:
            ax.scatter(nd["x"], nd["y"], marker="<", s=70, c=INK, zorder=3)
            ax.text(nd["x"] + 0.12, nd["y"], nd["value"], va="center", ha="left", fontsize=9, color=INK)
    draw(root)
    ax.set_xlim(xcols[0] - 0.3, xcols[-1] + 2.2); ax.set_ylim(-leaves[0] + 0.4, 0.8); ax.axis("off")
    ax.set_title(title, loc="left"); save(fig, fname)

def tree_original():
    emv = emv_original(); best = int(np.argmin(emv)); kids = []
    for i, c in enumerate(CODES):
        h = i == best
        obs = {"type": "C", "label": "Success", "below": f"p = {PS0[i]:.2f}", "hi": h, "children": [
            {"type": "T", "label": "Obsolete", "below": f"p = {PO0[i]:.2f}", "value": money(S * C0[i] + OBS), "hi": h},
            {"type": "T", "label": "Not obsolete", "below": f"p = {1-PO0[i]:.2f}", "value": money(S * C0[i]), "hi": h}]}
        fail = {"type": "T", "label": "Failure", "below": f"p = {1-PS0[i]:.2f}", "value": money(F0[i]), "hi": h}
        kids.append({"type": "C", "label": NAMES[c], "below": f"EMV {money(emv[i])}", "hi": h, "children": [obs, fail]})
    draw_tree({"type": "D", "children": kids}, [0, 2.4, 4.1, 5.8], (10, 7.2),
              "Original decision tree (paper's model), costs in $M", "fig02_tree_original")
tree_original()

# %%
def tree_reformulated():
    orig, ref = emv_original(), emv_reformulated(); fb = fallback(orig); kids = []
    for i, c in enumerate(CODES):
        if c != "DN":
            kids.append({"type": "T", "label": NAMES[c], "below": "same structure", "value": f"EMV {money(ref[i])}"}); continue
        fbk = [{"type": "T", "label": f"Fallback: {NAMES[CODES[j]]}", "below": f"EMV {money(orig[j])}",
                "value": f"{money(S*C0[i])} + {money(orig[j])} = {money(S*C0[i]+PEN+orig[j])}", "hi": bool(orig[j] == fb[i])}
               for j in np.where(MATURE)[0]]
        kids.append({"type": "C", "label": NAMES[c], "below": f"EMV {money(ref[i])}", "hi": True, "children": [
            {"type": "C", "label": "Success", "below": f"p = {PS0[i]:.2f}", "hi": True, "children": [
                {"type": "T", "label": "Obsolete", "below": f"p = {PO0[i]:.2f}", "value": money(S * C0[i] + OBS), "hi": True},
                {"type": "T", "label": "Not obsolete", "below": f"p = {1-PO0[i]:.2f}", "value": money(S * C0[i]), "hi": True}]},
            {"type": "D", "label": "Failure, then write-off", "below": f"p = {1-PS0[i]:.2f}", "hi": True, "children": fbk}]})
    draw_tree({"type": "D", "children": kids}, [0, 2.4, 4.1, 6.0], (10.5, 5.2),
              "Reformulated decision tree for the data network, costs in $M", "fig03_tree_reformulated")
tree_reformulated()

# %%
def influence(kind):
    g = graphviz.Digraph(kind, format="png", graph_attr=dict(rankdir="LR", dpi="300", fontname="Arial", nodesep="0.5"),
                         node_attr=dict(fontname="Arial", fontsize="10", style="filled", penwidth="1.2"),
                         edge_attr=dict(color="#52514e"))
    dec = dict(shape="box", fillcolor="#cde2fb", color=COL["DN"]); ch = dict(shape="ellipse", fillcolor="#f3f2ee", color="#7c7b76")
    val = dict(shape="box", style="rounded,filled", fillcolor="#e2efda", color="#1baf7a")
    g.node("T", "Delivery\ntechnology", **dec); g.node("I", "Installation\noutcome", **ch)
    g.node("O", "Obsolescence", **ch); g.node("C", "Total cost", **val)
    g.edges([("T", "I"), ("T", "O"), ("I", "C"), ("O", "C"), ("T", "C")])
    if kind != "original":
        g.node("FB", "Fallback\ntechnology", **dec); g.edge("I", "FB", style="dashed"); g.edge("FB", "C")
    if kind == "pilot":
        g.node("P", "Pilot result\n(70 rooms)", **ch); g.edge("I", "P"); g.edge("P", "T", style="dashed")
    return g
for k in ["original", "reformulated", "pilot"]:
    influence(k).render(FIG / f"fig04_influence_{k}", cleanup=True)
influence("pilot")

# %% [markdown]
# ## 3. Risk profiles, stochastic dominance and risk attitude (3.2.2)

# %%
def outcomes(i, Ps=PS0, Po=PO0):
    """(probability, cost) of the three paths of alternative i in the original model."""
    return np.array([1 - Ps[i], Ps[i] * Po[i], Ps[i] * (1 - Po[i])]), np.array([F0[i], S * C0[i] + OBS, S * C0[i]])
pts = np.unique(np.concatenate([outcomes(i)[1] for i in range(5)]))
def cdf(i, x):
    p, c = outcomes(i); return np.array([p[c <= xx + 1e-12].sum() for xx in np.atleast_1d(x)])
dom = {c: bool(np.all(cdf(IDN, pts) >= cdf(i, pts) - 1e-12)) for i, c in enumerate(CODES) if c != "DN"}
print("Data network first-order dominates:", dom)

fig, ax = plt.subplots(figsize=(6.8, 3.9))
xs = np.linspace(0, 4.5, 2000)
for i, c in enumerate(CODES):
    ax.step(xs, cdf(i, xs), where="post", color=COL[c], lw=2.6 if c == "DN" else 1.8, label=NAMES[c])
ax.set(xlabel="Total cost ($M)", ylabel="P(cost ≤ x)", ylim=(0, 1.02), xlim=(0, 4.5),
       title="Cumulative risk profiles (paper's model)")
ax.annotate("Web TV: 6% chance of the lowest cost\n→ no first-order dominance", xy=(0.12, 0.06), xytext=(0.6, 0.30),
            fontsize=8.5, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.legend(loc="upper left", bbox_to_anchor=(0.13, 0.97), fontsize=8.5); save(fig, "fig05_risk_profiles")

# Certainty equivalents (costs): U(x) = -exp(x/R)  ->  CE = R ln E[exp(c/R)]
Rs = np.logspace(-1, 2, 200)
CE = np.array([[R * np.log(np.sum(outcomes(i)[0] * np.exp(outcomes(i)[1] / R))) for i in range(5)] for R in Rs])
fig, ax = plt.subplots(figsize=(6.8, 3.6))
for i, c in enumerate(CODES): ax.plot(Rs, CE[:, i], color=COL[c], lw=2.6 if c == "DN" else 1.6, label=NAMES[c])
ax.set_xscale("log"); ax.set(xlabel="Risk tolerance R ($M, log scale), smaller R = more risk averse",
                             ylabel="Certainty equivalent cost ($M)", title="Certainty equivalent vs. risk tolerance")
ax.legend(fontsize=8.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2)); save(fig, "fig06_certainty_equivalents")
print("Preferred alternative for every R in [0.1, 100]:", {CODES[k] for k in CE.argmin(axis=1)})

# %% [markdown]
# ## 4. Diagnosis of the original model and the reformulated model (3.2.3–3.2.4)

# %%
p = np.linspace(0, 1, 201)
def sweep_dn(model, p):
    Ps = np.tile(PS0, (len(p), 1)); Ps[:, IDN] = p
    return model(Ps=Ps)
eo, er = sweep_dn(emv_original, p), sweep_dn(emv_reformulated, p)
best_other_o = np.delete(eo, IDN, axis=1).min(axis=1); best_other_r = np.delete(er, IDN, axis=1).min(axis=1)
be_r = p[np.argmax(er[:, IDN] <= best_other_r)]
succ = S * C0[IDN] + PO0[IDN] * OBS
fail_r = S * C0[IDN] + PEN + fallback(emv_original())[IDN]
be_exact = (fail_r - np.delete(emv_reformulated(), IDN).min()) / (fail_r - succ)
print(f"Original model: DN optimal for all p? {np.all(eo[:, IDN] <= best_other_o)}")
print(f"Reformulated model: break-even P(success) of DN = {be_exact:.3f}")

fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.9), sharey=True)
for ax, e, bo, ttl in [(axs[0], eo, best_other_o, "Paper's model"),
                       (axs[1], er, best_other_r, "Reformulated model")]:
    ax.plot(p, e[:, IDN], color=COL["DN"], label="Data network", lw=2.6)
    ax.plot(p, bo, color="#7c7b76", ls="--", label="Best alternative", lw=1.8)
    ax.axvline(0.60, color=INK2, lw=0.8, ls=":"); ax.text(0.61, 0.25, "assessed\nP = 0.60", fontsize=8, color=INK2)
    ax.set(xlabel="P(successful installation), data network", title=ttl, xlim=(0, 1), ylim=(0, 4))
axs[0].fill_between(p, eo[:, IDN], best_other_o, color=COL["DN"], alpha=0.08)
axs[0].annotate("even a certain failure ($2.50M) beats\nUTP's expected cost ($2.77M)", xy=(0.0, 2.5), xytext=(0.03, 3.45),
                fontsize=8, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
axs[1].axvline(be_exact, color=COL["DN"], lw=1, ls="--")
axs[1].text(be_exact + 0.015, 3.6, f"break-even\nP = {be_exact:.2f}", fontsize=8, color=COL["DN"])
axs[0].set_ylabel("Expected cost ($M)"); axs[0].legend(loc="lower left", fontsize=8.5)
save(fig, "fig07_diagnosis_original_vs_reformulated")

# %% [markdown]
# ## 5. High-resolution strategy regions (3.2.4, 3.2.6c)
# The paper's three two-way strategy regions, recomputed on a 300×300 grid under the original **and** the reformulated model,
# plus a new region: P(success) of the data network × extra failure penalty.

# %%
def region_plot(ax, X, Y, best, xlabel, ylabel, title, codes=CODES, cols=COL, marker=None):
    present = sorted(set(np.unique(best)))
    cmap = ListedColormap([cols[codes[k]] for k in range(len(codes))])
    ax.pcolormesh(X, Y, best, cmap=cmap, vmin=-0.5, vmax=len(codes) - 0.5, shading="auto", alpha=0.85, rasterized=True)
    for k in present:
        m = best == k
        if m.mean() < 0.012: continue
        if marker is not None:
            far = m & (np.hypot((X - marker[0]) / np.ptp(X), (Y - marker[1]) / np.ptp(Y)) > 0.2)
            if far.sum() > 0.3 * m.sum(): m = far
        ax.text(np.median(X[m]), np.median(Y[m]), codes[k], ha="center", va="center", fontsize=9, fontweight="bold",
                color="white" if codes[k] in ("DN", "UTP") else INK)
    if marker is not None:
        ax.plot(*marker, marker="o", ms=8, mfc="white", mec=INK, mew=1.5, clip_on=False, zorder=5); ax.annotate("base case", marker, xytext=(5, 5),
                textcoords="offset points", fontsize=8, color=INK)
    ax.set(xlabel=xlabel, ylabel=ylabel, title=title); ax.grid(False)

n = 300
def grid_eval(model, setter, xv, yv):
    X, Y = np.meshgrid(xv, yv)
    C, Ps, Po, F = (np.tile(v, (X.size, 1)) for v in (C0, PS0, PO0, F0))
    kw = dict(C=C, Ps=Ps, Po=Po, F=F); setter(kw, X.ravel(), Y.ravel())
    pen = kw.pop("pen", PEN)
    e = model(**kw, pen=pen) if model is emv_reformulated else model(**kw)
    return X, Y, e.argmin(axis=1).reshape(X.shape)

def set_costs(kw, x, y): kw["C"][:, IDN] = C0[IDN] * x; kw["C"][:, IUTP] = C0[IUTP] * y
def set_ps(kw, x, y): kw["Ps"][:, IDN] = x; kw["Ps"][:, IWEB] = y
def set_webF(kw, x, y): kw["Ps"][:, IDN] = x; kw["F"][:, IWEB] = F0[IWEB] * y
mult = np.linspace(0.1, 6, n); prob = np.linspace(0, 1, n); fm = np.linspace(0.1, 2, n)
specs = [(set_costs, mult, mult, "DN installation cost (× base)", "UTP installation cost (× base)", (1, 1), "Region 1: installation costs"),
         (set_ps, prob, prob, "P(success), data network", "P(success), Web TV", (0.6, 0.1), "Region 2: success probabilities"),
         (set_webF, prob, fm, "P(success), data network", "Web TV failure cost (× base)", (0.6, 1), "Region 3: Web TV failure cost")]
fig, axs = plt.subplots(3, 2, figsize=(9.6, 12.5))
for r, (st, xv, yv, xl, yl, mk, ttl) in enumerate(specs):
    for c, (model, mn) in enumerate([(emv_original, "paper's model"), (emv_reformulated, "reformulated")]):
        X, Y, b = grid_eval(model, st, xv, yv)
        region_plot(axs[r, c], X, Y, b, xl, yl, f"{ttl}, {mn}", marker=mk)
fig.tight_layout(); save(fig, "fig08_strategy_regions_paper_vs_reformulated")

def set_pen(kw, x, y): kw["Ps"][:, IDN] = x; kw["pen"] = y[:, None]
X, Y, b = grid_eval(emv_reformulated, set_pen, prob, np.linspace(0, 3, n))
fig, ax = plt.subplots(figsize=(6.2, 4.4))
region_plot(ax, X, Y, b, "P(successful installation), data network", "Extra penalty after a failed installation ($M)",
            "Reformulated model: P(success) × failure penalty", marker=(0.6, 0.0))
save(fig, "fig09_strategy_region_penalty")

# %% [markdown]
# ## 6. Value of the pilot study and optimal pilot size (3.2.5)
# **6a, Pilot reliability.** EVII of a pilot with reliability P(OK | success) and P(OK | failure), reformulated model.
#
# **6b, Optimal pilot size (Beta-Binomial pre-posterior analysis).** Let θ be the share of rooms in which the IP delivery works
# reliably. A campus-wide installation "succeeds" if θ ≥ τ = 0.95. The prior on θ is a Beta distribution calibrated so that
# P(θ ≥ τ) = 0.60 (the paper's assessment). A pilot of n rooms observes k working rooms (Binomial); the posterior is
# Beta(α+k, β+n−k). For each n we compute the expected cost of deciding *after* the pilot (pre-posterior analysis), the
# expected value of sample information EVSI(n), and the net value EVSI(n) − pilot cost(n).

# %%
ref0 = emv_reformulated(); E0 = ref0.min(); B_other = np.delete(ref0, IDN).min()
pS = PS0[IDN]
def evii(a, b, p=pS):
    ok = np.minimum(a * p * succ + b * (1 - p) * fail_r, (a * p + b * (1 - p)) * B_other)
    nok = np.minimum((1 - a) * p * succ + (1 - b) * (1 - p) * fail_r, ((1 - a) * p + (1 - b) * (1 - p)) * B_other)
    return E0 - ok - nok
evpi = E0 - (pS * min(succ, B_other) + (1 - pS) * min(fail_r, B_other))
print(f"EVPI (reformulated) = ${evpi*1e6:,.0f};  EVII at (0.90, 0.20) = ${evii(0.9, 0.2)*1e6:,.0f}")
aa, bb = np.meshgrid(np.linspace(0.5, 1, 201), np.linspace(0, 0.5, 201))
fig, ax = plt.subplots(figsize=(6.2, 4.4))
EV = np.clip(evii(aa, bb) * 1000, 0, None)
cs = ax.contourf(bb, aa, EV, levels=np.r_[-1, np.arange(20, 220, 20)], cmap="Blues")
cl = ax.contour(bb, aa, EV, levels=[50, 100, 150], colors="white", linewidths=0.8)
ax.contour(bb, aa, EV, levels=[0.5], colors=INK2, linewidths=0.8, linestyles="--")
ax.text(0.30, 0.66, "EVII = $0: the pilot could not\nchange the decision", ha="center", fontsize=8.5, color=INK2)
ax.clabel(cl, fmt="$%dK", fontsize=8); cb = fig.colorbar(cs, ax=ax, label="EVII ($ thousands)"); cb.set_ticks([0, 40, 80, 120, 160, 200])
ax.plot(0.2, 0.9, "o", mfc="white", mec=INK, ms=8); ax.annotate("assumed pilot", (0.2, 0.9), xytext=(6, 6), textcoords="offset points", fontsize=8)
ax.set(xlabel="P(pilot OK | full installation fails)", ylabel="P(pilot OK | full installation succeeds)",
       title=f"Value of the pilot vs its reliability (EVPI = ${evpi*1000:.0f}K)"); ax.grid(False)
save(fig, "fig10_pilot_reliability")

# %%
TAU = 0.95
def beta_prior(kappa, target=pS, tau=TAU):
    f = lambda m: (1 - stats.beta.cdf(tau, m * kappa, (1 - m) * kappa)) - target
    m = optimize.brentq(f, 0.5, 0.9999); return m * kappa, (1 - m) * kappa
def ev_after_pilot(n, a, b):
    k = np.arange(n + 1)
    pk = stats.betabinom.pmf(k, n, a, b)
    post = 1 - stats.beta.cdf(TAU, a + k, b + n - k)
    cost = np.minimum(post * succ + (1 - post) * fail_r, B_other)
    return float(np.sum(pk * cost)), float(np.sum(pk * (post * succ + (1 - post) * fail_r <= B_other)))
FIXED, PER_ROOM = 25_000, 400          # team assumption: pilot set-up + per-room equipment, installation, monitoring
ns = np.arange(0, 401)
res = {}
for kappa in [20, 40, 80]:
    a, b = beta_prior(kappa)
    evsi = np.array([E0 - ev_after_pilot(int(nn), a, b)[0] for nn in ns]) * 1e6
    res[kappa] = (a, b, evsi)
a40, b40, evsi40 = res[40]
cost_pilot = np.where(ns > 0, FIXED + PER_ROOM * ns, 0)
net = evsi40 - cost_pilot; nstar = int(ns[np.argmax(net)])
print(f"Prior (κ=40): Beta({a40:.2f}, {b40:.2f}), prior mean θ = {a40/(a40+b40):.3f}")
print(f"EVSI(70) = ${evsi40[70]:,.0f};  net(70) = ${net[70]:,.0f};  optimal n* = {nstar} rooms, net = ${net[nstar]:,.0f}")
pilot_summary = {"evpi": evpi * 1e6, "evii_assumed": evii(0.9, 0.2) * 1e6, "evsi_70": evsi40[70], "net_70": net[70],
                 "n_star": nstar, "net_star": net[nstar], "evsi_star": evsi40[nstar]}
sens = []
for kappa in [20, 40, 80]:
    for pr in [200, 400, 800]:
        nt = res[kappa][2] - np.where(ns > 0, FIXED + pr * ns, 0); sens.append((kappa, pr, int(ns[np.argmax(nt)]), nt.max(), nt[70]))
sens_df = pd.DataFrame(sens, columns=["prior κ", "cost per room ($)", "optimal n*", "max net value ($)", "net value at n=70 ($)"])
display(sens_df.style.format({"max net value ($)": "{:,.0f}", "net value at n=70 ($)": "{:,.0f}"}))

fig, ax = plt.subplots(figsize=(7.2, 4.2))
ax.plot(ns, evsi40 / 1000, color=COL["DN"], label="EVSI(n), value of a pilot of n rooms")
ax.plot(ns, cost_pilot / 1000, color="#7c7b76", ls="--", lw=1.6, label=f"Pilot cost (\\${FIXED/1000:.0f}K + \\${PER_ROOM}/room)")
ax.plot(ns, net / 1000, color=COL["UTP"], label="Net value = EVSI − cost")
ax.axhline(evpi * 1000, color=INK2, lw=0.8, ls=":"); ax.text(300, evpi * 1000 + 4, f"EVPI = ${evpi*1000:.0f}K", fontsize=8, color=INK2)
ax.plot(70, net[70] / 1000, "o", mfc="white", mec=INK, ms=7); ax.annotate(f"actual pilot: 70 rooms\nnet ${net[70]/1000:.0f}K", (70, net[70] / 1000),
        xytext=(-30, -42), textcoords="offset points", fontsize=8, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax.plot(nstar, net[nstar] / 1000, "o", color=COL["UTP"], ms=7); ax.annotate(f"optimum n* = {nstar}\nnet ${net[nstar]/1000:.0f}K", (nstar, net[nstar] / 1000),
        xytext=(8, 8), textcoords="offset points", fontsize=8)
ax.set(xlabel="Pilot size n (rooms)", ylabel="$ thousands", ylim=(-45, 240), xlim=(0, 400),
       title="Value of the pilot by number of rooms"); ax.legend(loc="center right", fontsize=8.5)
save(fig, "fig11_optimal_pilot_size")

# %% [markdown]
# ## 7. Monte Carlo at scale (3.2.6b)
# Same distributions as the Excel model (probabilities ~ Beta with the paper's mean and κ = 20; costs ~ symmetric triangular ±25%),
# 200,000 iterations, a convergence check, correlated inputs through a Gaussian copula, and regression-based sensitivity.

# %%
KAPPA, SPREAD, NMC = 20, 0.25, 200_000
def tri(base, u1, u2): return base * (1 - SPREAD) + 2 * base * SPREAD * (u1 + u2) / 2
def sample(n, rng, rho_tech=0.0, rho_cost=0.0, kappa=None):
    kappa = KAPPA if kappa is None else kappa
    z = rng.standard_normal((n, 5))
    if rho_tech:   # correlate P(success) of the two IP-based technologies (DN, Web TV)
        L = np.linalg.cholesky(np.array([[1, rho_tech], [rho_tech, 1]]))
        z[:, [IDN, IWEB]] = z[:, [IDN, IWEB]] @ L.T
    Ps = stats.beta.ppf(stats.norm.cdf(z), PS0 * kappa, (1 - PS0) * kappa)
    Po = stats.beta.ppf(rng.random((n, 5)), PO0 * kappa, (1 - PO0) * kappa)
    if rho_cost:   # common factor in installation costs (labor / materials escalation)
        zc = np.sqrt(rho_cost) * rng.standard_normal((n, 1)) + np.sqrt(1 - rho_cost) * rng.standard_normal((n, 5))
        zc2 = np.sqrt(rho_cost) * rng.standard_normal((n, 1)) + np.sqrt(1 - rho_cost) * rng.standard_normal((n, 5))
        C = tri(C0, stats.norm.cdf(zc), stats.norm.cdf(zc2))
    else:
        C = tri(C0, rng.random((n, 5)), rng.random((n, 5)))
    F = np.column_stack([tri(2.5, rng.random(n), rng.random(n))] * 4 + [tri(3.5, rng.random(n), rng.random(n))])
    O = tri(OBS, rng.random(n), rng.random(n))[:, None]
    return dict(C=C, Ps=Ps, Po=Po, F=F, O=O)
mc = sample(NMC, np.random.default_rng(SEED))
eo_mc = emv_original(mc["C"], mc["Ps"], mc["Po"], mc["F"], O=mc["O"])
er_mc = emv_reformulated(mc["C"], mc["Ps"], mc["Po"], mc["F"], O=mc["O"])
def summ(e):
    return pd.DataFrame({"mean": e.mean(0), "sd": e.std(0, ddof=1), "P5": np.percentile(e, 5, 0), "P95": np.percentile(e, 95, 0),
                         "P(optimal)": np.bincount(e.argmin(1), minlength=5) / len(e)}, index=CODES)
mc_orig, mc_ref = summ(eo_mc), summ(er_mc)
display(pd.concat({"Original model": mc_orig, "Reformulated model": mc_ref}, axis=1).round(4))
se_dn = mc_ref.loc["DN", "sd"] / np.sqrt(NMC); p_opt = mc_ref.loc["DN", "P(optimal)"]
print(f"DN reformulated EMV: {mc_ref.loc['DN','mean']:.4f} ± {1.96*se_dn:.4f} (95% CI);  P(DN optimal) = {p_opt:.4f} ± {1.96*np.sqrt(p_opt*(1-p_opt)/NMC):.4f}")

# Convergence
k = np.arange(1, NMC + 1)
run_mean = np.cumsum(er_mc[:, IDN]) / k
run_sd = np.sqrt(np.maximum(np.cumsum(er_mc[:, IDN] ** 2) / k - run_mean ** 2, 0))
run_p = np.cumsum(er_mc.argmin(1) == IDN) / k
fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.6))
idx = np.unique(np.logspace(1, np.log10(NMC), 400).astype(int)) - 1
axs[0].fill_between(k[idx], (run_mean - 1.96 * run_sd / np.sqrt(k))[idx], (run_mean + 1.96 * run_sd / np.sqrt(k))[idx], color=COL["DN"], alpha=0.18, lw=0)
axs[0].plot(k[idx], run_mean[idx], color=COL["DN"]); axs[0].axvline(5000, color=INK2, lw=0.8, ls=":")
axs[0].text(5400, run_mean[-1] + 0.05, "Excel run\n(5,000)", fontsize=8, color=INK2)
axs[0].set(xscale="log", xlabel="Iterations (log scale)", ylabel="Running mean EMV ($M)", title="Data network expected cost: convergence (95% CI)")
pci = 1.96 * np.sqrt(np.maximum(run_p * (1 - run_p), 1e-9) / k)
axs[1].fill_between(k[idx], (run_p - pci)[idx], np.minimum(run_p + pci, 1)[idx], color=COL["DN"], alpha=0.18, lw=0)
axs[1].plot(k[idx], run_p[idx], color=COL["DN"]); axs[1].axvline(5000, color=INK2, lw=0.8, ls=":")
axs[1].set(xscale="log", xlabel="Iterations (log scale)", ylabel="P(data network optimal)", ylim=(0.95, 1.005), title="Probability the data network is optimal")
fig.tight_layout(); save(fig, "fig12_mc_convergence")

# %%
# Correlated inputs
rhos = np.round(np.arange(-0.6, 0.91, 0.1), 2); out = []
for r in rhos:
    for kind in ["tech", "cost"]:
        if kind == "cost" and r < 0: continue
        m = sample(80_000, np.random.default_rng(SEED + 1), rho_tech=r if kind == "tech" else 0, rho_cost=r if kind == "cost" else 0)
        e = emv_reformulated(m["C"], m["Ps"], m["Po"], m["F"], O=m["O"])
        gap = e[:, IDN] - np.delete(e, IDN, axis=1).min(1)
        out.append((kind, r, (e.argmin(1) == IDN).mean(), e[:, IDN].std(), np.mean(np.maximum(gap, 0)) * 1e6))
corr_df = pd.DataFrame(out, columns=["type", "rho", "P(DN optimal)", "SD EMV DN", "Expected regret of DN ($)"])
fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.6))
for kind, c, lab in [("tech", COL["DN"], "P(success): data network ↔ Web TV"), ("cost", COL["HYB"], "Common factor in installation costs")]:
    d = corr_df[corr_df.type == kind]
    axs[0].plot(d.rho, d["P(DN optimal)"], color=c, marker="o", ms=4, label=lab)
    axs[1].plot(d.rho, d["Expected regret of DN ($)"] / 1000, color=c, marker="o", ms=4, label=lab)
axs[0].set(xlabel="Correlation ρ", ylabel="P(data network optimal)", title="P(data network optimal) vs. correlation")
axs[1].set(xlabel="Correlation ρ", ylabel="Expected regret of choosing DN ($K)", title="Expected regret of choosing the data network")
axs[0].legend(fontsize=8.5, loc="lower right"); fig.tight_layout(); save(fig, "fig13_mc_correlation")
display(corr_df.round(4))

# %%
# Regression-based sensitivity (standardized regression coefficients) on Δ = EMV_DN − best other (reformulated)
names_in = [f"Ps {c}" for c in CODES] + [f"Po {c}" for c in CODES] + [f"C {c}" for c in CODES] + ["F (alts 1–4)", "F Web TV", "Obsolescence cost"]
Xin = np.column_stack([mc["Ps"], mc["Po"], mc["C"], mc["F"][:, 0], mc["F"][:, 4], mc["O"][:, 0]])
delta = er_mc[:, IDN] - np.delete(er_mc, IDN, axis=1).min(1)
Z = (Xin - Xin.mean(0)) / Xin.std(0); yz = (delta - delta.mean()) / delta.std()
src, *_ = np.linalg.lstsq(np.column_stack([np.ones(NMC), Z]), yz, rcond=None); src = src[1:]
r2 = 1 - np.sum((yz - np.column_stack([np.ones(NMC), Z]) @ np.r_[0, src]) ** 2) / np.sum(yz ** 2)
sr_df = pd.DataFrame({"SRC": src, "Spearman": [stats.spearmanr(Xin[:, j], delta)[0] for j in range(Xin.shape[1])]}, index=names_in)
sr_df = sr_df.reindex(sr_df.SRC.abs().sort_values(ascending=False).index)
top = sr_df.head(10)[::-1]
fig, ax = plt.subplots(figsize=(6.6, 4.2))
ax.barh(top.index, top.SRC, color=["#9a9994" if v > 0 else COL["DN"] for v in top.SRC], height=0.6)
ax.axvline(0, color=INK2, lw=0.8)
ax.set(xlabel="Standardized regression coefficient on Δ = EMV(DN) − EMV(best other)",
       title=f"Standardized regression coefficients (R² = {r2:.2f})")
ax.text(0.03, 0.04, "gray (positive) = weakens the data network\nblue (negative) = strengthens it", transform=ax.transAxes, ha="left", fontsize=8, color=INK2)
save(fig, "fig14_simulation_tornado"); display(sr_df.round(3))

# %% [markdown]
# ## 8. Information tornado (3.2.8)
# **(a) EVPI of each chance event**, what it is worth to learn, before deciding, the outcome of one chance node
# (installation success or obsolescence of one technology), reformulated model, all else at base values.
#
# **(b) EVPPI of each uncertain input**, what it is worth to learn the true value of one *input estimate*, given the Monte Carlo
# distributions (stratified outer integration over 100 quantiles × 20,000 common-random-number inner draws), and how that value
# grows as the estimates become less precise (smaller Beta concentration κ).
#
# Note: learning UTP's outcomes has zero value because good news about UTP also makes it a cheaper *fallback* for the data network,
# which keeps the data network optimal.

# %%
def evpi_event(field, i):
    pr = (PS0 if field == "Ps" else PO0)[i]
    tot = 0.0
    for val, w in [(1.0, pr), (0.0, 1 - pr)]:
        Ps, Po = PS0.copy(), PO0.copy()
        (Ps if field == "Ps" else Po)[i] = val
        tot += w * emv_reformulated(Ps=Ps, Po=Po).min()
    return (E0 - tot) * 1e6
ev_rows = [(f"Installation outcome, {NAMES[c]}", evpi_event("Ps", i)) for i, c in enumerate(CODES)] + \
          [(f"Obsolescence, {NAMES[c]}", evpi_event("Po", i)) for i, c in enumerate(CODES)]
ev_df = pd.DataFrame(ev_rows, columns=["chance event", "EVPI ($)"]).set_index("chance event").sort_values("EVPI ($)", ascending=False)
# full clairvoyance over all 10 chance nodes (1,024 joint outcomes)
import itertools
tot = 0.0
for bits in itertools.product([0, 1], repeat=10):
    b = np.array(bits, float); Ps, Po = b[:5], b[5:]
    w = np.prod(np.where(Ps == 1, PS0, 1 - PS0)) * np.prod(np.where(Po == 1, PO0, 1 - PO0))
    tot += w * emv_reformulated(Ps=Ps, Po=Po).min()
evpi_all = (E0 - tot) * 1e6
print(f"EVPI of all ten chance events together = ${evpi_all:,.0f}")
display(ev_df.style.format("{:,.0f}"))

# %%
def to_X(m): return np.column_stack([m["Ps"], m["Po"], m["C"], m["F"][:, 0], m["F"][:, 4], m["O"][:, 0]])
def evppi(j, kappa=KAPPA, n_outer=100, n_inner=20_000, seed=SEED + 7):
    Xbase = to_X(sample(n_inner, np.random.default_rng(seed), kappa=kappa))
    Xbig = to_X(sample(100_000, np.random.default_rng(seed + 1), kappa=kappa))
    xq = np.quantile(Xbig[:, j], (np.arange(n_outer) + 0.5) / n_outer)   # outer: stratified quantiles of the input
    cond = []
    for v in xq:                                                         # inner: common random numbers for the rest
        X = Xbase.copy(); X[:, j] = v
        F = np.column_stack([X[:, 15]] * 4 + [X[:, 16]])
        cond.append(emv_reformulated(X[:, 10:15], X[:, 0:5], X[:, 5:10], F, O=X[:, 17:18]).mean(0))
    cond = np.array(cond)
    return max((cond.mean(0).min() - cond.min(1).mean()) * 1e6, 0.0)
evppi_df = pd.DataFrame({"EVPPI ($), base precision κ=20": [round(evppi(j), 0) for j in range(len(names_in))]}, index=names_in)
display(evppi_df.sort_values(evppi_df.columns[0], ascending=False).head(8))
print("At the base-case precision no single input estimate is worth researching (EVPPI ≈ $0 for all 18 inputs).")
# How imprecise must the estimates be before learning them has value?
kappas = [1.5, 2, 3, 4, 6, 8, 12, 20, 40]
focus = ["Ps DN", "Po DN", "C DN", "Ps WEB", "Po UTP", "Obsolescence cost"]
evk = pd.DataFrame({f: [evppi(names_in.index(f), kappa=k) for k in kappas] for f in focus}, index=kappas)
evk.index.name = "κ (Beta concentration)"
display(evk.round(0))

# %%
fig, axs = plt.subplots(1, 2, figsize=(11.8, 4.6), gridspec_kw=dict(width_ratios=[1.15, 1]))
d = ev_df.head(8)[::-1]
axs[0].barh(d.index, d["EVPI ($)"] / 1000, color=[COL[[c for c in CODES if NAMES[c] in s_][0]] for s_ in d.index], height=0.6)
axs[0].set(xlabel="EVPI ($ thousands)", title="(a) EVPI of each chance event", xlim=(0, 240))
for y, v in enumerate(d["EVPI ($)"] / 1000): axs[0].text(v + 2, y, f"${v:.0f}K", va="center", fontsize=8, color=INK2)
sty = {"Ps DN": (COL["DN"], "-"), "Po DN": (COL["DN"], "--"), "C DN": (COL["DN"], ":"), "Ps WEB": (COL["WEB"], "-"),
       "Po UTP": (COL["UTP"], "-"), "Obsolescence cost": ("#7c7b76", "-")}
shown = [f for f in focus if evk[f].max() > 500]
for f in shown:
    axs[1].plot(evk.index, evk[f] / 1000, color=sty[f][0], ls=sty[f][1], marker="o", ms=3.5, label=f)
zero = [f for f in focus if f not in shown]
axs[1].text(0.97, 0.80, "≈ $0 at every precision:\n" + "\n".join(zero), transform=axs[1].transAxes, ha="right", va="top", fontsize=8, color=INK2)
axs[1].axvline(20, color=INK2, lw=0.8, ls=":"); axs[1].text(21, axs[1].get_ylim()[1] * 0.32, "base-case\nprecision\n(κ = 20)", fontsize=8, color=INK2)
axs[1].set(xscale="log", xlabel="Precision of the input estimates (Beta concentration κ, log scale)", ylabel="EVPPI ($ thousands)",
           title="(b) EVPPI of input estimates vs. their precision")
axs[1].legend(fontsize=8.5, loc="upper center")
axs[1].set_xticks(kappas); axs[1].xaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%g")); axs[1].xaxis.set_minor_locator(mpl.ticker.NullLocator())
fig.tight_layout(); save(fig, "fig15_information_tornado")

# %% [markdown]
# ## 9. Multiattribute analysis, weight-space maps (3.2.7)
# The five attributes from the Excel model are grouped into three fundamental objectives (cost; student experience = channels +
# viewing; operational risk = dependability + installation disruption). Within-group weights follow the swing ratings. Every point
# of the triangle is one weighting of the three objectives; its color is the preferred alternative.

# %%
U04 = np.array([  # single-attribute scores (from Excel sheet 8_MultiAttribute); cost recomputed here
    (ref0.max() - ref0) / (ref0.max() - ref0.min()),
    (np.array([110, 110, 77, 270, 30]) - 30) / (270 - 30),
    [1.0, 1.0, 1.0, 0.8, 0.0], [1.0, 1.0, 0.7, 0.5, 0.0], [0.0, 0.5, 0.3, 1.0, 1.0]])
rate04 = np.array([100, 40, 50, 60, 30]); w04 = rate04 / rate04.sum()
groups04 = [[0], [1, 2], [3, 4]]
def group_scores(U, rate, groups):
    return np.array([(U[g] * rate[g, None]).sum(0) / rate[g].sum() for g in groups])   # 3 × alternatives
G04 = group_scores(U04, rate04, groups04)
team_w04 = np.array([rate04[g].sum() for g in groups04]) / rate04.sum()
print("Overall utility (team weights):", dict(zip(CODES, np.round(w04 @ U04, 3))))

def ternary(ax, G, codes, cols, team_w, labels, title, step=0.0025):
    ws = []
    for a in np.arange(0, 1 + 1e-9, step):
        for b in np.arange(0, 1 - a + 1e-9, step): ws.append((a, b, 1 - a - b))
    W = np.array(ws); win = (W @ G).argmax(1)
    x = W[:, 1] + 0.5 * W[:, 2]; y = (np.sqrt(3) / 2) * W[:, 2]       # vertices: cost (0,0), objective 2 (1,0), objective 3 (0.5, 0.87)
    ax.scatter(x, y, c=[cols[codes[k]] for k in win], s=1.2, marker="s", linewidths=0, rasterized=True)
    for k in np.unique(win):
        m = win == k
        if m.mean() > 0.01:
            ax.text(np.median(x[m]), np.median(y[m]), codes[k], ha="center", va="center", fontsize=10, fontweight="bold",
                    color="white" if codes[k] in ("DN", "UTP", "A6", "A7") else INK)
    ax.plot([0, 1, 0.5, 0], [0, 0, np.sqrt(3) / 2, 0], color=INK2, lw=1)
    tx, ty = team_w[1] + 0.5 * team_w[2], np.sqrt(3) / 2 * team_w[2]
    ax.plot(tx, ty, "o", mfc="white", mec=INK, ms=8, mew=1.5); ax.annotate("team weights", (tx, ty), xytext=(7, 6), textcoords="offset points", fontsize=8)
    ax.text(-0.03, -0.05, f"100% {labels[0]}", ha="left", va="top", fontsize=9); ax.text(1.03, -0.05, f"100% {labels[1]}", ha="right", va="top", fontsize=9)
    ax.text(0.5, np.sqrt(3) / 2 + 0.03, f"100% {labels[2]}", ha="center", va="bottom", fontsize=9)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, pad=22)
    share = pd.Series(np.bincount(win, minlength=len(codes)) / len(win), index=codes)
    return share
fig, ax = plt.subplots(figsize=(6.4, 5.8))
share04 = ternary(ax, G04, CODES, COL, team_w04, ["cost", "student experience", "operational risk"],
                  "2004 alternatives")
save(fig, "fig16_ternary_2004")
dirich = rng.dirichlet(np.ones(5), 200_000); share04_full = pd.Series(np.bincount((dirich @ U04).argmax(1), minlength=5) / 200_000, index=CODES)
display(pd.DataFrame({"share of 3-objective triangle": share04, "share of 5-attribute weight space (Dirichlet)": share04_full}).style.format("{:.1%}"))

# %% [markdown]
# ## 10. Today's alternatives (3.2.11)
# PV costs and scores mirror Excel sheet `9_Today`. Adoption (share of residents using an in-room service) is the dominant
# uncertainty today. We (a) map the per-bed contract (A6) against the opt-in subsidy (A9) over adoption × price, (b) compute the
# optimal size of a student survey with a Beta-Binomial pre-posterior analysis, the 2020s mirror of the 2004 pilot, and
# (c) draw the weight-space map for the six contemporary alternatives.

# %%
N_RES, T_YRS, R_DISC = 3000, 5, 0.05
AF = (1 - (1 + R_DISC) ** -T_YRS) / R_DISC
P6, PDISC, TRANS = 10.0, 0.20, 50_000
A7_UP, A7_LIC, A7_OPS = 300_000, 7.0, 40_000
LOUNGES, LOUNGE_SUB, DEVICE = 40, 82.99, 100
SUBSIDY, A9_ADMIN, A10_LIB = 27.50, 15_000, 20_000
ADOPT = np.array([0.12, 0.25, 0.50]); PADOPT = np.array([0.35, 0.40, 0.25])
def pv_today(a):
    a6 = N_RES * P6 * 12 * AF + PDISC * TRANS / (1 + R_DISC) ** (T_YRS / 2)
    return {"A0": 0.0, "A6": a6, "A7": A7_UP + (N_RES * A7_LIC * 12 + A7_OPS) * AF,
            "A8": LOUNGES * DEVICE + LOUNGES * LOUNGE_SUB * 12 * AF,
            "A9": a * N_RES * SUBSIDY * 12 * AF + A9_ADMIN * AF,
            "A10": LOUNGES * DEVICE + LOUNGES * LOUNGE_SUB * 12 * AF + A10_LIB * AF}
TCODES = ["A0", "A6", "A7", "A8", "A9", "A10"]
TCOL = dict(zip(TCODES, ["#7c7b76", "#2a78d6", "#1baf7a", "#eda100", "#eb6834", "#6250d6"]))
pv_tab = pd.DataFrame({f"a = {a:.0%}": pv_today(a) for a in ADOPT})
pv_tab["Expected PV ($)"] = pv_tab.values @ PADOPT
display(pv_tab.style.format("{:,.0f}"))
a_be = (pv_today(0)["A6"] - A9_ADMIN * AF) / (N_RES * SUBSIDY * 12 * AF)
print(f"Break-even adoption A6 vs A9: {a_be:.1%}")

aa = np.linspace(0, 0.8, 300); pp = np.linspace(5, 20, 300); AA, PP = np.meshgrid(aa, pp)
a6v = N_RES * PP * 12 * AF + PDISC * TRANS / (1 + R_DISC) ** (T_YRS / 2); a9v = AA * N_RES * SUBSIDY * 12 * AF + A9_ADMIN * AF
fig, ax = plt.subplots(figsize=(6.6, 4.3))
ax.contourf(AA, PP, (a9v < a6v).astype(int), levels=[-0.5, 0.5, 1.5], colors=[TCOL["A6"], TCOL["A9"]], alpha=0.85)
ax.text(0.62, 8, "A6 per-bed\ncontract cheaper", color="white", fontsize=9, fontweight="bold", ha="center")
ax.text(0.34, 17, "A9 opt-in\nsubsidy cheaper", color=INK, fontsize=9, fontweight="bold", ha="center")
for a, lab in zip([0.12, 0.14, 0.20, 0.50], ["UF", "W. Washington", "Houston", "early XOC"]):
    ax.axvline(a, color="white", lw=0.8, ls=":"); ax.text(a + 0.005, 19.3, lab, rotation=90, va="top", fontsize=7.5, color=INK)
ax.plot(0.267, P6, "o", mfc="white", mec=INK, ms=8); ax.annotate("base case", (0.267, P6), xytext=(6, -12), textcoords="offset points", fontsize=8)
ax.set(xlabel="Adoption (share of residents using the in-room service)", ylabel="A6 price ($ per bed per month)",
       title="Per-bed contract (A6) vs. opt-in subsidy (A9)"); ax.grid(False)
save(fig, "fig17_today_adoption_price")

# %%
# Optimal survey size: adoption a ~ Beta fitted to the three-point prior (moments); survey of n residents -> k say they would use it.
m_a = ADOPT @ PADOPT; v_a = (ADOPT ** 2) @ PADOPT - m_a ** 2
kap_a = m_a * (1 - m_a) / v_a - 1; aA, bA = m_a * kap_a, (1 - m_a) * kap_a
A6PV = pv_today(0)["A6"]; slope = N_RES * SUBSIDY * 12 * AF; icpt = A9_ADMIN * AF
def a9pv(a): return icpt + slope * a
prior_cost = min(A6PV, a9pv(m_a))
grid_a = np.linspace(0, 1, 20001); dens = stats.beta.pdf(grid_a, aA, bA); dens /= dens.sum()
evpi_survey = prior_cost - np.sum(dens * np.minimum(A6PV, a9pv(grid_a)))
nsv = np.arange(0, 801)
def evsi_survey(n):
    if n == 0: return 0.0
    k = np.arange(n + 1); pk = stats.betabinom.pmf(k, n, aA, bA); post_mean = (aA + k) / (aA + bA + n)
    return prior_cost - np.sum(pk * np.minimum(A6PV, a9pv(post_mean)))
evsi_s = np.array([evsi_survey(int(n)) for n in nsv])
S_FIX, S_PER = 2_000, 5            # team assumption: survey design + $5 incentive per response
net_s = evsi_s - np.where(nsv > 0, S_FIX + S_PER * nsv, 0); n_s = int(nsv[np.argmax(net_s)])
print(f"Adoption prior Beta({aA:.2f}, {bA:.2f}); EVPI = ${evpi_survey:,.0f}; EVSI(400) = ${evsi_s[400]:,.0f}; optimal n = {n_s}, net = ${net_s[n_s]:,.0f}")
survey_summary = {"evpi": evpi_survey, "evsi_400": evsi_s[400], "n_star": n_s, "net_star": net_s[n_s], "prior_alpha": aA, "prior_beta": bA}
n95 = int(nsv[np.argmax(net_s >= 0.95 * net_s.max())])
survey_summary["n_95pct"] = n95
print(f"A survey of only {n95} residents already captures 95% of the maximum net value.")
fig, ax = plt.subplots(figsize=(7.2, 4.0))
ax.axvspan(n95, 800, color=TCOL["A7"], alpha=0.07, lw=0)
ax.plot(nsv, evsi_s / 1000, color=TCOL["A9"], label="EVSI(n), value of surveying n residents")
ax.plot(nsv, np.where(nsv > 0, S_FIX + S_PER * nsv, 0) / 1000, color="#7c7b76", ls="--", lw=1.6, label=f"Survey cost (\\${S_FIX/1000:.0f}K + \\${S_PER}/response)")
ax.plot(nsv, net_s / 1000, color=TCOL["A7"], label="Net value")
ax.axhline(evpi_survey / 1000, color=INK2, ls=":", lw=0.8); ax.text(12, evpi_survey / 1000 + 2, f"EVPI = ${evpi_survey/1000:.0f}K", fontsize=8, color=INK2)
ax.plot(400, evsi_s[400] / 1000, "o", mfc="white", mec=INK, ms=7)
ax.annotate("400 students = size of the 2004\nBucknell survey", (400, evsi_s[400] / 1000), xytext=(-150, -70), textcoords="offset points",
            fontsize=8, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax.plot(n_s, net_s[n_s] / 1000, "o", color=TCOL["A7"], ms=7)
ax.annotate(f"optimum n* = {n_s}", (n_s, net_s[n_s] / 1000), xytext=(40, -38), textcoords="offset points", fontsize=8,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax.text(n95 + 8, 40, f"≥ 95% of the maximum\nnet value from n = {n95}", fontsize=8, color=INK2)
ax.set(xlabel="Survey size n (residents)", ylabel="$ thousands", xlim=(0, 800), ylim=(-5, 140), title="Value of the survey by number of residents")
ax.legend(fontsize=8.5, loc="lower right", bbox_to_anchor=(1, 0.08)); save(fig, "fig18_optimal_survey_size")

# %%
pv_exp = pv_tab["Expected PV ($)"].values
Ut = np.array([(pv_exp.max() - pv_exp) / (pv_exp.max() - pv_exp.min()),
               [0, 1, 1, 0.2, 0.6, 0.4], [0, 1, 0.7, 0.9, 0.9, 1.0], [0, 0.5, 1, 0, 0, 0],
               [0, 1, 1, 0.3, 0.5, 0.5], [1, 0.4, 0.6, 0.9, 0.8, 0.7]])
rate_t = np.array([100, 70, 40, 30, 50, 30]); w_t = rate_t / rate_t.sum()
groups_t = [[0], [1, 2, 4], [3, 5]]
Gt = group_scores(Ut, rate_t, groups_t); team_wt = np.array([rate_t[g].sum() for g in groups_t]) / rate_t.sum()
print("Overall utility today (team weights):", dict(zip(TCODES, np.round(w_t @ Ut, 3))))
fig, ax = plt.subplots(figsize=(6.4, 5.8))
share_t = ternary(ax, Gt, TCODES, TCOL, team_wt, ["cost", "student value", "institutional"],
                  "Present-day alternatives")
save(fig, "fig19_ternary_today")
dir_t = rng.dirichlet(np.ones(6), 200_000); share_t_full = pd.Series(np.bincount((dir_t @ Ut).argmax(1), minlength=6) / 200_000, index=TCODES)
display(pd.DataFrame({"share of 3-objective triangle": share_t, "share of 6-attribute weight space (Dirichlet)": share_t_full}).style.format("{:.1%}"))

# %% [markdown]
# ## 11. Verification against the Excel model (3.2.9)
# Every headline number is recomputed here independently and compared with the values the Excel workbook calculates.
# (Monte Carlo results are compared statistically, since the Excel run uses unseeded RAND().)

# %%
from openpyxl import load_workbook
xl = Path("Group4_Decision_Model.xlsx")
checks = [("Original EMV, " + c, f"2_Original_Tree!I{5+i}", emv_original()[i]) for i, c in enumerate(CODES)] + \
         [("Reformulated EMV, " + c, f"5_Reformulated!F{5+i}", ref0[i]) for i, c in enumerate(CODES)] + [
         ("Calibrated s (Structure B)", "1_Calibration!H10", round(sB / 0.05) * 0.05),
         ("Break-even P(success) DN, reformulated", "5_Reformulated!C15", be_exact),
         ("EVPI original model ($M)", "4_Diagnosis!E9", 0.0),
         ("EVPI reformulated ($M)", "6_VOI_Pilot!D12", evpi),
         ("EVII pilot ($M)", "6_VOI_Pilot!D25", evii(0.9, 0.2)),
         ("CE data network, R = 1 ($M)", "3_Risk_Dominance!L34", np.log(np.sum(outcomes(IDN)[0] * np.exp(outcomes(IDN)[1])))),
         ("Utility 2004, DN", "8_MultiAttribute!E28", (w04 @ U04)[IDN]),
         ("Today PV, A6 ($)", "9_Today!F33", pv_tab.loc["A6", "Expected PV ($)"]),
         ("Today PV, A9 ($)", "9_Today!F36", pv_tab.loc["A9", "Expected PV ($)"]),
         ("Break-even adoption A6 vs A9", "9_Today!B41", a_be),
         ("Utility today, A10", "9_Today!G99", (w_t @ Ut)[5])]
if xl.exists():
    wbv = load_workbook(xl, data_only=True)
    rows = []
    for lab, ref, py in checks:
        sh, cell = ref.split("!"); xv = wbv[sh][cell].value
        rows.append((lab, ref, xv, py, abs(float(xv) - float(py))))
    ver = pd.DataFrame(rows, columns=["quantity", "Excel cell", "Excel", "Python", "|difference|"])
    display(ver.style.format({"Excel": "{:,.4f}", "Python": "{:,.4f}", "|difference|": "{:.2e}"}))
    print("Maximum absolute difference:", ver["|difference|"].max())
    mcx = [(c, wbv["7_MC_Summary"][f"G{5+i}"].value, mc_ref.loc[c, "mean"], mc_ref.loc[c, "sd"]) for i, c in enumerate(CODES)]
    mcx = pd.DataFrame(mcx, columns=["alt", "Excel mean (5,000)", "Python mean (200,000)", "SD"])
    mcx["z-score of difference"] = (mcx["Excel mean (5,000)"] - mcx["Python mean (200,000)"]) / (mcx["SD"] / np.sqrt(5000))
    display(mcx.round(4))
else:
    print("Place Group4_Decision_Model.xlsx next to this notebook to run the cross-check.")

# %% [markdown]
# ## 12. Export of key results

# %%
results = {
    "calibration_s": sB, "emv_original": dict(zip(CODES, emv_original().round(4))), "emv_reformulated": dict(zip(CODES, ref0.round(4))),
    "break_even_reformulated": be_exact, "pilot": pilot_summary,
    "mc": {"P_DN_optimal_original": float(mc_orig.loc["DN", "P(optimal)"]), "P_DN_optimal_reformulated": float(p_opt),
           "regression_R2": float(r2), "top_SRC": sr_df.SRC.head(5).round(3).to_dict()},
    "evpi_all_events": evpi_all, "evpi_events": ev_df["EVPI ($)"].round(0).to_dict(), "evppi_inputs_base": evppi_df.iloc[:, 0].to_dict(), "evppi_vs_kappa": {str(k): v for k, v in evk.round(0).to_dict(orient="index").items()},
    "mau_2004_share_triangle": share04.round(4).to_dict(), "mau_2004_share_dirichlet": share04_full.round(4).to_dict(),
    "today": {"pv_expected": pv_tab["Expected PV ($)"].round(0).to_dict(), "break_even_adoption": a_be, "survey": survey_summary,
              "share_triangle": share_t.round(4).to_dict(), "share_dirichlet": share_t_full.round(4).to_dict()},
}
Path("results.json").write_text(json.dumps(results, indent=2, default=float))
print(json.dumps(results, indent=2, default=float)[:3000])
