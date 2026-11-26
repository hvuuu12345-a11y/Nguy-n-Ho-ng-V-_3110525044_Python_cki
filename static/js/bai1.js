"use strict";
const API_BASE = (window.SITE_BASE || "").replace(/\/$/, "");  // /bai1 khi chạy trong website chung
const HALF = window.HALF || 5;
const LIGHT = getComputedStyle(document.documentElement);
const PALETTES = [
  { name: "xanh dương", a: [198, 219, 239], b: [8, 48, 107] },
  { name: "đỏ",         a: [252, 187, 161], b: [103, 0, 13] },
  { name: "xanh lá",    a: [199, 233, 192], b: [0, 68, 27] },
  { name: "tím",        a: [218, 218, 235], b: [63, 0, 125] },
  { name: "cam",        a: [253, 208, 162], b: [127, 39, 4] },
  { name: "xám",        a: [217, 217, 217], b: [37, 37, 37] },
];
const $ = (s) => document.querySelector(s);
const css = (v) => LIGHT.getPropertyValue(v).trim();
const rgb = (p, u) => `rgb(${p.a.map((x, i) => Math.round(x + (p.b[i] - x) * u)).join(",")})`;
const fmt = (v) => (v < 0 ? "−" : "") + Math.abs(v).toFixed(2).replace(".", ",");

const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
let sim = null;        // { positions[step][particle] = [x,y,z], seed }
let t = 0, playing = !reduceMotion, yaw = -0.75, pitch = 0.5;
const canv = { c3d: $("#c3d"), xy: $("#cxy"), yz: $("#cyz"), xz: $("#cxz") };

/* ---------- tải dữ liệu từ server (numpy) ---------- */
async function load() {
  const q = new URLSearchParams({ particles: $("#n").value, steps: $("#steps").value, sigma: $("#sigma").value });
  if ($("#seed").value !== "") q.set("seed", $("#seed").value);
  $("#run").disabled = true;
  try {
    const r = await fetch(API_BASE + "/api/simulate?" + q);
    if (!r.ok) throw new Error(r.status);
    sim = await r.json();
  } catch (e) {
    $("#status").textContent = "Không tải được dữ liệu mô phỏng. Thử lại sau.";
    return;
  } finally { $("#run").disabled = false; }
  $("#scrub").max = sim.positions.length - 1;
  t = reduceMotion ? sim.positions.length - 1 : 0;
  buildReadout();
}

function buildReadout() {
  const n = sim.positions[0].length;
  $("#coords").innerHTML = Array.from({ length: n }, (_, j) =>
    `<li><i style="background:${rgb(PALETTES[j % 6], 1)}"></i><span id="p${j}"></span></li>`).join("");
}

/* ---------- canvas HiDPI ---------- */
function fit(c) {
  const dpr = window.devicePixelRatio || 1, r = c.getBoundingClientRect();
  const w = Math.max(1, Math.round(r.width * dpr)), h = Math.max(1, Math.round(r.height * dpr));
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { g, w: r.width, h: r.height };
}

/* ---------- vẽ vết: chia thành đoạn, mỗi đoạn một màu ---------- */
function trail(g, pts, pal, width) {
  const n = pts.length, chunk = Math.max(2, Math.ceil(n / 140));
  g.lineWidth = width; g.lineJoin = g.lineCap = "round";
  for (let i = 0; i < n - 1; i += chunk) {
    g.beginPath(); g.moveTo(pts[i][0], pts[i][1]);
    for (let k = i + 1; k <= Math.min(i + chunk, n - 1); k++) g.lineTo(pts[k][0], pts[k][1]);
    g.strokeStyle = rgb(pal, 0.2 + 0.8 * (i / Math.max(1, n - 1)));
    g.stroke();
  }
}
function head(g, x, y, pal, r) {
  g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = rgb(pal, 1); g.fill();
  g.lineWidth = 1.5; g.strokeStyle = css("--ink"); g.stroke();
}

/* ---------- khung 3D: xoay + phối cảnh ---------- */
function proj(p, w, h) {
  const x = p[0] / HALF, y = p[1] / HALF, z = p[2] / HALF;
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const x1 = x * cy - y * sy, y1 = x * sy + y * cy;
  const sx = x1, syy = z * cp - y1 * sp, depth = y1 * cp + z * sp;
  const k = 3.4 / (3.4 + depth), scale = Math.min(w, h) * 0.235;
  return [w / 2 + sx * k * scale, h / 2 - syy * k * scale, depth];
}
const CORNERS = [...Array(8)].map((_, i) => [(i & 1 ? 1 : -1) * HALF, (i & 2 ? 1 : -1) * HALF, (i & 4 ? 1 : -1) * HALF]);
const EDGES = [[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]];

function draw3d() {
  const { g, w, h } = fit(canv.c3d);
  g.clearRect(0, 0, w, h);
  const P = CORNERS.map((c) => proj(c, w, h));
  const rule = css("--rule"), muted = css("--muted");
  g.lineWidth = 1;
  for (const [a, b] of EDGES) {
    const back = (P[a][2] + P[b][2]) / 2 > 0.15;
    g.strokeStyle = back ? rule : muted; g.globalAlpha = back ? 0.9 : 1;
    g.beginPath(); g.moveTo(P[a][0], P[a][1]); g.lineTo(P[b][0], P[b][1]); g.stroke();
  }
  g.globalAlpha = 1; g.fillStyle = muted; g.font = "13px " + css("--body");
  [["x", [HALF * 1.18, -HALF, -HALF]], ["y", [-HALF, HALF * 1.18, -HALF]], ["z", [-HALF, -HALF, HALF * 1.18]]]
    .forEach(([s, p]) => { const q = proj(p, w, h); g.fillText(s, q[0] - 4, q[1] + 4); });
  const n = sim.positions[0].length, f = Math.floor(t);
  for (let j = 0; j < n; j++) {
    const pal = PALETTES[j % 6], lo = $("#trail").checked ? 0 : Math.max(0, f - 1);
    const pts = []; for (let i = lo; i <= f; i++) pts.push(proj(sim.positions[i][j], w, h));
    if (pts.length > 1) trail(g, pts, pal, 2);
    const q = pts[pts.length - 1]; head(g, q[0], q[1], pal, 5.5 * (3.4 / (3.4 + q[2])));
  }
}

/* ---------- ba hình chiếu ---------- */
function drawPlane(c, ia, ib) {
  const { g, w, h } = fit(c), m = 10, s = (Math.min(w, h) - 2 * m) / (2 * HALF);
  const X = (v) => w / 2 + v * s, Y = (v) => h / 2 - v * s;
  g.clearRect(0, 0, w, h);
  g.strokeStyle = css("--rule"); g.lineWidth = 1; g.setLineDash([2, 3]);
  for (const v of [-HALF, -HALF / 2, 0, HALF / 2, HALF]) {
    g.beginPath(); g.moveTo(X(v), Y(-HALF)); g.lineTo(X(v), Y(HALF)); g.moveTo(X(-HALF), Y(v)); g.lineTo(X(HALF), Y(v)); g.stroke();
  }
  g.setLineDash([]); g.strokeRect(X(-HALF), Y(HALF), 2 * HALF * s, 2 * HALF * s);
  const n = sim.positions[0].length, f = Math.floor(t);
  for (let j = 0; j < n; j++) {
    const pal = PALETTES[j % 6], lo = $("#trail").checked ? 0 : Math.max(0, f - 1);
    const pts = []; for (let i = lo; i <= f; i++) { const p = sim.positions[i][j]; pts.push([X(p[ia]), Y(p[ib])]); }
    if (pts.length > 1) trail(g, pts, pal, 1.4);
    const q = pts[pts.length - 1]; head(g, q[0], q[1], pal, 3.6);
  }
}

function render() {
  if (!sim) return;
  draw3d(); drawPlane(canv.xy, 0, 1); drawPlane(canv.yz, 1, 2); drawPlane(canv.xz, 0, 2);
  const f = Math.floor(t), cur = sim.positions[f];
  cur.forEach((p, j) => { $("#p" + j).textContent = `(${fmt(p[0])}; ${fmt(p[1])}; ${fmt(p[2])})`; });
  let mx = 0; for (let i = 0; i <= f; i++) for (const p of sim.positions[i]) for (const v of p) mx = Math.max(mx, Math.abs(v));
  $("#status").innerHTML = `Bước <b>${f}</b>/${sim.positions.length - 1} · toạ độ lớn nhất từ đầu đến giờ <b>${fmt(mx)}</b> ≤ ${HALF} · hạt giống ${sim.seed}`;
  $("#scrub").value = f;
}

/* ---------- vòng lặp & điều khiển ---------- */
let last = 0;
function tick(ts) {
  if (sim && playing) {
    const dt = Math.min(64, ts - last) / 16.7;
    t += Number($("#speed").value) * dt;
    if (t >= sim.positions.length - 1) { t = sim.positions.length - 1; playing = false; $("#play").textContent = "Phát lại"; }
  }
  last = ts; render(); requestAnimationFrame(tick);
}
$("#play").onclick = () => {
  if (!sim) return;
  if (t >= sim.positions.length - 1) t = 0;
  playing = !playing; $("#play").textContent = playing ? "Tạm dừng" : "Phát";
};
$("#scrub").oninput = (e) => { t = Number(e.target.value); playing = false; $("#play").textContent = "Phát"; };
$("#run").onclick = async () => { await load(); playing = !reduceMotion; $("#play").textContent = playing ? "Tạm dừng" : "Phát"; };
$("#seed").addEventListener("keydown", (e) => { if (e.key === "Enter") $("#run").click(); });
[["n", "nOut"], ["steps", "stepsOut"], ["sigma", "sigmaOut"]].forEach(([i, o]) => {
  const upd = () => { $("#" + o).textContent = String($("#" + i).value).replace(".", ","); };
  $("#" + i).addEventListener("input", upd); upd();
});

let drag = null;
canv.c3d.addEventListener("pointerdown", (e) => { drag = [e.clientX, e.clientY]; canv.c3d.setPointerCapture(e.pointerId); });
canv.c3d.addEventListener("pointermove", (e) => {
  if (!drag) return;
  yaw += (e.clientX - drag[0]) * 0.008;
  pitch = Math.max(-1.4, Math.min(1.4, pitch + (e.clientY - drag[1]) * 0.008));
  drag = [e.clientX, e.clientY];
});
canv.c3d.addEventListener("pointerup", () => { drag = null; });

load().then(() => { $("#play").textContent = playing ? "Tạm dừng" : "Phát"; requestAnimationFrame(tick); });
