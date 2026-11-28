/*
 * Decision model for the Bucknell cable-TV decision (Willoughby & Zappe, 2017).
 * Pure functions, no DOM. Loaded by the browser as window.DecisionModel and by Node via require().
 * Base-case results reproduce Group4_Decision_Model.xlsx and the Python notebook.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.DecisionModel = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // ---------------- 2004 decision ----------------
  const CODES = ["REP", "HYB", "UTP", "DN", "WEB"];
  const NAMES = { REP: "Replace cable plant", HYB: "Fiber + coax hybrid", UTP: "UTP cable", DN: "Data network", WEB: "Web TV" };
  const BASE = Object.freeze({
    C: [1.84, 1.50, 1.00, 0.38, 0.10],   // scaled installation cost (paper, Table 1)
    Ps: [0.97, 0.98, 0.90, 0.60, 0.10],  // P(successful installation) (Table 2)
    Po: [0.98, 0.98, 0.80, 0.20, 0.40],  // P(obsolescence | success) (Table 2)
    F: [2.5, 2.5, 2.5, 2.5, 3.5],        // failure cost, $M
  });
  const MATURE = [true, true, true, false, false];
  const S = 1.2;          // $M per scaled cost unit (calibrated: reproduces Table 3)
  const IDN = 3;          // index of the data network

  /** Build a parameter set from slider values. */
  function params2004(v) {
    const C = BASE.C.slice(), Ps = BASE.Ps.slice(), Po = BASE.Po.slice(), F = BASE.F.slice();
    C[IDN] = BASE.C[IDN] * (v.cDN ?? 1);
    Ps[IDN] = v.psDN ?? BASE.Ps[IDN];
    Po[IDN] = v.poDN ?? BASE.Po[IDN];
    Ps[4] = v.psWEB ?? BASE.Ps[4];
    Po[2] = v.poUTP ?? BASE.Po[2];
    return { C, Ps, Po, F, O: v.obs ?? 2.0, pen: v.pen ?? 0 };
  }

  /** Expected cost ($M) of each alternative. model: "paper" | "reformulated". */
  function expectedCosts(p, model) {
    const orig = p.C.map((c, i) => p.Ps[i] * (S * c + p.Po[i] * p.O) + (1 - p.Ps[i]) * p.F[i]);
    if (model === "paper") return { e: orig, orig };
    const e = p.C.map((c, i) => {
      let fb = Infinity;
      for (let j = 0; j < 5; j++) if (MATURE[j] && j !== i) fb = Math.min(fb, orig[j]);
      return p.Ps[i] * (S * c + p.Po[i] * p.O) + (1 - p.Ps[i]) * (S * c + p.pen + fb);
    });
    return { e, orig };
  }

  const argmin = (a) => a.reduce((bi, v, i) => (v < a[bi] ? i : bi), 0);
  const argmax = (a) => a.reduce((bi, v, i) => (v > a[bi] ? i : bi), 0);

  /** Full analysis: ranking, data-network branch, break-even, EVPI and EVII of the pilot. */
  function analyze2004(p, model, pilot) {
    const r = expectedCosts(p, model);
    const best = argmin(r.e);
    const succ = S * p.C[IDN] + p.Po[IDN] * p.O;
    let fail = p.F[IDN];
    if (model !== "paper") {
      let fb = Infinity;
      for (let j = 0; j < 5; j++) if (MATURE[j]) fb = Math.min(fb, r.orig[j]);
      fail = S * p.C[IDN] + p.pen + fb;
    }
    let B = Infinity, Bi = -1;
    r.e.forEach((v, i) => { if (i !== IDN && v < B) { B = v; Bi = i; } });
    const be = (fail - B) / (fail - succ);
    const E0 = Math.min.apply(null, r.e), pS = p.Ps[IDN];
    const evpi = Math.max(0, E0 - (pS * Math.min(succ, B) + (1 - pS) * Math.min(fail, B)));
    const a = pilot?.okIfSuccess ?? 0.9, b = pilot?.okIfFailure ?? 0.2;
    const ok = Math.min(a * pS * succ + b * (1 - pS) * fail, (a * pS + b * (1 - pS)) * B);
    const nok = Math.min((1 - a) * pS * succ + (1 - b) * (1 - pS) * fail, ((1 - a) * pS + (1 - b) * (1 - pS)) * B);
    const evii = Math.max(0, E0 - ok - nok);
    return {
      e: r.e, orig: r.orig, best, bestCost: r.e[best], succ, fail, rivalCost: B, rival: Bi,
      breakEven: !isFinite(be) || be < 0 ? null : be > 1 ? Infinity : be,
      evpi, evii,
    };
  }

  // ---------------- Today's decision ----------------
  const T_CODES = ["A0", "A6", "A7", "A8", "A9", "A10"];
  const T_NAMES = { A0: "A0 No university TV", A6: "A6 Managed streaming", A7: "A7 Campus IPTV", A8: "A8 Lounges + BYOD", A9: "A9 Opt-in subsidy", A10: "A10 Lounges + library" };
  const SCORES = {   // single-attribute scores 0–1 (Excel sheet 9_Today)
    access: [0, 1, 1, 0.2, 0.6, 0.4], breadth: [0, 1, 0.7, 0.9, 0.9, 1.0], equity: [0, 1, 1, 0.3, 0.5, 0.5],
    campus: [0, 0.5, 1, 0, 0, 0], robust: [1, 0.4, 0.6, 0.9, 0.8, 0.7],
  };
  const RATES = { access: 70, breadth: 40, equity: 50, campus: 30, robust: 30 };   // swing ratings
  const TODAY_FIXED = { pDiscontinue: 0.20, transition: 50000, a7Upfront: 300000, a7License: 7.0, a7Ops: 40000,
    lounges: 40, loungeSub: 82.99, device: 100, a9Admin: 15000, a10Library: 20000 };

  function presentValues(q) {
    const f = TODAY_FIXED;
    const AF = (1 - Math.pow(1 + q.rate, -q.horizon)) / q.rate;
    const a8 = f.lounges * f.device + f.lounges * f.loungeSub * 12 * AF;
    const pv = [
      0,
      q.residents * q.priceA6 * 12 * AF + f.pDiscontinue * f.transition / Math.pow(1 + q.rate, q.horizon / 2),
      f.a7Upfront + (q.residents * f.a7License * 12 + f.a7Ops) * AF,
      a8,
      q.adoption * q.residents * q.subsidyA9 * 12 * AF + f.a9Admin * AF,
      a8 + f.a10Library * AF,
    ];
    return { AF, pv };
  }

  function groupScores(pv) {
    const mx = Math.max.apply(null, pv), mn = Math.min.apply(null, pv);
    const cost = pv.map((x) => (mx - x) / (mx - mn || 1));
    const R = RATES, Sx = SCORES;
    const student = T_CODES.map((_, i) => (Sx.access[i] * R.access + Sx.breadth[i] * R.breadth + Sx.equity[i] * R.equity) / (R.access + R.breadth + R.equity));
    const inst = T_CODES.map((_, i) => (Sx.campus[i] * R.campus + Sx.robust[i] * R.robust) / (R.campus + R.robust));
    return { cost, student, inst };
  }

  function normalizeWeights(w) {
    const t = (w.cost + w.student + w.inst) || 1;
    return [w.cost / t, w.student / t, w.inst / t];
  }

  function analyzeToday(q, weights) {
    const { AF, pv } = presentValues(q);
    const g = groupScores(pv);
    const w = normalizeWeights(weights);
    const U = T_CODES.map((_, i) => w[0] * g.cost[i] + w[1] * g.student[i] + w[2] * g.inst[i]);
    const best = argmax(U);
    const sorted = U.slice().sort((x, y) => y - x);
    const users = q.adoption * q.residents;
    return {
      AF, pv, U, w, groups: g, best, margin: sorted[0] - sorted[1],
      inRoom: pv[4] < pv[1] ? 4 : 1, inRoomSaving: Math.abs(pv[1] - pv[4]),
      breakEvenAdoption: (pv[1] - TODAY_FIXED.a9Admin * AF) / (q.residents * q.subsidyA9 * 12 * AF),
      costPerUserYear: users > 0 ? pv[1] / (users * q.horizon) : null, users,
    };
  }

  return {
    CODES, NAMES, BASE, MATURE, S, IDN, T_CODES, T_NAMES, SCORES, RATES, TODAY_FIXED,
    params2004, expectedCosts, analyze2004, presentValues, groupScores, normalizeWeights, analyzeToday, argmin, argmax,
  };
});
