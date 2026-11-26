"""Router Bài 4: lạm phát và tăng trưởng GDP của Việt Nam (numpy phía server, canvas phía client)."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import inflation_gdp as ig
from core import num, render

NAME = "bai4"
router = APIRouter(prefix="/bai4", tags=["Bài 4 · Lạm phát và GDP"])
DATA = ig.load()
Y0, Y1 = int(DATA["year"][0]), int(DATA["year"][-1])


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def index(request: Request):
    return render(request, "bai4.html", NAME, y0=Y0, y1=Y1, n=len(DATA["year"]))


@router.get("/api/analysis", summary="Thống kê, tương quan, độ trễ, giai đoạn theo khoảng năm")
def api_analysis(request: Request):
    a = num(request, "from", Y0, Y0, Y1, int)
    b = num(request, "to", Y1, Y0, Y1, int)
    thr = num(request, "threshold", 9.0, 1.0, 25.0, float)
    if abs(b - a) < 4:                   # cần ít nhất 5 năm để phân tích có nghĩa
        a, b = Y0, Y1
    return ig.analyze(DATA, a, b, thr)
