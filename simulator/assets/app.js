/* User interface for the simulator. Depends on window.DecisionModel (assets/model.js). */
(function () {
  "use strict";
  const M = window.DecisionModel;
  const $ = (id) => document.getElementById(id);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const fmtM = (x) => "$" + x.toFixed(2) + "M";
  const fmtK = (x) => (x >= 1e6 ? "$" + (x / 1e6).toFixed(2) + "M" : "$" + Math.round(x / 1000).toLocaleString("en-US") + "K");
  const fmtUSD = (x) => "$" + Math.round(x).toLocaleString("en-US");
  const swatch = (code) => '<i class="sw" style="background:var(--c-' + code + ')"></i>';
  let model = "reformulated";

  function bars(el, items, max, fmt, bestIdx, higherBetter) {
    el.innerHTML = "";
    items.forEach((it, i) => {
      const row = document.createElement("div"); row.className = "bar-row";
      const nm = document.createElement("div"); nm.className = "name";
      nm.innerHTML = i === bestIdx ? "<b>" + it.name + "</b>" : it.name;
      const tr = document.createElement("div"); tr.className = "track";
      const w = Math.max(0, Math.min(1, it.v / max)) * 100;
      const f = document.createElement("div"); f.className = "fill";
      f.style.width = "calc(" + w + "% * 0.78)"; f.style.background = "var(--c-" + it.code + ")";
      const v = document.createElement("div"); v.className = "val"; v.style.left = "calc(" + w + "% * 0.78 + 6px)";
      v.innerHTML = fmt(it.v) + (i === bestIdx ? '<span class="best-tag">' + (higherBetter ? "highest" : "lowest") + "</span>" : "");
      tr.append(f, v); row.append(nm, tr); el.appendChild(row);
    });
  }

  // ================= 2004 =================
  const IN04 = ["psDN", "poDN", "cDN", "psWEB", "poUTP", "obs", "pen", "pa", "pb"];
  const DEF04 = { psDN: 0.60, poDN: 0.20, cDN: 1, psWEB: 0.10, poUTP: 0.80, obs: 2, pen: 0, pa: 0.90, pb: 0.20 };
  const FMT04 = { psDN: (v) => v.toFixed(2), poDN: (v) => v.toFixed(2), cDN: (v) => v.toFixed(2) + "×", psWEB: (v) => v.toFixed(2),
    poUTP: (v) => v.toFixed(2), obs: (v) => "$" + v.toFixed(2) + "M", pen: (v) => "$" + v.toFixed(2) + "M", pa: (v) => v.toFixed(2), pb: (v) => v.toFixed(2) };
  const read04 = () => Object.fromEntries(IN04.map((k) => [k, +$(k).value]));

  function render2004() {
    const v = read04();
    IN04.forEach((k) => { $("o-" + k).textContent = FMT04[k](v[k]); });
    $("m-paper").setAttribute("aria-pressed", model === "paper"); $("m-ref").setAttribute("aria-pressed", model !== "paper");
    $("pen-ctl").style.opacity = model === "paper" ? 0.45 : 1; $("pen").disabled = model === "paper";
    $("model-hint").textContent = model === "paper"
      ? "A failed installation ends the tree with a fixed failure cost."
      : "A failed installation is written off and followed by the best proven technology.";
    const p = M.params2004(v);
    const a = M.analyze2004(p, model, { okIfSuccess: v.pa, okIfFailure: v.pb });
    const best = M.CODES[a.best];
    $("k-best").innerHTML = swatch(best) + M.NAMES[best];
    $("k-bestv").textContent = "Expected cost " + fmtM(a.bestCost);
    if (a.breakEven === null) { $("k-be").textContent = "None"; $("k-bed").textContent = "Data network wins at every P(success)"; }
    else if (a.breakEven === Infinity) { $("k-be").textContent = "> 1"; $("k-bed").textContent = "Data network never wins"; }
    else { $("k-be").textContent = a.breakEven.toFixed(2); $("k-bed").textContent = "Below this, " + M.NAMES[M.CODES[a.rival]] + " is preferred"; }
    $("k-evpi").textContent = fmtK(a.evpi * 1e6); $("k-evii").textContent = fmtK(a.evii * 1e6);
    $("k-eviid").textContent = a.evii < 1e-9 ? "The pilot cannot change the decision" : "Most you should pay for this pilot";
    bars($("bars-2004"), M.CODES.map((c, i) => ({ code: c, name: M.NAMES[c], v: a.e[i] })), 5, fmtM, a.best, false);
    $("dn-branch").innerHTML = [["Cost if it succeeds", a.succ], ["Cost if it fails", a.fail], ["Best rival: " + M.NAMES[M.CODES[a.rival]], a.rivalCost]]
      .map((x) => '<div class="bar-row"><div class="name">' + x[0] + '</div><div class="mono">' + fmtM(x[1]) + "</div></div>").join("") +
      '<p class="hint" style="margin-top:4px">' + (a.fail < a.rivalCost
        ? "Even a failed installation is cheaper than the best rival, so P(success) cannot change the decision."
        : "A failure costs more than the best rival, so P(success) can change the decision.") + "</p>";
    drawRegion(p);
  }

  const regionCanvas = $("region"); let regionMeta = null;
  function regionPoint(p0, yk, x, y) {
    const p = { C: p0.C.slice(), Ps: p0.Ps.slice(), Po: p0.Po.slice(), F: p0.F, O: p0.O, pen: p0.pen };
    p.Ps[M.IDN] = x;
    if (yk === "pen") p.pen = y; else if (yk === "psWEB") p.Ps[4] = y; else p.C[M.IDN] = M.BASE.C[M.IDN] * y;
    return M.expectedCosts(p, model).e;
  }
  function drawRegion(p0) {
    const cv = regionCanvas, ctx = cv.getContext("2d"), dpr = window.devicePixelRatio || 1, W = 560, H = 420;
    if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = H * dpr; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const m = { l: 62, r: 14, t: 10, b: 52 }, pw = W - m.l - m.r, ph = H - m.t - m.b;
    const yk = $("region-y").value;
    const yr = yk === "pen" ? [0, 3] : yk === "psWEB" ? [0, 1] : [0.1, 6];
    const ylab = yk === "pen" ? "Extra penalty after a failure ($M)" : yk === "psWEB" ? "Web TV P(successful installation)" : "Data network installation cost (× paper)";
    const cols = M.CODES.map((c) => css("--c-" + c)), N = 112, cw = pw / N, chh = ph / N;
    for (let ix = 0; ix < N; ix++) for (let iy = 0; iy < N; iy++) {
      const e = regionPoint(p0, yk, (ix + 0.5) / N, yr[0] + (iy + 0.5) / N * (yr[1] - yr[0]));
      ctx.fillStyle = cols[M.argmin(e)];
      ctx.fillRect(m.l + ix * cw, m.t + ph - (iy + 1) * chh, cw + 0.6, chh + 0.6);
    }
    ctx.strokeStyle = css("--line"); ctx.lineWidth = 1; ctx.strokeRect(m.l + 0.5, m.t + 0.5, pw, ph);
    ctx.fillStyle = css("--ink-2"); ctx.font = "15px " + css("--font-mono");
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    for (let k = 0; k <= 5; k++) ctx.fillText((k / 5).toFixed(1), m.l + k / 5 * pw, m.t + ph + 6);
    ctx.textAlign = "right"; ctx.textBaseline = "middle";
    for (let k = 0; k <= 5; k++) ctx.fillText((yr[0] + k / 5 * (yr[1] - yr[0])).toFixed(1), m.l - 6, m.t + ph - k / 5 * ph);
    ctx.font = "16px " + css("--font-body"); ctx.textAlign = "center"; ctx.textBaseline = "alphabetic";
    ctx.fillText("Data network P(successful installation)", m.l + pw / 2, H - 6);
    ctx.save(); ctx.translate(16, m.t + ph / 2); ctx.rotate(-Math.PI / 2); ctx.fillText(ylab, 0, 0); ctx.restore();
    const cy = yk === "pen" ? p0.pen : yk === "psWEB" ? p0.Ps[4] : p0.C[M.IDN] / M.BASE.C[M.IDN];
    const px = m.l + p0.Ps[M.IDN] * pw, py = m.t + ph - (cy - yr[0]) / (yr[1] - yr[0]) * ph;
    ctx.beginPath(); ctx.arc(px, py, 7, 0, 2 * Math.PI); ctx.fillStyle = "#ffffff"; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = "#0e1116"; ctx.stroke();
    regionMeta = { m, pw, ph, yr, yk, p0, W };
    $("legend-2004").innerHTML = M.CODES.map((c) => "<span>" + swatch(c) + M.NAMES[c] + "</span>").join("");
  }
  regionCanvas.addEventListener("mousemove", (ev) => {
    if (!regionMeta) return;
    const R = regionMeta, rc = regionCanvas.getBoundingClientRect(), s = R.W / rc.width, tip = $("tip-region");
    const fx = ((ev.clientX - rc.left) * s - R.m.l) / R.pw, fy = 1 - ((ev.clientY - rc.top) * s - R.m.t) / R.ph;
    if (fx < 0 || fx > 1 || fy < 0 || fy > 1) { tip.style.opacity = 0; return; }
    const yv = R.yr[0] + fy * (R.yr[1] - R.yr[0]), e = regionPoint(R.p0, R.yk, fx, yv), bi = M.argmin(e);
    tip.textContent = M.NAMES[M.CODES[bi]] + " · " + fmtM(e[bi]) + "  (P = " + fx.toFixed(2) + ", y = " + yv.toFixed(2) + ")";
    tip.style.left = ev.clientX - rc.left + "px"; tip.style.top = ev.clientY - rc.top + "px"; tip.style.opacity = 1;
  });
  regionCanvas.addEventListener("mouseleave", () => { $("tip-region").style.opacity = 0; });

  // ================= Today =================
  const INT = ["adopt", "nres", "p6", "sub", "horizon", "rate", "wc", "ws", "wi"];
  const DEFT = { adopt: 0.267, nres: 3000, p6: 10, sub: 27.5, horizon: 5, rate: 0.05, wc: 31.25, ws: 50, wi: 18.75 };

  function renderToday() {
    const q = { adoption: +$("adopt").value, residents: +$("nres").value, priceA6: +$("p6").value, subsidyA9: +$("sub").value,
      horizon: +$("horizon").value, rate: +$("rate").value };
    const r = M.analyzeToday(q, { cost: +$("wc").value, student: +$("ws").value, inst: +$("wi").value });
    $("o-adopt").textContent = (q.adoption * 100).toFixed(1) + "%"; $("o-nres").textContent = q.residents.toLocaleString("en-US");
    $("o-p6").textContent = "$" + q.priceA6.toFixed(2); $("o-sub").textContent = "$" + q.subsidyA9.toFixed(2);
    $("o-horizon").textContent = q.horizon + " yr"; $("o-rate").textContent = (q.rate * 100).toFixed(1) + "%";
    ["wc", "ws", "wi"].forEach((k, i) => { $("o-" + k).textContent = (r.w[i] * 100).toFixed(1) + "%"; });
    const best = M.T_CODES[r.best];
    $("t-best").innerHTML = swatch(best) + M.T_NAMES[best];
    $("t-bestv").textContent = "Utility " + r.U[r.best].toFixed(3) + " · margin " + r.margin.toFixed(3) + " over the runner-up";
    const ir = M.T_CODES[r.inRoom];
    $("t-inroom").innerHTML = swatch(ir) + (ir === "A9" ? "A9 Opt-in subsidy" : "A6 Per-bed contract");
    $("t-inroomd").textContent = "Saves " + fmtK(r.inRoomSaving) + " in present value";
    $("t-be").textContent = (r.breakEvenAdoption * 100).toFixed(1) + "%";
    $("t-cpu").textContent = r.costPerUserYear === null ? "n/a" : fmtUSD(r.costPerUserYear);
    $("t-cpud").textContent = Math.round(r.users).toLocaleString("en-US") + " active users of " + q.residents.toLocaleString("en-US") + " beds";
    bars($("bars-cost"), M.T_CODES.map((c, i) => ({ code: c, name: M.T_NAMES[c], v: r.pv[i] })), Math.max(2.5e6, Math.max.apply(null, r.pv)), fmtK, M.argmin(r.pv), false);
    bars($("bars-util"), M.T_CODES.map((c, i) => ({ code: c, name: M.T_NAMES[c], v: r.U[i] })), 1, (x) => x.toFixed(3), r.best, true);
    drawTernary(r.groups, r.w);
  }

  const tern = $("ternary"); let ternMeta = null;
  function winner(g, l1, l2, l3) {
    let bi = 0, bu = -Infinity;
    for (let i = 0; i < 6; i++) { const u = l1 * g.cost[i] + l2 * g.student[i] + l3 * g.inst[i]; if (u > bu) { bu = u; bi = i; } }
    return bi;
  }
  function drawTernary(g, w) {
    const cv = tern, ctx = cv.getContext("2d"), dpr = window.devicePixelRatio || 1, W = 560, H = 500;
    if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = H * dpr; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const side = 440, ox = (W - side) / 2, oy = 450, hgt = side * Math.sqrt(3) / 2;
    const tri = () => { ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ox + side, oy); ctx.lineTo(ox + side / 2, oy - hgt); ctx.closePath(); };
    const cols = M.T_CODES.map((c) => css("--c-" + c)), step = 3, area = new Array(6).fill(0); let tot = 0;
    ctx.save(); tri(); ctx.clip();
    for (let y = oy - hgt; y <= oy; y += step) for (let x = ox; x <= ox + side; x += step) {
      const px = x + step / 2, py = y + step / 2, l3 = (oy - py) / hgt, l2 = (px - ox - l3 * side / 2) / side, l1 = 1 - l2 - l3;
      if (l1 < -0.01 || l2 < -0.01 || l3 < -0.01) continue;
      const k = winner(g, Math.max(l1, 0), Math.max(l2, 0), Math.max(l3, 0)); area[k]++; tot++;
      ctx.fillStyle = cols[k]; ctx.fillRect(x, y, step + 0.5, step + 0.5);
    }
    ctx.restore();
    ctx.strokeStyle = css("--ink-3"); ctx.lineWidth = 1.2; tri(); ctx.stroke();
    ctx.fillStyle = css("--ink-2"); ctx.font = "16px " + css("--font-body");
    ctx.textAlign = "left"; ctx.fillText("100% cost", ox - 10, oy + 26);
    ctx.textAlign = "right"; ctx.fillText("100% student value", ox + side + 10, oy + 26);
    ctx.textAlign = "center"; ctx.fillText("100% institutional", ox + side / 2, oy - hgt - 12);
    const qx = ox + w[1] * side + w[2] * side / 2, qy = oy - w[2] * hgt;
    ctx.beginPath(); ctx.arc(qx, qy, 7, 0, 2 * Math.PI); ctx.fillStyle = "#ffffff"; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = "#0e1116"; ctx.stroke();
    ternMeta = { ox, oy, side, hgt, g, W };
    $("legend-today").innerHTML = M.T_CODES.filter((_, i) => area[i] > 0)
      .map((c) => "<span>" + swatch(c) + M.T_NAMES[c] + " · " + Math.round(area[M.T_CODES.indexOf(c)] / tot * 100) + "%</span>").join("");
  }
  function ternCoords(ev) {
    const T = ternMeta, rc = tern.getBoundingClientRect(), s = T.W / rc.width, x = (ev.clientX - rc.left) * s, y = (ev.clientY - rc.top) * s;
    const l3 = (T.oy - y) / T.hgt, l2 = (x - T.ox - l3 * T.side / 2) / T.side;
    return [1 - l2 - l3, l2, l3, rc];
  }
  tern.addEventListener("mousemove", (ev) => {
    if (!ternMeta) return;
    const [l1, l2, l3, rc] = ternCoords(ev), tip = $("tip-tern");
    if (l1 < 0 || l2 < 0 || l3 < 0) { tip.style.opacity = 0; return; }
    tip.textContent = M.T_NAMES[M.T_CODES[winner(ternMeta.g, l1, l2, l3)]] + " · cost " + Math.round(l1 * 100) + "% / student " + Math.round(l2 * 100) + "% / inst. " + Math.round(l3 * 100) + "%";
    tip.style.left = ev.clientX - rc.left + "px"; tip.style.top = ev.clientY - rc.top + "px"; tip.style.opacity = 1;
  });
  tern.addEventListener("mouseleave", () => { $("tip-tern").style.opacity = 0; });
  tern.addEventListener("click", (ev) => {
    if (!ternMeta) return;
    const [l1, l2, l3] = ternCoords(ev);
    if (l1 < 0 || l2 < 0 || l3 < 0) return;
    $("wc").value = (l1 * 100).toFixed(2); $("ws").value = (l2 * 100).toFixed(2); $("wi").value = (l3 * 100).toFixed(2); renderToday();
  });

  // ================= PNG export =================
  function downloadCanvas(cv, name) {
    const out = document.createElement("canvas"); out.width = cv.width; out.height = cv.height;
    const ctx = out.getContext("2d"); ctx.fillStyle = css("--surface") || "#ffffff"; ctx.fillRect(0, 0, out.width, out.height); ctx.drawImage(cv, 0, 0);
    const a = document.createElement("a"); a.href = out.toDataURL("image/png"); a.download = name; document.body.appendChild(a); a.click(); a.remove();
  }
  $("dl-region").addEventListener("click", () => downloadCanvas(regionCanvas, "strategy-region-" + model + "-" + $("region-y").value + ".png"));
  $("dl-tern").addEventListener("click", () => downloadCanvas(tern, "weight-space-today.png"));

  // ================= Wiring =================
  IN04.forEach((k) => $(k).addEventListener("input", render2004));
  INT.forEach((k) => $(k).addEventListener("input", renderToday));
  $("region-y").addEventListener("change", render2004);
  $("m-paper").addEventListener("click", () => { model = "paper"; render2004(); });
  $("m-ref").addEventListener("click", () => { model = "reformulated"; render2004(); });
  $("reset-2004").addEventListener("click", () => { Object.entries(DEF04).forEach(([k, v]) => { $(k).value = v; }); render2004(); });
  $("reset-today").addEventListener("click", () => { Object.entries(DEFT).forEach(([k, v]) => { $(k).value = v; }); renderToday(); });
  Object.entries(DEFT).forEach(([k, v]) => { $(k).value = v; });

  function show(view) {
    const is04 = view !== "today";
    $("view-2004").hidden = !is04; $("view-today").hidden = is04;
    $("tab-2004").setAttribute("aria-selected", is04); $("tab-today").setAttribute("aria-selected", !is04);
    if (is04) render2004(); else renderToday();
  }
  document.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", () => {
    try { history.replaceState(null, "", "#" + b.dataset.view); } catch (e) { /* file:// in some browsers */ }
    show(b.dataset.view);
  }));
  window.addEventListener("hashchange", () => show(location.hash.slice(1)));
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => show(location.hash.slice(1)));
  window.addEventListener("resize", () => show(location.hash.slice(1)));
  show(location.hash.slice(1));
})();
