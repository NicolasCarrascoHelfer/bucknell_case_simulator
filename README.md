# SIE 522 · Group 4 · Source code

Decision analysis of Willoughby & Zappe (2017), *Using decision analysis to explore cable television delivery*.
Nicolás Carrasco Helfer · Sebastián Rebaza Rueda.

Everything here uses free tools: Python 3.10+, Node.js 18+ (only for the simulator tests) and any spreadsheet program.

## Folders

| Folder | What it is | How to run it |
|---|---|---|
| `python/` | Full analysis: calibration, decision trees, risk profiles and utility, value of information (Bayes, pre-posterior pilot sizing), Monte Carlo with correlation, multiattribute utility, present-day alternatives and the cost-only tree with switching | `pip install -r requirements.txt`, then `jupyter nbconvert --to notebook --execute Group4_Analysis.ipynb` (or `python analysis.py`). Figures are written to `figures/`. |
| `python/tree_today.py` | Present-day decision tree on cost alone, with the option to switch once adoption is known. Checks every value against the Excel sheet `10_Tree_Today` and draws the tree | `python tree_today.py` |
| `python/check_pilot_curve.py` | Independent check of the pilot-size curve: exact Beta-Binomial calculation vs 4 million simulated pilots | `python check_pilot_curve.py` |
| `python/tonb.py` | Converts `analysis.py` (cells marked `# %%`) into the notebook | `python tonb.py` |
| `excel/build_workbook.py` | Generates `Group4_Decision_Model.xlsx` with live formulas (no add-ins, no macros) | `pip install openpyxl`, then `python build_workbook.py` |
| `simulator/` | Interactive browser simulator (HTML, CSS, JavaScript; no dependencies) | Open `index.html` or `dist/bucknell-simulator.html`. `npm test` checks the model; `npm run build` rebuilds the single-file version. |

## Consistency checks

- The Python notebook recomputes the headline results of the Excel workbook (section 11); the largest difference is about 1e-9.
- `tree_today.py` matches the Excel tree to within 1e-8 dollars.
- The simulator tests check its base-case results against the workbook.
- All random draws use seed 522, so results reproduce exactly.
