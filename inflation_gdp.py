"""Bài 4 - Lạm phát ở Việt Nam trong mối liên hệ với tăng trưởng GDP (seaborn).  (TỆP NỘP BÀI)

Dữ liệu
-------
    data/vietnam_gdp_growth_1985_2024.csv   tăng trưởng GDP (%), 1985-2024
    data/vietnam_inflation_1996_2024.csv    lạm phát (%), 1996-2024
Hai chỉ tiêu chỉ trùng nhau trong 1996-2024 (29 năm); phần tương quan dùng khoảng này.

Phân tích
---------
    - Thống kê mô tả, hệ số tương quan Pearson / Spearman, hồi quy đơn giản GDP ~ lạm phát.
    - Tương quan có độ trễ: r(k) = corr( GDP năm t , lạm phát năm t+k ), k = -2 ... 2.
    - So sánh theo giai đoạn và giữa nhóm năm lạm phát cao / thấp.

Chạy:
    python inflation_gdp.py                 # in kết quả và vẽ biểu đồ seaborn vào static/img/bai4/
    python inflation_gdp.py --no-figures    # chỉ in kết quả (không cần matplotlib / seaborn / pandas)

Phần tính toán chỉ dùng numpy, dùng chung với trang web app.py.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).parent / "data"
GDP_FILE = DATA_DIR / "vietnam_gdp_growth_1985_2024.csv"
INFL_FILE = DATA_DIR / "vietnam_inflation_1996_2024.csv"

PERIODS = [(1996, 2000), (2001, 2007), (2008, 2011), (2012, 2019), (2020, 2024)]
LAGS = (-2, -1, 0, 1, 2)


def _read(path: Path) -> tuple[np.ndarray, np.ndarray]:
    a = np.genfromtxt(path, delimiter=",", skip_header=1)
    if a.ndim != 2 or a.shape[1] != 2 or not np.isfinite(a).all():
        raise ValueError(f"Tệp {path.name} không hợp lệ")
    years = a[:, 0].astype(int)
    if (np.diff(years) != 1).any():
        raise ValueError(f"Năm trong {path.name} không liên tục")
    return years, a[:, 1]


def load(gdp_file: Path = GDP_FILE, infl_file: Path = INFL_FILE) -> dict:
    """Đọc hai tệp. `gdp_all` là chuỗi GDP đầy đủ; `year`, `gdp`, `infl` là phần chung của hai chuỗi."""
    gy, gv = _read(gdp_file)
    iy, iv = _read(infl_file)
    common = np.intersect1d(gy, iy)
    return {"gdp_all_year": gy, "gdp_all": gv, "year": common,
            "gdp": gv[np.isin(gy, common)], "infl": iv[np.isin(iy, common)]}


def pearson(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std() == 0 or y.std() == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def rank(x) -> np.ndarray:
    """Hạng trung bình (xử lý đồng hạng), bắt đầu từ 1."""
    x = np.asarray(x, float)
    order = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[order] = np.arange(1, len(x) + 1)
    for v in np.unique(x):
        m = x == v
        if m.sum() > 1:
            r[m] = r[m].mean()
    return r


def spearman(x, y) -> float:
    return pearson(rank(x), rank(y))


def lag_corr(gdp, infl, lags=LAGS) -> list[dict]:
    """r(k) = corr(GDP năm t, lạm phát năm t+k). k > 0: lạm phát các năm sau; k < 0: các năm trước."""
    g, i, n = np.asarray(gdp, float), np.asarray(infl, float), len(gdp)
    out = []
    for k in lags:
        a, b = (g[: n - k], i[k:]) if k >= 0 else (g[-k:], i[: n + k])
        out.append({"k": int(k), "r": pearson(a, b)})
    return out


def period_stats(year, gdp, infl, periods=PERIODS) -> list[dict]:
    out = []
    for a, b in periods:
        m = (year >= a) & (year <= b)
        if m.any():
            out.append({"from": a, "to": b, "n": int(m.sum()),
                        "gdp_mean": float(gdp[m].mean()), "gdp_min": float(gdp[m].min()), "gdp_max": float(gdp[m].max()),
                        "infl_mean": float(infl[m].mean()), "infl_min": float(infl[m].min()), "infl_max": float(infl[m].max())})
    return out


def compare_groups(year, gdp, infl, threshold: float = 9.0) -> dict:
    """GDP trung bình của các năm lạm phát >= ngưỡng so với các năm còn lại."""
    hi = infl >= threshold
    def part(m):
        return {"n": int(m.sum()), "years": year[m].tolist(), "gdp_mean": float(gdp[m].mean()) if m.any() else None}
    return {"threshold": float(threshold), "high": part(hi), "low": part(~hi)}


def analyze(d: dict, year_from: int | None = None, year_to: int | None = None, threshold: float = 9.0) -> dict:
    """Mọi số liệu trang web cần cho khoảng năm [year_from, year_to] (nằm trong 1996-2024).

    Thống kê, tương quan, hồi quy tính trên khoảng đã chọn; chuỗi GDP 1985-2024 luôn được trả về đầy đủ để vẽ."""
    first, last = int(d["year"][0]), int(d["year"][-1])
    y0, y1 = sorted((int(first if year_from is None else year_from), int(last if year_to is None else year_to)))
    y0, y1 = max(y0, first), min(y1, last)
    if y0 > y1:                                   # khoảng nằm hẳn ngoài dữ liệu -> lấy toàn bộ
        y0, y1 = first, last
    m = (d["year"] >= y0) & (d["year"] <= y1)
    year, g, i = d["year"][m], d["gdp"][m], d["infl"][m]
    stats = {"n": int(len(year)), "gdp_mean": float(g.mean()), "gdp_std": float(g.std(ddof=1)) if len(g) > 1 else None,
             "infl_mean": float(i.mean()), "infl_std": float(i.std(ddof=1)) if len(i) > 1 else None,
             "pearson": pearson(g, i), "spearman": spearman(g, i)}
    if len(year) >= 3 and i.std() > 0:
        slope, icpt = np.polyfit(i, g, 1)
        stats.update(slope=float(slope), intercept=float(icpt), r2=float(pearson(g, i) ** 2))
    else:
        stats.update(slope=None, intercept=None, r2=None)
    clean = lambda v: None if v is None or not np.isfinite(v) else float(v)
    stats = {k: clean(v) if isinstance(v, float) else v for k, v in stats.items()}
    return {
        "from": y0, "to": y1, "year": year.tolist(), "gdp": g.tolist(), "infl": i.tolist(),
        "gdp_all_year": d["gdp_all_year"].tolist(), "gdp_all": d["gdp_all"].tolist(),   # GDP 1985-2024 để vẽ đầy đủ
        "stats": stats,
        "lags": [{"k": x["k"], "r": clean(x["r"])} for x in lag_corr(g, i)] if len(year) > 4 else [],
        "periods": period_stats(d["year"], d["gdp"], d["infl"]),
        "groups": compare_groups(year, g, i, threshold),
        "extremes": {"infl_max": {"year": int(year[np.argmax(i)]), "value": float(i.max())},
                     "infl_min": {"year": int(year[np.argmin(i)]), "value": float(i.min())},
                     "gdp_max": {"year": int(year[np.argmax(g)]), "value": float(g.max())},
                     "gdp_min": {"year": int(year[np.argmin(g)]), "value": float(g.min())}},
    }


# ----------------------------------------------------------------------------
# Biểu đồ seaborn (chỉ cần khi chạy python inflation_gdp.py)
# ----------------------------------------------------------------------------
def make_figures(d: dict, outdir: Path, threshold: float = 9.0) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    import seaborn as sns

    sns.set_theme(style="whitegrid")
    outdir.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame({"year": d["year"], "gdp": d["gdp"], "infl": d["infl"]})
    labels = [f"{a}–{b}" for a, b in PERIODS]
    df["giai_doan"] = pd.cut(df.year, [a - 1 for a, _ in PERIODS] + [PERIODS[-1][1]], labels=labels)
    full = pd.DataFrame({"year": d["gdp_all_year"], "gdp": d["gdp_all"]})
    paths = []

    def save(fig, name):
        p = outdir / name
        fig.savefig(p, dpi=110, bbox_inches="tight"); plt.close(fig); paths.append(p)

    fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
    sns.lineplot(data=full, x="year", y="gdp", marker="o", ax=ax[0])
    ax[0].axhline(full.gdp.mean(), ls="--", c="gray", label=f"Trung bình {full.gdp.mean():.1f}%")
    ax[0].set(title="Tăng trưởng GDP 1985–2024", xlabel="Năm", ylabel="%"); ax[0].legend()
    sns.lineplot(data=df, x="year", y="infl", marker="o", color="C3", ax=ax[1])
    ax[1].axhline(df.infl.mean(), ls="--", c="gray", label=f"Trung bình {df.infl.mean():.1f}%")
    ax[1].set(title="Lạm phát 1996–2024", xlabel="Năm", ylabel="%"); ax[1].legend()
    save(fig, "series.png")

    fig, ax1 = plt.subplots(figsize=(12, 4.8))
    sns.barplot(data=df, x="year", y="infl", color="C3", alpha=.55, ax=ax1)
    ax1.set_ylabel("Lạm phát (%)", color="C3"); ax1.set_xlabel("Năm"); ax1.tick_params(axis="x", rotation=90)
    ax2 = ax1.twinx(); sns.lineplot(x=np.arange(len(df)), y=df.gdp, marker="o", color="C0", ax=ax2)
    ax2.set_ylabel("Tăng trưởng GDP (%)", color="C0"); ax2.grid(False)
    ax1.set_title("Lạm phát (cột) và tăng trưởng GDP (đường), 1996–2024"); save(fig, "dual_axis.png")

    st = analyze(d)["stats"]
    fig, ax = plt.subplots(figsize=(6.5, 5))
    sns.scatterplot(data=df, x="infl", y="gdp", hue="giai_doan", s=80, ax=ax)
    sns.regplot(data=df, x="infl", y="gdp", scatter=False, color="gray", ax=ax)
    for _, r in df[(df.infl >= threshold) | (df.gdp < 4)].iterrows():
        ax.annotate(int(r.year), (r.infl, r.gdp), xytext=(5, 4), textcoords="offset points", fontsize=9)
    ax.set(title=f"GDP theo lạm phát (Pearson r = {st['pearson']:.2f})", xlabel="Lạm phát (%)", ylabel="Tăng trưởng GDP (%)")
    save(fig, "scatter.png")

    lags = pd.DataFrame(lag_corr(d["gdp"], d["infl"]))
    fig, ax = plt.subplots(figsize=(6, 4))
    sns.barplot(data=lags, x="k", y="r", color="C0", ax=ax); ax.axhline(0, c="k", lw=.8)
    ax.set(title="Tương quan GDP(t) với lạm phát(t+k)", xlabel="Độ trễ k (năm)", ylabel="Hệ số tương quan", ylim=(-.5, .5))
    save(fig, "lag_corr.png")

    m = df.melt(id_vars=["year", "giai_doan"], value_vars=["gdp", "infl"], var_name="chi_tieu", value_name="gia_tri")
    m["chi_tieu"] = m.chi_tieu.map({"gdp": "Tăng trưởng GDP", "infl": "Lạm phát"})
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
    sns.barplot(data=m, x="giai_doan", y="gia_tri", hue="chi_tieu", errorbar=None, ax=ax[0])
    ax[0].set(title="Trung bình theo giai đoạn", xlabel="", ylabel="%"); ax[0].legend(title="")
    sns.boxplot(data=m, x="giai_doan", y="gia_tri", hue="chi_tieu", ax=ax[1])
    ax[1].set(title="Phân bố theo giai đoạn", xlabel="", ylabel="%"); ax[1].legend(title="")
    save(fig, "periods.png")

    df["nhom"] = np.where(df.infl >= threshold, f"Lạm phát ≥ {threshold:g}%", f"Lạm phát < {threshold:g}%")
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    sns.boxplot(data=df, x="nhom", y="gdp", ax=ax); sns.stripplot(data=df, x="nhom", y="gdp", color="k", alpha=.6, ax=ax)
    ax.set(title="Tăng trưởng GDP theo mức lạm phát", xlabel="", ylabel="GDP (%)"); save(fig, "groups.png")
    return paths


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--threshold", type=float, default=9.0, help="ngưỡng lạm phát cao (%%)")
    ap.add_argument("--out", type=Path, default=Path("static/img/bai4"))
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args()

    d = load()
    r = analyze(d, threshold=a.threshold)
    s = r["stats"]
    print(f"GDP: {len(d['gdp_all'])} năm ({d['gdp_all_year'][0]}–{d['gdp_all_year'][-1]}) | lạm phát: {len(d['infl'])} năm | chung: {s['n']} năm")
    print(f"GDP TB {s['gdp_mean']:.2f}% (độ lệch chuẩn {s['gdp_std']:.2f}) | lạm phát TB {s['infl_mean']:.2f}% (độ lệch chuẩn {s['infl_std']:.2f})")
    print(f"Tương quan: Pearson {s['pearson']:.3f} | Spearman {s['spearman']:.3f} | hồi quy GDP = {s['intercept']:.2f} + {s['slope']:.3f}·lạm phát (R² = {s['r2']:.4f})")
    print("Tương quan có độ trễ r(k) = corr(GDP t, lạm phát t+k):", {x["k"]: round(x["r"], 3) for x in r["lags"]})
    print(f"\n{'Giai đoạn':<12}{'GDP TB':>8}{'(min–max)':>14}{'Lạm phát TB':>13}{'(min–max)':>16}")
    for p in r["periods"]:
        print(f"{p['from']}–{p['to']:<7}{p['gdp_mean']:>8.2f}{f'({p['gdp_min']}–{p['gdp_max']})':>14}"
              f"{p['infl_mean']:>13.2f}{f'({p['infl_min']}–{p['infl_max']})':>16}")
    g = r["groups"]
    print(f"\nNăm lạm phát ≥ {g['threshold']:g}%: {g['high']['years']} -> GDP TB {g['high']['gdp_mean']:.2f}% "
          f"| các năm còn lại ({g['low']['n']} năm): GDP TB {g['low']['gdp_mean']:.2f}%")
    if not a.no_figures:
        for p in make_figures(d, a.out, a.threshold):
            print("Đã lưu", p)


if __name__ == "__main__":
    main()
