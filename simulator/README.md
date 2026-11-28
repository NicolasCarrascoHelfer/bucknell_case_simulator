# Bucknell Cable TV Decision Simulator

Interactive companion to the SIE 522 term project (Group 4) on Willoughby & Zappe (2017),
*Using decision analysis to explore cable television delivery*, Journal of Modelling in Management 12(2), 291–302.

Two views:

- **The 2004 decision** — switch between the paper's model and the reformulated model (a failed installation is followed by a
  fallback installation), move the inputs, and watch the recommendation, break-even probability, EVPI, EVII of the pilot and a
  live two-way strategy region update.
- **The decision today** — contemporary alternatives (A0, A6–A10): present value of cost, break-even adoption between a per-bed
  contract and an opt-in subsidy, multiattribute utility, and a clickable weight-space (ternary) map.

No build step, no dependencies, no server code. Base-case results match the group's Excel workbook and Python notebook
(`npm test` checks them).

## Run it

| Option | How |
|---|---|
| Open locally | Double-click `index.html`, or `dist/bucknell-simulator.html` (single file, works offline) |
| Local server | `python3 -m http.server 8000` in this folder, then open http://localhost:8000 |

## Publish it (free, your own URL)

| Host | Steps |
|---|---|
| **GitHub Pages** | Create a repository, upload this folder's contents, then *Settings → Pages → Deploy from a branch → main / root*. URL: `https://<user>.github.io/<repo>/` |
| **Netlify Drop** | Drag this folder onto https://app.netlify.com/drop. You get a URL in seconds; sign in to keep it. |
| **Render** | *New → Static Site*, connect the repository, leave the build command empty, publish directory `.` |
| **Vercel** | *Add New → Project*, import the repository, framework preset *Other*, no build command |

## Project layout

```
index.html                 page markup
assets/styles.css          design tokens (light and dark themes) and layout
assets/model.js            the decision model: pure functions, shared by the browser and the tests
assets/app.js              user interface, charts (canvas), PNG export
tests/model.test.js        checks the model against the Excel / Python results   (npm test)
scripts/build-standalone.js  builds dist/bucknell-simulator.html                (npm run build)
```

## Model summary

- Paper's model: failure costs $2.5M ($3.5M Web TV); success costs s·C (+ $2.0M if obsolete); s = $1.2M per scaled unit,
  calibrated so the model reproduces the paper's Table 3.
- Reformulated model: a failed installation is written off and followed by the cheapest proven technology (original-model
  expected cost) plus an optional extra penalty.
- Today: costs as present value over the horizon; utilities from swing-weighted scores grouped into cost, student value and
  institutional objectives. Prices from campus contract reports and 2026 list prices; remaining figures are team assumptions
  documented in the Excel model (sheet `9_Today`).
