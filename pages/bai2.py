"""Router Bài 2: bảng điều khiển phân tích biến động giá cổ phiếu (numpy phía server, canvas phía client)."""
import csv
import io

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, Response

import stock
from core import num, render

NAME = "bai2"
router = APIRouter(prefix="/bai2", tags=["Bài 2 · Cổ phiếu"])
RAW = stock.load()
DATA = stock.build(RAW)
N = len(RAW)


def _opt(request, name, allowed, default):
    v = request.query_params.get(name, default)
    return v if v in allowed else default


def _query(request: Request, all_rows: bool = False):
    q = request.query_params
    i0 = stock.date_index(DATA, q.get("from"), 0)
    i1 = stock.date_index(DATA, q.get("to"), N - 1)
    return stock.query(
        DATA, i0, i1, _opt(request, "metric", stock.METRICS, "close"), num(request, "ma", 20, 2, 60),
        _opt(request, "filter", stock.FILTERS, "all"), _opt(request, "sort", stock.SORTS, "date_asc"),
        num(request, "page", 1, 1, 10**6), num(request, "per", 10, 5, 100), all_rows)


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def index(request: Request):
    return render(request, "bai2.html", NAME, days=N, start=str(DATA["date"][0]))


@router.get("/api/meta", summary="Thông tin tập dữ liệu")
def api_meta():
    return {"days": N, "start": str(DATA["date"][0]), "end": str(DATA["date"][-1]),
            "prices_per_day": int(RAW.shape[1]), "metrics": stock.METRICS}


@router.get("/api/stock", summary="Chuỗi giá, KPI và một trang bảng theo bộ lọc")
def api_stock(request: Request):
    return _query(request)


@router.get("/api/export.csv", summary="Tải CSV theo bộ lọc hiện tại")
def api_export(request: Request):
    q = _query(request, all_rows=True)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Ngày", "Mở cửa", "Cao nhất", "Thấp nhất", "Đóng cửa", "Trung bình", "% thay đổi", "Biên độ %"])
    for r in q["table"]:
        w.writerow([r["date"]] + [f"{r[k]:.2f}" for k in ("open", "high", "low", "close", "mean")]
                   + ["" if r["ret"] is None else f"{r['ret']:.2f}", f"{r['range']:.2f}"])
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=abc_loc.csv"})
