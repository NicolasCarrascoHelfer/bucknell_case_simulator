// Run: node tests/model.test.js
// Checks the browser model against the values computed by the Excel workbook and the Python notebook.
const assert = require("assert");
const M = require("../assets/model.js");
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: got ${a}, expected ${b}`);
let n = 0; const t = (name, fn) => { fn(); n++; console.log("ok -", name); };

const p = M.params2004({});
t("paper model reproduces Table 3 ranking (scaled EMVs)", () => {
  const e = M.expectedCosts(p, "paper").e; const dn = e[M.IDN];
  [2.71, 2.47, 1.83, 1.00, 2.14].forEach((v, i) => near(e[i] / dn, v, 0.011, `scaled EMV ${M.CODES[i]}`));
});
t("paper model expected costs ($M)", () => {
  const e = M.expectedCosts(p, "paper").e;
  [4.118, 3.7348, 2.770, 1.5136, 3.242].forEach((v, i) => near(e[i], v, 1e-3, M.CODES[i]));
});
t("paper model: no break-even and zero EVPI", () => {
  const a = M.analyze2004(p, "paper");
  assert.strictEqual(a.breakEven, null); near(a.evpi, 0, 1e-12, "EVPI"); near(a.evii, 0, 1e-12, "EVII");
});
t("reformulated model expected costs ($M)", () => {
  const e = M.expectedCosts(p, "reformulated").e;
  [4.1923, 3.7762, 3.0135, 1.8040, 2.6930].forEach((v, i) => near(e[i], v, 1e-3, M.CODES[i]));
});
t("reformulated model: break-even, EVPI, EVII (Excel 5_Reformulated / 6_VOI_Pilot)", () => {
  const a = M.analyze2004(p, "reformulated", { okIfSuccess: 0.9, okIfFailure: 0.2 });
  assert.strictEqual(M.CODES[a.best], "DN"); assert.strictEqual(M.CODES[a.rival], "WEB");
  near(a.breakEven, 0.224895, 1e-5, "break-even"); near(a.evpi, 0.2132, 1e-6, "EVPI"); near(a.evii, 0.06034, 1e-6, "EVII");
});
const q = { adoption: 0.267, residents: 3000, priceA6: 10, subsidyA9: 27.5, horizon: 5, rate: 0.05 };
const w = { cost: 31.25, student: 50, inst: 18.75 };
t("today: present values (Excel 9_Today F32:F37)", () => {
  const r = M.analyzeToday(q, w);
  [0, 1567463.30, 1564207.19, 176465.57, 1209352.72, 263055.10].forEach((v, i) => near(r.pv[i], v, 0.5, M.T_CODES[i]));
});
t("today: utilities and preferred option (Excel 9_Today B99:G100)", () => {
  const r = M.analyzeToday(q, w);
  [0.406, 0.584, 0.613, 0.565, 0.468, 0.616].forEach((v, i) => near(r.U[i], v, 6e-4, M.T_CODES[i]));
  assert.strictEqual(M.T_CODES[r.best], "A10");
});
t("today: break-even adoption A6 vs A9 (Excel 9_Today B41)", () => {
  near(M.analyzeToday(q, w).breakEvenAdoption, 0.350550, 1e-5, "break-even adoption");
});
console.log(`\n${n} tests passed`);
