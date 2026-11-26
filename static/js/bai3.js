"use strict";
const API_BASE = (window.SITE_BASE || "").replace(/\/$/, "");  // /bai3 khi chạy trong website chung
const $ = (s) => document.querySelector(s);
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const fmt = (v, d = 2) => (v < 0 ? "−" : "") + Math.abs(v).toFixed(d).replace(".", ",");
const BAND_COLORS = ["#60a5fa", "#22c55e", "#f59e0b", "#f97316", "#ef4444", "#991b1b"];
const EDGES = [15, 18.5, 25, 30, 35, 40, 45];
let model = null, mark = null;   // mark = { age, bmi, chol } điểm dự đoán gần nhất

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
const M = { l: 48, r: 14, t: 26, b: 40 };

function scatter(c, { xs, ys, xlab, ylab, line, title, mark, diag }) {
  const { g, w, h } = fit(c);
  g.clearRect(0, 0, w, h);
  const W = w - M.l - M.r, H = h - M.t - M.b;
  const allx = mark ? [...xs, mark[0]] : xs, ally = mark ? [...ys, mark[1]] : ys;
  const xr = nice(Math.min(...allx), Math.max(...allx)), yr = nice(Math.min(...ally), Math.max(...ally));
  const X = (v) => M.l + ((v - xr.lo) / (xr.hi - xr.lo)) * W, Y = (v) => M.t + (1 - (v - yr.lo) / (yr.hi - yr.lo)) * H;
  g.font = "12px " + css("--body"); g.strokeStyle = css("--rule"); g.fillStyle = css("--muted"); g.lineWidth = 1; g.setLineDash([2, 3]);
  g.textAlign = "right"; g.textBaseline = "middle";
  for (let v = yr.lo; v <= yr.hi + yr.step / 2; v += yr.step) { g.beginPath(); g.moveTo(M.l, Y(v)); g.lineTo(w - M.r, Y(v)); g.stroke(); g.fillText(+v.toFixed(2) + "", M.l - 6, Y(v)); }
  g.textAlign = "center"; g.textBaseline = "top";
  for (let v = xr.lo; v <= xr.hi + xr.step / 2; v += xr.step) { g.beginPath(); g.moveTo(X(v), M.t); g.lineTo(X(v), h - M.b); g.stroke(); g.fillText(+v.toFixed(2) + "", X(v), h - M.b + 6); }
  g.setLineDash([]);
  g.fillStyle = css("--ink"); g.font = "600 13px " + css("--body"); g.textAlign = "left"; g.textBaseline = "top"; g.fillText(title, M.l, 4);
  g.font = "12px " + css("--body"); g.fillStyle = css("--muted"); g.textAlign = "center"; g.fillText(xlab, M.l + W / 2, h - 16);
  g.save(); g.translate(12, M.t + H / 2); g.rotate(-Math.PI / 2); g.fillText(ylab, 0, 0); g.restore();
  const accent = css("--accent");
  if (diag) { g.setLineDash([5, 4]); g.strokeStyle = css("--muted"); g.beginPath(); g.moveTo(X(xr.lo), Y(xr.lo)); g.lineTo(X(xr.hi), Y(xr.hi)); g.stroke(); g.setLineDash([]); }
  if (line) { g.strokeStyle = "#dc2626"; g.lineWidth = 2; g.beginPath(); g.moveTo(X(xr.lo), Y(line[0] + line[1] * xr.lo)); g.lineTo(X(xr.hi), Y(line[0] + line[1] * xr.hi)); g.stroke(); }
  g.fillStyle = accent; g.globalAlpha = 0.85;
  xs.forEach((x, i) => { g.beginPath(); g.arc(X(x), Y(ys[i]), 4.5, 0, 7); g.fill(); });
  g.globalAlpha = 1;
  if (mark) { g.fillStyle = "#f59e0b"; g.strokeStyle = css("--ink"); g.lineWidth = 1.2; g.font = "18px " + css("--body"); g.textAlign = "center"; g.textBaseline = "middle"; g.strokeText("★", X(mark[0]), Y(mark[1])); g.fillText("★", X(mark[0]), Y(mark[1])); }
}

function drawAll() {
  if (!model) return;
  const d = model.data, m = Object.fromEntries(model.models.map((x) => [x.key, x]));
  scatter($("#c_age"), { xs: d.age, ys: d.chol, xlab: "Tuổi", ylab: "Cholesterol", line: [m.age.intercept, m.age.coef[0]],
    title: `Cholesterol theo tuổi (R² = ${fmt(m.age.r2, 3)})`, mark: mark && [mark.age, mark.chol] });
  scatter($("#c_bmi"), { xs: d.bmi, ys: d.chol, xlab: "BMI", ylab: "Cholesterol", line: [m.bmi.intercept, m.bmi.coef[0]],
    title: `Cholesterol theo BMI (R² = ${fmt(m.bmi.r2, 3)})`, mark: mark && [mark.bmi, mark.chol] });
  const k = m[$("#pickmodel").value];
  scatter($("#c_fit"), { xs: d.chol, ys: k.fitted, xlab: "Cholesterol thực tế", ylab: "Cholesterol dự đoán", diag: true,
    title: `${k.label}: R² = ${fmt(k.r2, 3)}, RMSE = ${fmt(k.rmse, 3)}` });
}

/* ---------- bảng ---------- */
function renderModel() {
  const L = model.corr.labels, mx = model.corr.matrix;
  const name = { age: "age", bmi: "bmi", chol: "chol" };
  $("#corr").innerHTML = `<thead><tr><th></th>${L.map((l) => `<th>${name[l]}</th>`).join("")}</tr></thead><tbody>` +
    mx.map((row, i) => `<tr><th>${name[L[i]]}</th>${row.map((v) => `<td style="background:color-mix(in srgb, ${v >= 0 ? "#b08a3e" : "#b3372f"} ${Math.round(Math.abs(v) * 55)}%, transparent)">${fmt(v)}</td>`).join("")}</tr>`).join("") + "</tbody>";
  $("#corrnote").textContent = `Cholesterol tương quan rất mạnh với tuổi (r = ${fmt(mx[0][2])}) và khá mạnh với BMI (r = ${fmt(mx[1][2])}); tuổi và BMI cũng tương quan với nhau (r = ${fmt(mx[0][1])}).`;
  const rg = model.ranges;
  $("#summary").innerHTML = [["Số mẫu", model.n], ["Tuổi", `${rg.age[0]}–${rg.age[1]}`], ["BMI", `${fmt(rg.bmi[0], 1)}–${fmt(rg.bmi[1], 1)}`], ["Cholesterol", `${fmt(rg.chol[0], 1)}–${fmt(rg.chol[1], 1)}`]]
    .map(([a, b]) => `<div class="card"><span>${a}</span><b>${b}</b></div>`).join("");
  $("#models").innerHTML = "<thead><tr><th>Mô hình</th><th>Phương trình</th><th>R²</th><th>RMSE</th><th>R² (LOO)</th></tr></thead><tbody>" +
    model.models.map((x, i) => `<tr><td>${i + 1}. ${x.label}</td><td>${x.equation.replace(/\./g, ",")}</td><td>${fmt(x.r2, 4)}</td><td>${fmt(x.rmse, 4)}</td><td>${fmt(x.r2_loo, 4)}</td></tr>`).join("") + "</tbody>";
}

/* ---------- widget BMI và dự đoán ---------- */
function bar(bmi) {
  const tot = EDGES[6] - EDGES[0];
  $("#bar").innerHTML = BAND_COLORS.map((c, i) => `<i style="background:${c};width:${((EDGES[i + 1] - EDGES[i]) / tot) * 100}%"></i>`).join("") +
    (bmi == null ? "" : `<span class="bmimark" style="left:calc(${((Math.min(45, Math.max(15, bmi)) - 15) / tot) * 100}% - 1.5px)"></span>`);
}
async function call(url, out) {
  try {
    const r = await fetch(url), j = await r.json();
    if (!r.ok) { out.className = "result err"; out.textContent = j.error || "Dữ liệu không hợp lệ"; return null; }
    out.className = "result"; return j;
  } catch (e) { out.className = "result err"; out.textContent = "Không kết nối được máy chủ."; return null; }
}
async function doBmi() {
  const out = $("#r_bmi"), q = new URLSearchParams({ height: $("#b_h").value, weight: $("#b_w").value });
  const j = await call(API_BASE + "/api/bmi?" + q, out);
  if (!j) { bar(null); return; }
  out.innerHTML = `BMI = <b>${fmt(j.bmi)}</b><br>${j.category.en} (${j.category.vi}) · rủi ro sức khỏe: ${j.category.risk}`;
  bar(j.bmi);
}
async function doPred() {
  const out = $("#r_pred"), q = new URLSearchParams({ height: $("#p_h").value, weight: $("#p_w").value, age: $("#p_a").value });
  const j = await call(API_BASE + "/api/predict?" + q, out);
  if (!j) { mark = null; drawAll(); return; }
  out.innerHTML = `BMI = <b>${fmt(j.bmi)}</b> (${j.category.en})<br>Cholesterol dự đoán ≈ <b>${fmt(j.chol)}</b>` +
    (j.extrapolated ? `<br><span class="warn">⚠ Ngoài khoảng dữ liệu huấn luyện (tuổi ${model.ranges.age[0]}–${model.ranges.age[1]}, BMI ${fmt(model.ranges.bmi[0], 1)}–${fmt(model.ranges.bmi[1], 1)}): kết quả chỉ là ngoại suy.</span>` : "");
  mark = { age: Number($("#p_a").value), bmi: j.bmi, chol: j.chol }; drawAll();
}
$("#f_bmi").addEventListener("submit", (e) => { e.preventDefault(); doBmi(); });
$("#f_pred").addEventListener("submit", (e) => { e.preventDefault(); doPred(); });
$("#pickmodel").addEventListener("change", drawAll);
window.addEventListener("resize", drawAll);

fetch(API_BASE + "/api/model").then((r) => r.json()).then((m) => { model = m; renderModel(); drawAll(); doBmi(); doPred(); })
  .catch(() => { $("#models").innerHTML = '<tbody><tr><td class="warn">Không tải được mô hình.</td></tr></tbody>'; });
