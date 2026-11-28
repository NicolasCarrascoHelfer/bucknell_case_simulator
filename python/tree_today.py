"""Cost-only decision tree for today's alternatives (A6-A10) with the option to switch once adoption is known.
Recomputes every path independently of Excel, checks it against 10_Tree_Today, and draws the tree."""
import sys
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import os
import openpyxl
HERE = os.path.dirname(os.path.abspath(__file__))

# 9_Today inputs
N, T, r = 3000, 5, 0.05
pA6, pTr, cTr = 10, 0.20, 50_000
hA7, lA7, oA7 = 300_000, 7, 40_000
nL, sL, dL = 40, 82.99, 100
subA9, admA9, libA10 = 27.5, 15_000, 20_000
ADOPT = {"Low": 0.12, "Mid": 0.25, "High": 0.50}
PROB = {"Low": 0.35, "Mid": 0.40, "High": 0.25}
# switching assumptions (team)
t0, fee_months, setupA6 = 1, 3, 25_000

AF = sum(1 / (1 + r) ** t for t in range(1, T + 1))
AF1 = sum(1 / (1 + r) ** t for t in range(1, t0 + 1)); AFr = AF - AF1; DF = 1 / (1 + r) ** t0
yA6, trA6 = N * pA6 * 12, pTr * cTr / (1 + r) ** (T / 2)
yA7, yA8 = N * lA7 * 12 + oA7, nL * sL * 12
yA9 = {k: a * N * subA9 * 12 + admA9 for k, a in ADOPT.items()}
A8rest = nL * dL * DF + yA8 * AFr
full = {"A6": yA6 * AF + trA6, "A7": hA7 + yA7 * AF, "A8": nL * dL + yA8 * AF, "A10": nL * dL + (yA8 + libA10) * AF}
fA9 = {k: yA9[k] * AF for k in ADOPT}
fee = fee_months * yA6 / 12 * DF

tree = {  # alternative -> outcome -> {action: PV cost}
 "A6": {"Low": {"Keep A6": full["A6"], "Switch to A9": yA6 * AF1 + fee + yA9["Low"] * AFr, "Switch to A8": yA6 * AF1 + fee + A8rest},
        "Mid": {"Keep A6": full["A6"], "Switch to A9": yA6 * AF1 + fee + yA9["Mid"] * AFr},
        "High": {"Keep A6": full["A6"]}},
 "A7": {"Low": {"Keep A7": full["A7"], "Switch to A8": hA7 + yA7 * AF1 + A8rest}, "Mid": {"Keep A7": full["A7"]}, "High": {"Keep A7": full["A7"]}},
 "A8": {"": {"": full["A8"]}},
 "A9": {"Low": {"Keep A9": fA9["Low"], "Switch to A8": yA9["Low"] * AF1 + A8rest}, "Mid": {"Keep A9": fA9["Mid"]},
        "High": {"Keep A9": fA9["High"], "Switch to A6": yA9["High"] * AF1 + setupA6 * DF + yA6 * AFr + trA6}},
 "A10": {"": {"": full["A10"]}},
}
EV = {a: sum((PROB[o] if o else 1) * min(acts.values()) for o, acts in outs.items()) for a, outs in tree.items()}
NOFLEX = {a: sum((PROB[o] if o else 1) * list(acts.values())[0] for o, acts in outs.items()) for a, outs in tree.items()}
for a in tree: print(f"{a:4s} no switch {NOFLEX[a]:>12,.0f}  with switch {EV[a]:>12,.0f}  flexibility {NOFLEX[a]-EV[a]:>10,.0f}")

ws = openpyxl.load_workbook(os.path.join(HERE, "Group4_Decision_Model.xlsx"), data_only=True)["10_Tree_Today"]
xl = {ws[f"A{r}"].value.split()[0]: ws[f"C{r}"].value for r in range(45, 50)}
diff = max(abs(xl[a] - EV[a]) for a in tree); print(f"max |Excel - Python| = {diff:.2e}")
assert diff < 1e-6

# ---------- figure ----------
INK, INK2, HI, GR = "#1F2933", "#5F6B7A", "#2a78d6", "#9a9994"
NAME = {"A6": "A6 Managed streaming, per bed", "A7": "A7 Campus IPTV", "A8": "A8 Lounges only", "A9": "A9 Opt-in subsidy, per user", "A10": "A10 Lounges + library"}
SC = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
fig, ax = plt.subplots(figsize=(10, 8.6)); plt.rcParams["font.family"] = "DejaVu Sans"
X0, X1, X2, X3 = 0, 2.6, 4.4, 6.1
y = 0; ypos = {}
best = min(EV, key=EV.get)
for a, outs in tree.items():
    ys_o = []
    for o, acts in outs.items():
        ys_a = []
        for act in acts: ys_a.append(-y); y += 1
        ypos[(a, o)] = (sum(ys_a) / len(ys_a), ys_a); ys_o.append(sum(ys_a) / len(ys_a))
    ypos[a] = sum(ys_o) / len(ys_o); y += 0.45
yr = sum(ypos[a] for a in tree) / len(tree)

def seg(xs, ys, xe, ye, hi):
    xm = xs + 0.15 * (xe - xs)
    ax.plot([xs, xm, xe], [ys, ye, ye], color=HI if hi else GR, lw=2.2 if hi else 1.0, zorder=1, solid_capstyle="butt")
for a, outs in tree.items():
    ya, hia = ypos[a], a == best
    seg(X0, yr, X1, ya, hia)
    ax.text((X0 + X1) / 2 + 0.2, ya + 0.12, NAME[a], ha="center", va="bottom", fontsize=8.6*SC, color=INK, fontweight="bold" if hia else "normal")
    ax.text((X0 + X1) / 2 + 0.2, ya - 0.12, f"E = ${EV[a]/1e6:.3f}M", ha="center", va="top", fontsize=8*SC, color=HI if hia else INK2)
    single = list(outs) == [""]
    for o, acts in outs.items():
        yo, ys_a = ypos[(a, o)]
        if single:
            ax.scatter(X1, ya, marker="<", s=60, c=INK, zorder=3)
            ax.text(X1 + 0.12, ya, f"${full[a]/1e6:.3f}M", va="center", fontsize=8.6*SC); continue
        seg(X1, ya, X2, yo, False)
        ax.text((X1 + X2) / 2 + 0.1, yo + 0.1, f"{o} ({PROB[o]:.0%})", ha="center", va="bottom", fontsize=8*SC, color=INK)
        m = min(acts.values())
        for act, yy in zip(acts, ys_a):
            v = acts[act]; ch = v == m and len(acts) > 1
            if len(acts) > 1:
                seg(X2, yo, X3, yy, ch)
                ax.text((X2 + X3) / 2 + 0.1, yy + 0.1, act, ha="center", va="bottom", fontsize=7.8*SC, color=INK, fontweight="bold" if ch else "normal")
                xe = X3
            else:
                xe = X2
            ax.scatter(xe, yy, marker="<", s=50, c=INK, zorder=3)
            ax.text(xe + 0.12, yy, f"${v/1e6:.3f}M", va="center", fontsize=8.3*SC, color=INK, fontweight="bold" if ch else "normal")
        if len(acts) > 1: ax.scatter(X2, yo, marker="s", s=110, c="#cde2fb", edgecolors=INK, linewidths=0.8, zorder=3)
    if not single: ax.scatter(X1, ya, marker="o", s=100, c="#f3f2ee", edgecolors=INK, linewidths=0.8, zorder=3)
ax.scatter(X0, yr, marker="s", s=150, c="#cde2fb", edgecolors=INK, linewidths=1, zorder=3)
ax.set_xlim(-0.3, X3 + 1.3); ax.set_ylim(-y + 0.2, 0.9); ax.axis("off")
plt.tight_layout()
OUT = [os.path.join(HERE, "figures", "fig21_tree_today.png" if SC == 1.0 else "fig21_tree_today_large.png")]
for p in OUT:
    fig.savefig(p, dpi=250, bbox_inches="tight", facecolor="white")
print("figure saved")
