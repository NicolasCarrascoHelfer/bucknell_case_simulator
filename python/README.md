# Bucknell Cable TV Decision — Python analysis (SIE 522, Group 4)

Extended decision analysis of Willoughby & Zappe (2017), complementing `Group4_Decision_Model.xlsx`.

## Files
| File | Content |
|---|---|
| `Group4_Analysis.ipynb` | Executed notebook (sections 1–12, mapped to report sections 3.2.1–3.2.11) |
| `analysis.py` | Plain-script version of the notebook (cells marked with `# %%`) |
| `figures/` | Output folder: the notebook writes its figures here, numbered in report order |
| `tree_today.py` | Present-day cost-only decision tree with the option to switch; checks against the Excel sheet `10_Tree_Today` and draws figure 21 |
| `check_pilot_curve.py` | Independent check of the pilot-size curve (exact calculation vs simulation) |
| `tonb.py` | Builds the notebook from `analysis.py` |
| `results.json` | Key numerical results used in the report |
| `Group4_Decision_Model.xlsx` | Excel model; section 11 cross-checks every headline number against it |

## Reproduce
```bash
pip install -r requirements.txt      # Graphviz system package also needed only for the influence diagrams
jupyter nbconvert --to notebook --execute Group4_Analysis.ipynb
```
All random draws use seed 522, so results reproduce exactly.

## Figures
| # | Figure | Report section |
|---|---|---|
| 01 | Calibration of the payoff structure | 3.2.1 |
| 02–03 | Original and reformulated decision trees | 3.2.1, 3.2.4 |
| 04 | Influence diagrams (original, reformulated, with pilot) | 3.2.1, 3.2.4, 3.2.5 |
| 05–06 | Risk profiles; certainty equivalents vs risk tolerance | 3.2.2 |
| 07 | Diagnosis: original vs reformulated model | 3.2.3–3.2.4 |
| 08–09 | Strategy regions (paper's three under both models; P(success) × penalty) | 3.2.4, 3.2.6c |
| 10–11 | Pilot value vs reliability; optimal pilot size | 3.2.5 |
| 12–14 | Monte Carlo convergence, correlated inputs, simulation tornado | 3.2.6b |
| 15 | Information tornado (EVPI of events, EVPPI vs precision) | 3.2.8 |
| 16 | Weight-space map, 2004 alternatives | 3.2.7 |
| 17–19 | Today: adoption × price, optimal survey size, weight-space map | 3.2.11 |
