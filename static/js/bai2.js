"use strict";
const API_BASE = (window.SITE_BASE || "").replace(/\/$/, "");  // /bai2 khi chạy trong website chung
const $ = (s) => document.querySelector(s);
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const UP = "#2f9460", DOWN = "#c4453d", MA = "#4f7fd0";
const nf0 = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 });
const pct = (v, sign = false) => (v == null ? "–" : (sign && v > 0 ? "+" : "") + v.toFixed(2).replace(".", ",") + "%");
const dmy = (iso) => iso.slice(8, 10) + "/" + iso.slice(5, 7) + "/" + iso.slice(0, 4);
const day = (iso, ms = 0) => new Date(Date.parse(iso + "T00:00:00Z") + ms).toISOString().slice(0, 10);

let meta = null, data = null, page = 1, hover = null;

/* ---------- gọi API ---------- */
function params(extra = {}) {
  return new URLSearchParams({
    from: $("#from").value, to: $("#to").value, metric: $("#metric").value, ma: $("#ma").value || "20",
    filter: $("#filter").value, sort: $("#sort").value, per: $("#per").value, page: String(page), ...extra,
  });
}
async function refresh(resetPage = true) {
  if (!meta) return;
  if (resetPage) page = 1;
  let r;
  try {
    r = await fetch(API_BASE + "/api/stock?" + params());
    if (!r.ok) throw new Error(r.status);
    data = await r.json();
  } catch (e) {
    $("#kpis").innerHTML = '<p class="warn">Không tải được dữ liệu. Thử lại sau.</p>';
    return;
  }
  page = data.page; hover = null;
  $("#export").href = API_BASE + "/api/export.csv?" + params();
  renderKpis(); renderTable(); drawChart();
}

/* ---------- module 2: KPI + bảng ---------- */
function card(label, value, cls = "") { return `<div class="card"><span>${label}</span><b class="${cls}">${value}</b></div>`; }
function renderKpis() {
  const k = data.kpis, name = $("#metric").selectedOptions[0].text;
  if (!k) { $("#kpis").innerHTML = '<p class="note">Hãy chọn khoảng thời gian có ít nhất 2 ngày.</p>'; return; }
  $("#kpis").innerHTML = [
    card("Số ngày", k.days), card(`Giá đầu kỳ (${name})`, nf0.format(k.first)), card("Giá cuối kỳ", nf0.format(k.last)),
    card("Thay đổi cả kỳ", pct(k.change, true), k.change >= 0 ? "up" : "down"),
    card("Cao nhất", `${nf0.format(k.max)} <small>(${dmy(k.max_date)})</small>`),
    card("Thấp nhất", `${nf0.format(k.min)} <small>(${dmy(k.min_date)})</small>`),
    card("Giá trung bình", nf0.format(k.mean)), card("Độ biến động (độ lệch chuẩn % ngày)", pct(k.vol)),
    card("Ngày tăng / giảm", `${k.up} / ${k.down}`),
    card("Tăng mạnh nhất ngày", pct(k.best, true), "up"), card("Giảm mạnh nhất ngày", pct(k.worst, true), "down"),
    card("Biên độ trong ngày (TB)", pct(k.mean_range)),
  ].join("");
}
function renderTable() {
  $("#cap").textContent = "% thay đổi tính theo: " + $("#metric").selectedOptions[0].text;
  $("#tbl tbody").innerHTML = data.table.map((r) =>
    `<tr><td>${dmy(r.date)}</td><td>${nf0.format(r.open)}</td><td>${nf0.format(r.high)}</td><td>${nf0.format(r.low)}</td>` +
    `<td>${nf0.format(r.close)}</td><td>${nf0.format(r.mean)}</td>` +
    `<td class="${r.ret == null ? "" : r.ret > 0 ? "up" : r.ret < 0 ? "down" : ""}">${pct(r.ret, true)}</td><td>${pct(r.range)}</td></tr>`).join("") ||
    '<tr><td colspan="8">Không có dòng nào thỏa bộ lọc.</td></tr>';
  $("#pageinfo").textContent = `Trang ${data.page} / ${data.pages} (${data.total} dòng)`;
  $("#prev").disabled = data.page <= 1; $("#next").disabled = data.page >= data.pages;
}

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
const M = { l: 62, r: 14, t: 14, b: 40 };
const KINDS_TIME = ["candle", "line", "ret", "range"];
let L = null;   // bố cục hiện tại để xử lý hover

function axes(g, w, h, y, fmt) {
  g.font = "12px " + css("--body"); g.fillStyle = css("--muted"); g.strokeStyle = css("--rule"); g.lineWidth = 1;
  g.textAlign = "right"; g.textBaseline = "middle"; g.setLineDash([2, 3]);
  for (let v = y.lo; v <= y.hi + y.step / 2; v += y.step) {
    const py = M.t + (1 - (v - y.lo) / (y.hi - y.lo)) * (h - M.t - M.b);
    g.beginPath(); g.moveTo(M.l, py); g.lineTo(w - M.r, py); g.stroke();
    g.fillText(fmt(v), M.l - 6, py);
  }
  g.setLineDash([]);
}
function xLabels(g, w, h, labels, centered) {
  const n = labels.length, W = w - M.l - M.r, k = Math.min(6, n);
  g.fillStyle = css("--muted"); g.textAlign = "center"; g.textBaseline = "top";
  for (let t = 0; t < k; t++) {
    const i = k === 1 ? 0 : Math.round((t * (n - 1)) / (k - 1));
    g.fillText(labels[i], M.l + ((i + (centered ? 0.5 : 0)) / n) * W, h - M.b + 8);
  }
}
function path(g, pts, color, lw = 1.8) {
  g.beginPath(); g.strokeStyle = color; g.lineWidth = lw; g.lineJoin = "round"; let pen = false;
  for (const p of pts) { if (p == null) { pen = false; continue; } pen ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]); pen = true; }
  g.stroke();
}
function message(g, w, h, t) { g.fillStyle = css("--muted"); g.font = "14px " + css("--body"); g.textAlign = "center"; g.fillText(t, w / 2, h / 2); }

function drawChart() {
  if (!data) return;
  const { g, w, h } = fit($("#chart"));
  g.clearRect(0, 0, w, h);
  const s = data.series, n = s.date.length, kind = $("#kind").value, W = w - M.l - M.r, H = h - M.t - M.b;
  L = null;
  if (n < 2) { message(g, w, h, "Hãy chọn khoảng thời gian có ít nhất 2 ngày."); return; }
  const accent = css("--accent"), valid = (a) => a.filter((v) => v != null);
  const X = (i) => M.l + ((i + 0.5) / n) * W;
  const lbls = s.date.map((d) => (n > 120 ? d.slice(5, 7) + "/" + d.slice(2, 4) : d.slice(8, 10) + "/" + d.slice(5, 7)));
  let Y = null, yr = null;
  const mk = (min, max) => { yr = nice(min, max); Y = (v) => M.t + (1 - (v - yr.lo) / (yr.hi - yr.lo)) * H; };

  if (kind === "candle" || kind === "line") {
    mk(Math.min(...valid(s.low)), Math.max(...valid(s.high)));
    axes(g, w, h, yr, (v) => nf0.format(v)); xLabels(g, w, h, lbls, true);
    if (kind === "candle") {
      const bw = Math.max(1, (W / n) * 0.7);
      for (let i = 0; i < n; i++) {
        const up = s.close[i] >= s.open[i], c = up ? UP : DOWN;
        g.strokeStyle = c; g.fillStyle = c; g.lineWidth = 1;
        g.beginPath(); g.moveTo(X(i), Y(s.high[i])); g.lineTo(X(i), Y(s.low[i])); g.stroke();
        const y0 = Y(Math.max(s.open[i], s.close[i])), y1 = Y(Math.min(s.open[i], s.close[i]));
        g.fillRect(X(i) - bw / 2, y0, bw, Math.max(1, y1 - y0));
      }
    } else {
      g.beginPath(); g.fillStyle = accent; g.globalAlpha = 0.18;
      for (let i = 0; i < n; i++) g[i ? "lineTo" : "moveTo"](X(i), Y(s.high[i]));
      for (let i = n - 1; i >= 0; i--) g.lineTo(X(i), Y(s.low[i]));
      g.fill(); g.globalAlpha = 1;
      path(g, s.price.map((v, i) => (v == null ? null : [X(i), Y(v)])), accent);
    }
    if ($("#maOn").checked) path(g, s.ma.map((v, i) => (v == null ? null : [X(i), Y(v)])), MA, 2);
    if ($("#ext").checked) {
      const pv = valid(s.price), hi = s.price.indexOf(Math.max(...pv)), lo = s.price.indexOf(Math.min(...pv));
      [[hi, UP, "Đỉnh", -10], [lo, DOWN, "Đáy", 16]].forEach(([i, c, t, dy]) => {
        g.beginPath(); g.fillStyle = c; g.arc(X(i), Y(s.price[i]), 4.5, 0, 7); g.fill();
        g.textAlign = i > n * 0.8 ? "right" : "left"; g.textBaseline = "middle"; g.font = "600 12px " + css("--body");
        g.fillText(`${t} ${nf0.format(s.price[i])}`, X(i) + (g.textAlign === "left" ? 8 : -8), Y(s.price[i]) + dy);
      });
    }
  } else if (kind === "ret") {
    const r = valid(s.ret); mk(Math.min(0, ...r), Math.max(0, ...r));
    axes(g, w, h, yr, (v) => v.toFixed(0) + "%"); xLabels(g, w, h, lbls, true);
    const bw = Math.max(1, (W / n) * 0.75), y0 = Y(0);
    s.ret.forEach((v, i) => { if (v == null) return; g.fillStyle = v >= 0 ? UP : DOWN; g.fillRect(X(i) - bw / 2, Math.min(y0, Y(v)), bw, Math.abs(Y(v) - y0)); });
    g.strokeStyle = css("--ink"); g.beginPath(); g.moveTo(M.l, y0); g.lineTo(w - M.r, y0); g.stroke();
  } else if (kind === "range") {
    mk(0, Math.max(...s.range)); axes(g, w, h, yr, (v) => v.toFixed(0) + "%"); xLabels(g, w, h, lbls, true);
    g.beginPath(); g.fillStyle = "#f59e0b"; g.globalAlpha = 0.3; g.moveTo(X(0), Y(0));
    s.range.forEach((v, i) => g.lineTo(X(i), Y(v))); g.lineTo(X(n - 1), Y(0)); g.fill(); g.globalAlpha = 1;
    path(g, s.range.map((v, i) => [X(i), Y(v)]), "#f59e0b", 1.5);
    const m = s.range.reduce((a, b) => a + b, 0) / n;
    g.setLineDash([5, 4]); path(g, [[M.l, Y(m)], [w - M.r, Y(m)]], css("--ink"), 1); g.setLineDash([]);
    g.fillStyle = css("--ink"); g.textAlign = "right"; g.fillText("Trung bình " + pct(m), w - M.r - 4, Y(m) - 8);
  } else if (kind === "hist") {
    const r = valid(s.ret), bins = 25, lo = Math.min(...r), hi = Math.max(...r), bwid = (hi - lo) / bins || 1;
    const cnt = Array(bins).fill(0); r.forEach((v) => { cnt[Math.min(bins - 1, Math.floor((v - lo) / bwid))]++; });
    mk(0, Math.max(...cnt));
    axes(g, w, h, yr, (v) => String(Math.round(v)));
    const bx = (v) => M.l + ((v - lo) / (hi - lo || 1)) * W, bpx = W / bins;
    cnt.forEach((c, i) => { g.fillStyle = accent; g.globalAlpha = 0.75; g.fillRect(M.l + i * bpx + 1, Y(c), bpx - 2, Y(0) - Y(c)); });
    g.globalAlpha = 1; g.fillStyle = css("--muted"); g.textAlign = "center"; g.textBaseline = "top";
    for (let t = 0; t <= 5; t++) { const v = lo + ((hi - lo) * t) / 5; g.fillText(v.toFixed(1).replace(".", ",") + "%", bx(v), h - M.b + 8); }
    const mean = r.reduce((a, b) => a + b, 0) / r.length;
    g.setLineDash([5, 4]); path(g, [[bx(mean), M.t], [bx(mean), h - M.b]], css("--ink"), 1.2); g.setLineDash([]);
    g.fillStyle = css("--ink"); g.textAlign = "left"; g.fillText("Trung bình " + pct(mean, true), bx(mean) + 6, M.t + 8);
  } else {
    const mo = data.monthly; mk(0, Math.max(...mo.map((m) => m.std || 0)));
    axes(g, w, h, yr, (v) => v.toFixed(1).replace(".", ",") + "%");
    const bpx = W / mo.length;
    mo.forEach((m, i) => {
      g.fillStyle = accent; g.globalAlpha = 0.8; const x = M.l + i * bpx + bpx * 0.15;
      if (m.std != null) g.fillRect(x, Y(m.std), bpx * 0.7, Y(0) - Y(m.std)); g.globalAlpha = 1;
      g.fillStyle = css("--muted"); g.textAlign = "center"; g.textBaseline = "top";
      g.fillText(m.month.slice(5) + "/" + m.month.slice(2, 4), x + bpx * 0.35, h - M.b + 8);
    });
    L = { month: true, bpx };
  }
  if (!L) L = { n, W, X };
  if (hover != null && KINDS_TIME.includes(kind)) {   // đường dóng khi rê chuột
    g.setLineDash([3, 3]); path(g, [[X(hover), M.t], [X(hover), h - M.b]], css("--muted"), 1); g.setLineDash([]);
  }
}

function hoverText(i) {
  const s = data.series;
  return `${dmy(s.date[i])} · Mở ${nf0.format(s.open[i])} · Cao ${nf0.format(s.high[i])} · Thấp ${nf0.format(s.low[i])} · Đóng ${nf0.format(s.close[i])}` +
    ` · ${$("#metric").selectedOptions[0].text} ${nf0.format(s.price[i])}` + (s.ma[i] != null ? ` · MA ${nf0.format(s.ma[i])}` : "") +
    ` · % thay đổi ${pct(s.ret[i], true)} · Biên độ ${pct(s.range[i])}`;
}
$("#chart").addEventListener("mousemove", (e) => {
  if (!data || !L) return;
  const r = e.currentTarget.getBoundingClientRect(), x = e.clientX - r.left, kind = $("#kind").value;
  if (L.month) {
    const i = Math.floor((x - M.l) / L.bpx), m = data.monthly[i];
    $("#hover").textContent = m ? `${m.month.slice(5)}/${m.month.slice(0, 4)} · ${m.n} ngày · độ biến động ${pct(m.std)} · % thay đổi TB ${pct(m.mean, true)}` : "";
    return;
  }
  if (!KINDS_TIME.includes(kind)) return;
  const i = Math.max(0, Math.min(L.n - 1, Math.floor(((x - M.l) / L.W) * L.n)));
  if (i !== hover) { hover = i; $("#hover").textContent = hoverText(i); drawChart(); }
});
$("#chart").addEventListener("mouseleave", () => { hover = null; drawChart(); });
window.addEventListener("resize", () => drawChart());

/* ---------- điều khiển ---------- */
function setRange(daysBack) {
  const end = meta.end, from = daysBack ? day(end, -(daysBack - 1) * 864e5) : meta.start;
  $("#from").value = from < meta.start ? meta.start : from; $("#to").value = end;
}
function normalizeDates() {
  if ($("#from").value > $("#to").value) { const t = $("#from").value; $("#from").value = $("#to").value; $("#to").value = t; }
}
function reset() {
  setRange(0);
  $("#metric").value = "close"; $("#kind").value = "candle"; $("#maOn").checked = true; $("#ext").checked = true; $("#ma").value = 20;
  $("#filter").value = "all"; $("#sort").value = "date_asc"; $("#per").value = "10";
  refresh();
}
document.querySelectorAll("[data-days]").forEach((b) => (b.onclick = () => { setRange(Number(b.dataset.days)); refresh(); }));
["from", "to"].forEach((i) => $("#" + i).addEventListener("change", () => { normalizeDates(); refresh(); }));
["metric", "filter", "sort", "per", "ma"].forEach((i) => $("#" + i).addEventListener("change", () => refresh()));
["kind", "maOn", "ext"].forEach((i) => $("#" + i).addEventListener("change", drawChart));
$("#refresh").onclick = () => refresh(false);
$("#reset").onclick = reset;
$("#prev").onclick = () => { page--; refresh(false); };
$("#next").onclick = () => { page++; refresh(false); };

fetch(API_BASE + "/api/meta").then((r) => r.json()).then((m) => {
  meta = m;
  ["from", "to"].forEach((i) => { $("#" + i).min = m.start; $("#" + i).max = m.end; });
  setRange(0); refresh();
}).catch(() => { $("#kpis").innerHTML = '<p class="warn">Không tải được dữ liệu.</p>'; });
