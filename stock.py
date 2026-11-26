"""Bài 2 - Phân tích biến động giá của một mã cổ phiếu (lõi tính toán, chỉ dùng numpy).

Dữ liệu
-------
`data/abc-xx.csv` không có dòng tiêu đề và không có cột ngày: 365 dòng x 7 cột giá.
Trong mỗi dòng, giá cao nhất / giá thấp nhất không vượt 11/9 (nằm trong biên +-10% quanh một giá
tham chiếu), nên mỗi dòng được hiểu là MỘT NGÀY GIAO DỊCH và 7 cột là 7 MỨC GIÁ TRONG NGÀY:

    Mở cửa = cột 1,  Đóng cửa = cột 7,  Cao nhất / Thấp nhất / Trung bình = max / min / mean của 7 giá.

Vì dữ liệu không có ngày, ngày được gán liên tiếp từ START_DATE (giả định, sửa ở dưới nếu cần).

Dùng bởi:
    dashboard.py   bảng điều khiển ipywidgets (tệp nộp bài)
    app.py         trang web Flask
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

DATA_FILE = Path(__file__).parent / "data" / "abc-11.csv"
START_DATE = "2023-01-01"

METRICS = {"close": "Đóng cửa", "open": "Mở cửa", "high": "Cao nhất", "low": "Thấp nhất", "mean": "Trung bình"}
SORTS = ("date_asc", "date_desc", "ret_desc", "ret_asc", "range_desc")
FILTERS = ("all", "up", "down")


def load(path: Path | str = DATA_FILE) -> np.ndarray:
    """Đọc tệp giá (không tiêu đề). Trả về mảng (n_ngày, 7)."""
    raw = np.loadtxt(path, delimiter=",", ndmin=2)
    if raw.shape[1] < 2 or not np.isfinite(raw).all() or (raw <= 0).any():
        raise ValueError("Dữ liệu giá không hợp lệ (thiếu, không phải số hoặc <= 0)")
    return raw


def build(raw: np.ndarray, start: str = START_DATE) -> dict[str, np.ndarray]:
    """Suy ra các chỉ tiêu theo ngày từ các mức giá trong ngày."""
    hi, lo = raw.max(axis=1), raw.min(axis=1)
    return {
        "date": np.datetime64(start) + np.arange(len(raw)),
        "open": raw[:, 0], "high": hi, "low": lo, "close": raw[:, -1], "mean": raw.mean(axis=1),
        "range": (hi - lo) / lo * 100.0,
    }


def pct_change(x: np.ndarray) -> np.ndarray:
    """% thay đổi so với ngày trước (ngày đầu = NaN)."""
    r = np.full(len(x), np.nan)
    r[1:] = (x[1:] / x[:-1] - 1.0) * 100.0
    return r


def moving_average(x: np.ndarray, window: int) -> np.ndarray:
    """Trung bình động đơn giản; w-1 giá trị đầu là NaN."""
    out = np.full(len(x), np.nan)
    if 1 <= window <= len(x):
        c = np.cumsum(np.insert(x, 0, 0.0))
        out[window - 1:] = (c[window:] - c[:-window]) / window
    return out


def date_index(d: dict, text: str | None, default: int) -> int:
    """Đổi chuỗi ngày ISO thành chỉ số dòng (kẹp vào [0, n-1])."""
    n = len(d["date"])
    try:
        t = np.datetime64(text, "D")
        i = default if np.isnat(t) else int((t - d["date"][0]).astype(int))
    except (TypeError, ValueError):
        i = default
    return max(0, min(n - 1, i))


def _clean(a, nd: int = 2) -> list:
    """Mảng -> danh sách JSON hợp lệ (NaN -> None)."""
    return [None if not np.isfinite(v) else round(float(v), nd) for v in np.asarray(a, dtype=float)]


def kpis(price, ret, rng, dates) -> dict | None:
    """Các chỉ số tổng quan của khoảng đang chọn."""
    if len(price) < 2:
        return None
    r = ret[1:] if np.isnan(ret[0]) else ret
    r = r[np.isfinite(r)]
    hi, lo = int(np.argmax(price)), int(np.argmin(price))
    return {
        "days": int(len(price)), "first": float(price[0]), "last": float(price[-1]),
        "change": float((price[-1] / price[0] - 1) * 100), "max": float(price[hi]), "max_date": str(dates[hi]),
        "min": float(price[lo]), "min_date": str(dates[lo]), "mean": float(price.mean()),
        "vol": float(r.std(ddof=1)) if len(r) > 1 else None,
        "up": int((r > 0).sum()), "down": int((r < 0).sum()),
        "best": float(r.max()) if len(r) else None, "worst": float(r.min()) if len(r) else None,
        "mean_range": float(rng.mean()),
    }


def monthly(dates, ret) -> list[dict]:
    """Độ biến động (độ lệch chuẩn % ngày) và % thay đổi trung bình theo tháng."""
    months = dates.astype("datetime64[M]")
    out = []
    for m in np.unique(months):
        r = ret[months == m]
        r = r[np.isfinite(r)]
        out.append({"month": str(m), "n": int(len(r)), "mean": float(r.mean()) if len(r) else None,
                    "std": float(r.std(ddof=1)) if len(r) > 1 else None})
    return out


def query(d: dict, i0: int, i1: int, metric: str = "close", ma: int = 20, flt: str = "all",
          sort: str = "date_asc", page: int = 1, per: int = 10, all_rows: bool = False) -> dict:
    """Tính mọi thứ giao diện cần cho khoảng [i0, i1]: chuỗi vẽ biểu đồ, KPI, một trang của bảng."""
    if metric not in METRICS or sort not in SORTS or flt not in FILTERS:
        raise ValueError("tham số không hợp lệ")
    i0, i1 = sorted((int(i0), int(i1)))
    price = d[metric]
    ret = pct_change(price)                      # tính trên toàn chuỗi để ngày đầu khoảng vẫn có % thay đổi
    ma_s = moving_average(price, ma)
    sl = slice(i0, i1 + 1)
    idx = np.arange(i0, i1 + 1)
    r = ret[sl]
    keep = {"all": np.ones(len(idx), bool), "up": r > 0, "down": r < 0}[flt]
    rows = idx[keep]
    rr, rg = ret[rows], d["range"][rows]
    if sort == "date_desc":
        rows = rows[::-1]
    elif sort == "ret_desc":
        rows = rows[np.argsort(-np.where(np.isfinite(rr), rr, -np.inf), kind="stable")]
    elif sort == "ret_asc":
        rows = rows[np.argsort(np.where(np.isfinite(rr), rr, np.inf), kind="stable")]
    elif sort == "range_desc":
        rows = rows[np.argsort(-rg, kind="stable")]
    total = len(rows)
    pages = max(1, -(-total // per))
    page = max(1, min(page, pages))
    part = rows if all_rows else rows[(page - 1) * per: page * per]
    table = [{"i": int(i), "date": str(d["date"][i]), "open": float(d["open"][i]), "high": float(d["high"][i]),
              "low": float(d["low"][i]), "close": float(d["close"][i]), "mean": float(d["mean"][i]),
              "ret": None if not np.isfinite(ret[i]) else float(ret[i]), "range": float(d["range"][i])} for i in part]
    dates = d["date"][sl]
    return {
        "metric": metric, "page": page, "pages": pages, "total": total, "table": table,
        "kpis": kpis(price[sl], r, d["range"][sl], dates),
        "series": {"date": [str(x) for x in dates], "open": _clean(d["open"][sl]), "high": _clean(d["high"][sl]),
                   "low": _clean(d["low"][sl]), "close": _clean(d["close"][sl]), "price": _clean(price[sl]),
                   "ma": _clean(ma_s[sl]), "ret": _clean(r, 3), "range": _clean(d["range"][sl], 3)},
        "monthly": monthly(dates, r),
    }
