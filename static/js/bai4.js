"use strict";
const API_BASE = (window.SITE_BASE || "").replace(/\/$/, "");  // /bai4 khi chạy trong website chung
const $ = (s) => document.querySelector(s);
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const fmt = (v, d = 2, sign = false) => (v == null ? "–" : (v < 0 ? "−" : sign && v > 0 ? "+" : "") + Math.abs(v).toFixed(d).replace(".", ","));
const GDP = "#c9a34f", INFL = "#c4586f";
const PCOL = ["#c9a34f", "#2fa08f", "#c4586f", "#8d73c4", "#4f86d6"];
const PER = [[1996, 2000], [2001, 2007], [2008, 2011], [2012, 2019], [2020, 2024]];
const perIdx = (y) => PER.findIndex(([a, b]) => y >= a && y <= b);
let R = null, hoverYear = null, scPts = [];

/* ---------- canvas ---------- */
function fit(c) {
  const dpr = window.devicePixelRatio || 1, r = c.getBoundingClientRect();
  const w = Math.max(1, Math.round(r.width * dpr)), h = Math.max(1, Math.round(r.height * dpr));
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { g, w: r.width, h: r.height };
}
function nice(min, max, n = 5) {
  if (min === max) { min -= 1; max += 1; }
  const raw = (max - min) / n, mag = 10 ** Math.floor(Math.log10(raw)), f = raw / mag;
  const step = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * mag;
  return { lo: Math.floor(min / step) * step, hi: Math.ceil(max / step) * step, step };
}
const M = { l: 52, r: 52, t: 30, b: 40 };
function grid(g, w, h, yr, Y, side = "left", color) {
  g.font = "12px " + css("--body"); g.textBaseline = "middle"; g.lineWidth = 1;
  for (let v = yr.lo; v <= yr.hi + yr.step / 2; v += yr.step) {
    if (side === "left") { g.strokeStyle = css("--rule"); g.setLineDash([2, 3]); g.beginPath(); g.moveTo(M.l, Y(v)); g.lineTo(w - M.r, Y(v)); g.stroke(); g.setLineDash([]); }
    g.fillStyle = color || css("--muted"); g.textAlign = side === "left" ? "right" : "left";
    g.fillText(+v.toFixed(2) + "%", side === "left" ? M.l - 6 : w - M.r + 6, Y(v));
  }
}
function polyline(g, pts, color, lw = 2) {
  g.beginPath(); g.strokeStyle = color; g.lineWidth = lw; g.lineJoin = "round"; pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.stroke();
}
function dot(g, x, y, c, r = 3.5) { g.beginPath(); g.fillStyle = c; g.arc(x, y, r, 0, 7); g.fill(); }
function legend(g, items) {
  let x = M.l; g.font = "12px " + css("--body"); g.textAlign = "left"; g.textBaseline = "middle";
  items.forEach(([t, c]) => { g.fillStyle = c; g.fillRect(x, 10, 14, 4); g.fillStyle = css("--ink"); g.fillText(t, x + 20, 12); x += 30 + g.measureText(t).width; });
}

/* ---------- biểu đồ 1: theo thời gian ---------- */
let tl = null;
function drawTime() {
  if (!R) return;
  const { g, w, h } = fit($("#c_time")); g.clearRect(0, 0, w, h);
  const W = w - M.l - M.r, H = h - M.t - M.b, kind = $("#kind").value;
  const ys = kind === "dual" ? R.year : [...R.gdp_all_year];
  const x0 = (kind === "dual" ? R.year[0] : R.gdp_all_year[0]) - 0.5, x1 = ys[ys.length - 1] + 0.5;
  const X = (y) => M.l + ((y - x0) / (x1 - x0)) * W;
  tl = { X, x0, x1, W, kind };
  if (kind === "lines") {
    const all = [...R.gdp_all, ...R.infl], yr = nice(Math.min(...all), Math.max(...all)), Y = (v) => M.t + (1 - (v - yr.lo) / (yr.hi - yr.lo)) * H;
    g.fillStyle = "rgba(201,163,79,.13)"; g.fillRect(X(R.from - 0.5), M.t, X(R.to + 0.5) - X(R.from - 0.5), H);   // khoảng đang phân tích
    grid(g, w, h, yr, Y);
    g.strokeStyle = css("--ink"); g.lineWidth = 1; g.beginPath(); g.moveTo(M.l, Y(0)); g.lineTo(w - M.r, Y(0)); g.stroke();
    polyline(g, R.gdp_all_year.map((y, i) => [X(y), Y(R.gdp_all[i])]), GDP); R.gdp_all_year.forEach((y, i) => dot(g, X(y), Y(R.gdp_all[i]), GDP, 2.6));
    polyline(g, R.year.map((y, i) => [X(y), Y(R.infl[i])]), INFL); R.year.forEach((y, i) => dot(g, X(y), Y(R.infl[i]), INFL, 2.6));
    legend(g, [["Tăng trưởng GDP (1985–2024)", GDP], ["Lạm phát (1996–2024)", INFL]]);
    tl.Y = Y;
  } else {
    const ir = nice(Math.min(0, ...R.infl), Math.max(...R.infl)), gr = nice(Math.min(0, ...R.gdp), Math.max(...R.gdp));
    const Yi = (v) => M.t + (1 - (v - ir.lo) / (ir.hi - ir.lo)) * H, Yg = (v) => M.t + (1 - (v - gr.lo) / (gr.hi - gr.lo)) * H;
    grid(g, w, h, ir, Yi, "left", INFL); grid(g, w, h, gr, Yg, "right", GDP);
    const bw = Math.max(2, (W / R.year.length) * 0.7);
    g.fillStyle = INFL; g.globalAlpha = 0.5; R.year.forEach((y, i) => { const t = Math.min(Yi(0), Yi(R.infl[i])); g.fillRect(X(y) - bw / 2, t, bw, Math.abs(Yi(R.infl[i]) - Yi(0))); }); g.globalAlpha = 1;
    polyline(g, R.year.map((y, i) => [X(y), Yg(R.gdp[i])]), GDP); R.year.forEach((y, i) => dot(g, X(y), Yg(R.gdp[i]), GDP));
    legend(g, [["Lạm phát (cột, trục trái)", INFL], ["Tăng trưởng GDP (đường, trục phải)", GDP]]);
  }
  g.fillStyle = css("--muted"); g.textAlign = "center"; g.textBaseline = "top"; g.font = "12px " + css("--body");
  const span = x1 - x0, step = span > 25 ? 5 : 2;
  for (let y = Math.ceil((x0 + 0.5) / step) * step; y <= x1 - 0.5; y += step) g.fillText(String(y), X(y), h - M.b + 8);
  if (hoverYear != null) { g.setLineDash([3, 3]); g.strokeStyle = css("--muted"); g.beginPath(); g.moveTo(X(hoverYear), M.t); g.lineTo(X(hoverYear), h - M.b); g.stroke(); g.setLineDash([]); }
}
$("#c_time").addEventListener("mousemove", (e) => {
  if (!R || !tl) return;
  const x = e.clientX - e.currentTarget.getBoundingClientRect().left;
  const y = Math.round(tl.x0 + 0.5 + ((x - M.l) / tl.W) * (tl.x1 - tl.x0) - 0.5);
  const gi = R.gdp_all_year.indexOf(y), ii = R.year.indexOf(y);
  if (gi < 0 && ii < 0) return;
  hoverYear = y;
  $("#hover_time").textContent = `Năm ${y} · GDP ${gi >= 0 ? fmt(R.gdp_all[gi], 1) + "%" : "–"} · Lạm phát ${ii >= 0 ? fmt(R.infl[ii], 1) + "%" : "không có dữ liệu"}`;
  drawTime();
});
$("#c_time").addEventListener("mouseleave", () => { hoverYear = null; drawTime(); });

/* ---------- biểu đồ 2: phân tán + độ trễ ---------- */
function drawScatter() {
  if (!R) return;
  const { g, w, h } = fit($("#c_scatter")); g.clearRect(0, 0, w, h);
  const m = { l: 48, r: 14, t: 28, b: 40 }, W = w - m.l - m.r, H = h - m.t - m.b;
  const xr = nice(Math.min(...R.infl), Math.max(...R.infl)), yr = nice(Math.min(...R.gdp), Math.max(...R.gdp));
  const X = (v) => m.l + ((v - xr.lo) / (xr.hi - xr.lo)) * W, Y = (v) => m.t + (1 - (v - yr.lo) / (yr.hi - yr.lo)) * H;
  g.font = "12px " + css("--body"); g.strokeStyle = css("--rule"); g.fillStyle = css("--muted"); g.setLineDash([2, 3]);
  g.textAlign = "right"; g.textBaseline = "middle";
  for (let v = yr.lo; v <= yr.hi + yr.step / 2; v += yr.step) { g.beginPath(); g.moveTo(m.l, Y(v)); g.lineTo(w - m.r, Y(v)); g.stroke(); g.fillText(+v.toFixed(2) + "", m.l - 6, Y(v)); }
  g.textAlign = "center"; g.textBaseline = "top";
  for (let v = xr.lo; v <= xr.hi + xr.step / 2; v += xr.step) { g.beginPath(); g.moveTo(X(v), m.t); g.lineTo(X(v), h - m.b); g.stroke(); g.fillText(+v.toFixed(2) + "", X(v), h - m.b + 6); }
  g.setLineDash([]); g.fillStyle = css("--ink"); g.font = "600 13px " + css("--body"); g.textAlign = "left";
  g.fillText(`GDP theo lạm phát (Pearson r = ${fmt(R.stats.pearson)})`, m.l, 4);
  g.font = "12px " + css("--body"); g.fillStyle = css("--muted"); g.textAlign = "center"; g.fillText("Lạm phát (%)", m.l + W / 2, h - 16);
  g.save(); g.translate(12, m.t + H / 2); g.rotate(-Math.PI / 2); g.fillText("Tăng trưởng GDP (%)", 0, 0); g.restore();
  if (R.stats.slope != null) { g.strokeStyle = css("--muted"); g.lineWidth = 2; g.beginPath(); g.moveTo(X(xr.lo), Y(R.stats.intercept + R.stats.slope * xr.lo)); g.lineTo(X(xr.hi), Y(R.stats.intercept + R.stats.slope * xr.hi)); g.stroke(); }
  scPts = R.year.map((y, i) => ({ y, x: X(R.infl[i]), yy: Y(R.gdp[i]), i }));
  scPts.forEach((p) => dot(g, p.x, p.yy, PCOL[Math.max(0, perIdx(p.y))], 5));
  g.font = "11px " + css("--body"); g.fillStyle = css("--ink"); g.textAlign = "left"; g.textBaseline = "middle";
  scPts.forEach((p) => { if (R.infl[p.i] >= Number($("#thr").value) || R.gdp[p.i] < 4) g.fillText(p.y, p.x + 7, p.yy - 6); });
}
$("#c_scatter").addEventListener("mousemove", (e) => {
  const r = e.currentTarget.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  let best = null, bd = 14 * 14;
  scPts.forEach((p) => { const d = (p.x - x) ** 2 + (p.yy - y) ** 2; if (d < bd) { bd = d; best = p; } });
  if (best) $("#hover_sc").textContent = `Năm ${best.y} · lạm phát ${fmt(R.infl[best.i], 1)}% · GDP ${fmt(R.gdp[best.i], 1)}%`;
});

function drawLag() {
  if (!R) return;
  const { g, w, h } = fit($("#c_lag")); g.clearRect(0, 0, w, h);
  const m = { l: 48, r: 14, t: 28, b: 40 }, W = w - m.l - m.r, H = h - m.t - m.b;
  g.font = "600 13px " + css("--body"); g.fillStyle = css("--ink"); g.textAlign = "left"; g.textBaseline = "top"; g.fillText("Tương quan GDP(t) với lạm phát(t+k)", m.l, 4);
  if (!R.lags.length) { g.font = "13px " + css("--body"); g.fillStyle = css("--muted"); g.textAlign = "center"; g.fillText("Cần ít nhất 5 năm để tính độ trễ.", w / 2, h / 2); return; }
  const lim = 0.5, Y = (v) => m.t + (1 - (v + lim) / (2 * lim)) * H, bw = (W / R.lags.length) * 0.55;
  g.font = "12px " + css("--body"); g.strokeStyle = css("--rule"); g.setLineDash([2, 3]); g.textAlign = "right"; g.textBaseline = "middle"; g.fillStyle = css("--muted");
  for (const v of [-0.5, -0.25, 0, 0.25, 0.5]) { g.beginPath(); g.moveTo(m.l, Y(v)); g.lineTo(w - m.r, Y(v)); g.stroke(); g.fillText(fmt(v), m.l - 6, Y(v)); }
  g.setLineDash([]);
  R.lags.forEach((l, i) => {
    const cx = m.l + ((i + 0.5) / R.lags.length) * W, r = l.r ?? 0;
    g.fillStyle = GDP; g.fillRect(cx - bw / 2, Math.min(Y(0), Y(r)), bw, Math.abs(Y(r) - Y(0)));
    g.fillStyle = css("--ink"); g.textAlign = "center"; g.textBaseline = r >= 0 ? "bottom" : "top"; g.fillText(fmt(r), cx, r >= 0 ? Y(r) - 3 : Y(r) + 3);
    g.fillStyle = css("--muted"); g.textBaseline = "top"; g.fillText("k = " + l.k, cx, h - m.b + 8);
  });
  g.strokeStyle = css("--ink"); g.beginPath(); g.moveTo(m.l, Y(0)); g.lineTo(w - m.r, Y(0)); g.stroke();
}

/* ---------- bảng + thẻ ---------- */
const card = (a, b, cls = "") => `<div class="card"><span>${a}</span><b class="${cls}">${b}</b></div>`;
function renderText() {
  const s = R.stats, e = R.extremes;
  $("#kpis").innerHTML = [
    card("Số năm phân tích", `${s.n} (${R.from}–${R.to})`), card("GDP trung bình", fmt(s.gdp_mean) + "%"), card("Lạm phát trung bình", fmt(s.infl_mean) + "%"),
    card("Lạm phát cao nhất", `${fmt(e.infl_max.value, 1)}% <small>(${e.infl_max.year})</small>`), card("GDP thấp nhất", `${fmt(e.gdp_min.value, 1)}% <small>(${e.gdp_min.year})</small>`),
    card("Pearson r", fmt(s.pearson, 3)), card("Spearman ρ", fmt(s.spearman, 3)), card("R² hồi quy", fmt(s.r2, 4)),
  ].join("");
  const strength = Math.abs(s.pearson) < 0.2 ? "rất yếu (gần như không có quan hệ tuyến tính)" : Math.abs(s.pearson) < 0.5 ? "yếu đến vừa" : "mạnh";
  $("#corrnote").textContent = `Trong ${R.from}–${R.to}, tương quan giữa lạm phát và GDP là ${strength} (Pearson ${fmt(s.pearson, 3)}, Spearman ${fmt(s.spearman, 3)}); ` +
    (s.slope == null ? "" : `hồi quy đơn giản cho GDP ≈ ${fmt(s.intercept)} ${s.slope < 0 ? "−" : "+"} ${fmt(Math.abs(s.slope), 3)}·lạm phát, R² = ${fmt(s.r2, 4)}.`);
  $("#periods").innerHTML = "<thead><tr><th>Giai đoạn</th><th>Số năm</th><th>GDP trung bình</th><th>GDP (nhỏ nhất – lớn nhất)</th><th>Lạm phát trung bình</th><th>Lạm phát (nhỏ nhất – lớn nhất)</th></tr></thead><tbody>" +
    R.periods.map((p) => `<tr><td>${p.from}–${p.to}</td><td>${p.n}</td><td>${fmt(p.gdp_mean)}%</td><td>${fmt(p.gdp_min, 1)} – ${fmt(p.gdp_max, 1)}</td><td>${fmt(p.infl_mean)}%</td><td>${fmt(p.infl_min, 1)} – ${fmt(p.infl_max, 1)}</td></tr>`).join("") + "</tbody>";
  const g = R.groups;
  $("#groups").innerHTML = card(`Năm lạm phát ≥ ${fmt(g.threshold, 1)}%`, g.high.n ? `${g.high.n} năm: ${g.high.years.join(", ")}` : "không có năm nào") +
    card("GDP trung bình nhóm lạm phát cao", g.high.gdp_mean == null ? "–" : fmt(g.high.gdp_mean) + "%", "down") +
    card(`GDP trung bình ${g.low.n} năm còn lại`, g.low.gdp_mean == null ? "–" : fmt(g.low.gdp_mean) + "%", "up");
}

/* ---------- tải dữ liệu ---------- */
async function load() {
  const q = new URLSearchParams({ from: $("#from").value, to: $("#to").value, threshold: $("#thr").value });
  try {
    const r = await fetch(API_BASE + "/api/analysis?" + q);
    if (!r.ok) throw new Error(r.status);
    R = await r.json();
  } catch (e) { $("#kpis").innerHTML = '<p class="warn">Không tải được dữ liệu. Thử lại sau.</p>'; return; }
  renderText(); drawTime(); drawScatter(); drawLag();
}
function sync(changed) {
  let a = Number($("#from").value), b = Number($("#to").value);
  if (b - a < 4) { if (changed === "from") { b = Math.min(Number($("#to").max), a + 4); a = b - 4; } else { a = Math.max(Number($("#from").min), b - 4); b = a + 4; } }
  $("#from").value = a; $("#to").value = b; $("#fromOut").textContent = a; $("#toOut").textContent = b;
  $("#thrOut").textContent = String($("#thr").value).replace(".", ",");
}
["from", "to"].forEach((id) => $("#" + id).addEventListener("input", () => sync(id)));
["from", "to", "thr"].forEach((id) => $("#" + id).addEventListener("change", () => { sync(id); load(); }));
$("#thr").addEventListener("input", () => sync("thr"));
$("#kind").addEventListener("change", drawTime);
$("#reset").onclick = () => { $("#from").value = $("#from").min; $("#to").value = $("#to").max; $("#thr").value = 9; sync(); load(); };
window.addEventListener("resize", () => { drawTime(); drawScatter(); drawLag(); });
sync(); load();
