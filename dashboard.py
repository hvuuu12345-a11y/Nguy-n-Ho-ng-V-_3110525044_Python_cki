"""Bài 2 - Bảng điều khiển phân tích biến động giá cổ phiếu bằng IpyWidgets.  (TỆP NỘP BÀI)

Ba module:
    1. Bộ lọc và nút điều khiển: khoảng thời gian, chỉ tiêu giá, loại biểu đồ, MA, lọc/sắp xếp/phân trang bảng,
       nút Cập nhật / Đặt lại / Xuất CSV.
    2. Bảng số liệu: các chỉ số tổng quan và bảng dữ liệu theo ngày.
    3. Biểu đồ: nến, đường giá, % thay đổi, phân bố % thay đổi, biên độ trong ngày, biến động theo tháng.

Cách dùng (trong Jupyter hoặc VS Code Interactive Window):
    from dashboard import show
    show()
hoặc mở tệp này và chọn "Run Current File in Interactive Window".

Phần tính toán nằm trong stock.py (dùng chung với trang web app.py).
"""
from __future__ import annotations

import base64

import numpy as np

import stock

UP, DOWN = "#16a34a", "#dc2626"
TABLE_COLS = ["Ngày", "Mở cửa", "Cao nhất", "Thấp nhất", "Đóng cửa", "Trung bình", "% thay đổi", "Biên độ %"]
CHARTS = ["Nến + MA", "Đường giá", "% thay đổi hàng ngày", "Phân bố % thay đổi",
          "Biên độ dao động trong ngày", "Biến động theo tháng"]
SORT_LABELS = {"Ngày tăng dần": "date_asc", "Ngày giảm dần": "date_desc", "% thay đổi lớn nhất": "ret_desc",
               "% thay đổi nhỏ nhất": "ret_asc", "Biên độ lớn nhất": "range_desc"}
FILTER_LABELS = {"Tất cả ngày": "all", "Chỉ ngày tăng": "up", "Chỉ ngày giảm": "down"}


def build_dashboard(raw: np.ndarray | None = None):
    """Dựng bảng điều khiển và trả về widget gốc (VBox)."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd
    import seaborn as sns
    import ipywidgets as widgets
    from IPython.display import HTML, clear_output, display

    sns.set_theme(style="whitegrid")
    d = stock.build(stock.load() if raw is None else raw)
    n = len(d["date"])
    state = {"page": 0, "busy": False}

    # ===== Module 1: bộ lọc và nút điều khiển =====
    style, full = {"description_width": "130px"}, widgets.Layout(width="98%")
    w_range = widgets.SelectionRangeSlider(
        options=[(str(x), i) for i, x in enumerate(d["date"])], index=(0, n - 1),
        description="Khoảng thời gian", style=style, layout=full)
    w_quick = widgets.ToggleButtons(options=["30 ngày", "90 ngày", "180 ngày", "Tất cả"], value="Tất cả",
                                    description="Chọn nhanh", style={"description_width": "130px", "button_width": "90px"})
    w_metric = widgets.Dropdown(options=[(v, k) for k, v in stock.METRICS.items()], value="close",
                                description="Chỉ tiêu giá", style=style)
    w_chart = widgets.Dropdown(options=CHARTS, value=CHARTS[0], description="Loại biểu đồ", style=style)
    w_ma_on = widgets.Checkbox(value=True, description="Hiện đường MA", indent=False)
    w_ma = widgets.IntSlider(value=20, min=2, max=60, description="Chu kỳ MA (ngày)", style=style, continuous_update=False)
    w_ext = widgets.Checkbox(value=True, description="Đánh dấu đỉnh / đáy", indent=False)
    w_filter = widgets.Dropdown(options=list(FILTER_LABELS), description="Lọc bảng", style=style)
    w_sort = widgets.Dropdown(options=list(SORT_LABELS), description="Sắp xếp bảng", style=style)
    w_rows = widgets.Dropdown(options=[10, 20, 50], value=10, description="Số dòng / trang", style=style)
    b_refresh = widgets.Button(description="Cập nhật", icon="refresh", button_style="primary")
    b_reset = widgets.Button(description="Đặt lại", icon="undo", button_style="warning")
    b_export = widgets.Button(description="Xuất CSV", icon="download", button_style="success")
    dl_link = widgets.HTML("")
    module1 = widgets.VBox([
        w_range, w_quick,
        widgets.HBox([widgets.VBox([w_metric, w_chart, widgets.HBox([w_ma_on, w_ext]), w_ma]),
                      widgets.VBox([w_filter, w_sort, w_rows])],
                     layout=widgets.Layout(justify_content="space-between", width="98%")),
        widgets.HBox([b_refresh, b_reset, b_export, dl_link]),
    ])

    # ===== Module 2: bảng số liệu =====
    out_kpi, out_table = widgets.Output(), widgets.Output()
    b_prev = widgets.Button(description="◀ Trước", layout=widgets.Layout(width="90px"))
    b_next = widgets.Button(description="Sau ▶", layout=widgets.Layout(width="90px"))
    page_lbl = widgets.HTML("")
    module2 = widgets.VBox([out_kpi, out_table, widgets.HBox([b_prev, b_next, page_lbl])])

    # ===== Module 3: biểu đồ =====
    out_chart = widgets.Output()
    module3 = widgets.VBox([out_chart])

    def get_query(all_rows=False):
        i0, i1 = w_range.value
        return stock.query(d, i0, i1, w_metric.value, w_ma.value, FILTER_LABELS[w_filter.value],
                           SORT_LABELS[w_sort.value], state["page"] + 1, w_rows.value, all_rows)

    def series_frame(q):
        s = q["series"]
        f = pd.DataFrame({k: pd.Series(v, dtype=float) for k, v in s.items() if k != "date"})
        f.insert(0, "Ngày", pd.to_datetime(s["date"]))
        return f

    def card(label, value, color=None):
        c = f"color:{color};" if color else ""
        return (f'<div style="flex:1;min-width:150px;margin:4px;padding:8px 12px;border-radius:8px;'
                f'background:rgba(128,128,128,.12)"><div style="font-size:12px;opacity:.75">{label}</div>'
                f'<div style="font-size:18px;font-weight:600;{c}">{value}</div></div>')

    def render_kpi(q):
        out_kpi.clear_output()
        with out_kpi:
            k = q["kpis"]
            if k is None:
                display(HTML("<i>Hãy chọn khoảng thời gian có ít nhất 2 ngày.</i>")); return
            cc = UP if k["change"] >= 0 else DOWN
            cards = [card("Số ngày", k["days"]), card(f"Giá đầu kỳ ({stock.METRICS[q['metric']]})", f"{k['first']:,.0f}"),
                     card("Giá cuối kỳ", f"{k['last']:,.0f}"), card("Thay đổi cả kỳ", f"{k['change']:+.2f}%", cc),
                     card("Cao nhất", f"{k['max']:,.0f} <small>({k['max_date']})</small>"),
                     card("Thấp nhất", f"{k['min']:,.0f} <small>({k['min_date']})</small>"),
                     card("Giá trung bình", f"{k['mean']:,.0f}"),
                     card("Độ biến động (độ lệch chuẩn % ngày)", f"{k['vol']:.2f}%" if k["vol"] is not None else "–"),
                     card("Ngày tăng / giảm", f"{k['up']} / {k['down']}"),
                     card("Tăng mạnh nhất ngày", f"{k['best']:+.2f}%" if k["best"] is not None else "–", UP),
                     card("Giảm mạnh nhất ngày", f"{k['worst']:+.2f}%" if k["worst"] is not None else "–", DOWN),
                     card("Biên độ trong ngày (TB)", f"{k['mean_range']:.2f}%")]
            display(HTML('<div style="display:flex;flex-wrap:wrap">' + "".join(cards) + "</div>"))

    def render_table(q):
        t = pd.DataFrame(q["table"])
        if len(t):
            t = t.rename(columns={"date": "Ngày", "open": "Mở cửa", "high": "Cao nhất", "low": "Thấp nhất",
                                  "close": "Đóng cửa", "mean": "Trung bình", "ret": "% thay đổi", "range": "Biên độ %"})[TABLE_COLS]
            t["Ngày"] = pd.to_datetime(t["Ngày"])
        else:
            t = pd.DataFrame(columns=TABLE_COLS)
        color = lambda v: "" if pd.isna(v) else f'color:{UP if v > 0 else DOWN if v < 0 else "gray"};font-weight:600'
        sty = (t.style.hide(axis="index")
               .format({"Ngày": lambda x: x.strftime("%d/%m/%Y"), "Mở cửa": "{:,.0f}", "Cao nhất": "{:,.0f}",
                        "Thấp nhất": "{:,.0f}", "Đóng cửa": "{:,.0f}", "Trung bình": "{:,.0f}",
                        "% thay đổi": "{:+.2f}%", "Biên độ %": "{:.2f}%"}, na_rep="–")
               .set_caption(f"% thay đổi tính theo: {stock.METRICS[q['metric']]}"))
        sty = (sty.map if hasattr(sty, "map") else sty.applymap)(color, subset=["% thay đổi"])
        out_table.clear_output()
        with out_table:
            display(sty)
        state["page"] = q["page"] - 1
        page_lbl.value = f'&nbsp; Trang <b>{q["page"]}</b> / {q["pages"]} &nbsp;({q["total"]} dòng)'
        b_prev.disabled = q["page"] <= 1
        b_next.disabled = q["page"] >= q["pages"]

    def render_chart(q):
        out_chart.clear_output(wait=True)
        with out_chart:
            f = series_frame(q)
            if len(f) < 2:
                display(HTML("<i>Hãy chọn khoảng thời gian có ít nhất 2 ngày.</i>")); return
            kind, m = w_chart.value, stock.METRICS[q["metric"]]
            fig, ax = plt.subplots(figsize=(11, 5))
            if kind == "Nến + MA":
                up = f["close"] >= f["open"]
                col = np.where(up, UP, DOWN)
                ax.vlines(f["Ngày"], f["low"], f["high"], color=col, lw=1)
                ax.bar(f["Ngày"], (f["close"] - f["open"]).abs().clip(lower=8),
                       bottom=np.minimum(f["close"], f["open"]), color=col, width=.7)
                ax.set_title("Biểu đồ nến (xanh: đóng ≥ mở, đỏ: đóng < mở)")
            elif kind == "Đường giá":
                ax.fill_between(f["Ngày"], f["low"], f["high"], alpha=.18, label="Vùng Thấp–Cao trong ngày")
                ax.plot(f["Ngày"], f["price"], lw=1.8, label=m)
                ax.set_title(f"Diễn biến giá ({m})")
            elif kind == "% thay đổi hàng ngày":
                ax.bar(f["Ngày"], f["ret"], color=np.where(f["ret"].fillna(0) >= 0, UP, DOWN), width=.8)
                ax.axhline(0, color="k", lw=.8); ax.set_title(f"% thay đổi theo ngày ({m})"); ax.set_ylabel("%")
            elif kind == "Phân bố % thay đổi":
                r = f["ret"].dropna()
                sns.histplot(r, kde=True, bins=25, ax=ax, color="C0")
                ax.axvline(r.mean(), color="k", ls="--", label=f"Trung bình {r.mean():+.2f}%")
                ax.set_title(f"Phân bố % thay đổi hàng ngày (độ lệch chuẩn {r.std():.2f}%)"); ax.set_xlabel("%")
            elif kind == "Biên độ dao động trong ngày":
                ax.fill_between(f["Ngày"], f["range"], alpha=.35, color="C1")
                ax.plot(f["Ngày"], f["range"], color="C1", lw=1.2)
                ax.axhline(f["range"].mean(), color="k", ls="--", label=f"Trung bình {f['range'].mean():.2f}%")
                ax.set_title("Biên độ (Cao − Thấp) / Thấp trong ngày"); ax.set_ylabel("%")
            else:
                mo = pd.DataFrame(q["monthly"])
                ax.bar(mo["month"], mo["std"], color="C0")
                ax.tick_params(axis="x", rotation=60)
                ax.set_title("Độ biến động theo tháng (độ lệch chuẩn % thay đổi ngày)"); ax.set_ylabel("%")
            if kind in ("Nến + MA", "Đường giá"):
                if w_ma_on.value:
                    ax.plot(f["Ngày"], f["ma"], color="purple", lw=2, label=f"MA{w_ma.value} ({m})")
                if w_ext.value:
                    for idx, c, txt in ((f["price"].idxmax(), UP, "Đỉnh"), (f["price"].idxmin(), DOWN, "Đáy")):
                        x, y = f.loc[idx, "Ngày"], f.loc[idx, "price"]
                        ax.scatter([x], [y], color=c, zorder=5, s=45)
                        ax.annotate(f"{txt} {y:,.0f}", (x, y), xytext=(6, 8 if txt == "Đỉnh" else -16),
                                    textcoords="offset points", color=c, fontsize=9, fontweight="bold")
                ax.set_ylabel("Giá"); ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
            if kind not in ("Phân bố % thay đổi", "Biến động theo tháng"):
                loc = mdates.AutoDateLocator()
                ax.xaxis.set_major_locator(loc); ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
            if ax.get_legend_handles_labels()[0]:
                ax.legend(loc="best")
            plt.tight_layout(); plt.show()

    def refresh(_=None, reset_page=True):
        if state["busy"]:
            return
        if reset_page:
            state["page"] = 0
        q = get_query()
        render_kpi(q); render_table(q); render_chart(q)

    def on_quick(change):
        if change["new"] is None or state["busy"]:
            return
        k = {"30 ngày": 30, "90 ngày": 90, "180 ngày": 180, "Tất cả": n}[change["new"]]
        state["busy"] = True
        w_range.index = (max(0, n - k), n - 1)
        state["busy"] = False
        refresh()

    def on_range(change):
        if state["busy"]:
            return
        state["busy"] = True
        w_quick.value = None            # kéo thanh trượt thì bỏ chọn nút "chọn nhanh"
        state["busy"] = False
        refresh()

    def on_reset(_):
        state["busy"] = True
        w_range.index = (0, n - 1); w_quick.value = "Tất cả"
        w_metric.value = "close"; w_chart.value = CHARTS[0]
        w_ma_on.value = True; w_ext.value = True; w_ma.value = 20
        w_filter.value = "Tất cả ngày"; w_sort.value = "Ngày tăng dần"; w_rows.value = 10
        dl_link.value = ""
        state["busy"] = False
        refresh()

    def on_export(_):
        q = get_query(all_rows=True)
        lines = ["Ngày,Mở cửa,Cao nhất,Thấp nhất,Đóng cửa,Trung bình,% thay đổi,Biên độ %"]
        for r in q["table"]:
            lines.append(",".join([r["date"]] + [f"{r[k]:.2f}" for k in ("open", "high", "low", "close", "mean")]
                                  + ["" if r["ret"] is None else f"{r['ret']:.2f}", f"{r['range']:.2f}"]))
        b64 = base64.b64encode(("\n".join(lines) + "\n").encode("utf-8-sig")).decode()
        dl_link.value = (f'&nbsp;<a download="abc_loc.csv" href="data:text/csv;base64,{b64}" '
                         f'style="font-weight:600">⬇ Tải {len(q["table"])} dòng (CSV)</a>')

    def page_move(step):
        def _f(_):
            state["page"] += step
            q = get_query()
            render_table(q)
        return _f

    w_range.observe(on_range, names="value")
    w_quick.observe(on_quick, names="value")
    for w in (w_metric, w_chart, w_ma_on, w_ma, w_ext, w_filter, w_sort, w_rows):
        w.observe(refresh, names="value")
    b_refresh.on_click(refresh); b_reset.on_click(on_reset); b_export.on_click(on_export)
    b_prev.on_click(page_move(-1)); b_next.on_click(page_move(+1))

    def section(title, body):
        return widgets.VBox([widgets.HTML(f'<h3 style="margin:14px 0 4px">{title}</h3>'), body])

    dash = widgets.VBox([
        widgets.HTML('<h2 style="margin:0">Bảng điều khiển phân tích biến động giá cổ phiếu ABC</h2>'),
        section("1. Bộ lọc và nút điều khiển", module1),
        section("2. Bảng số liệu", module2),
        section("3. Biểu đồ", module3),
    ])
    dash.refresh = refresh          # để gọi lại / kiểm thử
    dash.parts = dict(range=w_range, quick=w_quick, metric=w_metric, chart=w_chart, ma_on=w_ma_on, ma=w_ma,
                      ext=w_ext, filter=w_filter, sort=w_sort, rows=w_rows, refresh=b_refresh, reset=b_reset,
                      export=b_export, prev=b_prev, next=b_next, link=dl_link, state=state)
    refresh()
    return dash


def show() -> None:
    """Hiển thị bảng điều khiển trong Jupyter / VS Code Interactive (không trả về gì để Jupyter không in lặp)."""
    from IPython.display import display
    display(build_dashboard())


if __name__ == "__main__":
    show()
