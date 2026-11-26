"""Website 4 bài tập Lập trình Python nâng cao (FastAPI + uvicorn).

    /          trang chủ
    /bai1/     Bài 1 - Chuyển động Brown của các hạt bụi trong hộp kín   (brownian.py)
    /bai2/     Bài 2 - Bảng điều khiển phân tích biến động giá cổ phiếu  (stock.py, dashboard.py)
    /bai3/     Bài 3 - Hồi quy tuyến tính cholesterol theo tuổi và BMI    (regression.py, regression_widgets.py)
    /bai4/     Bài 4 - Lạm phát và tăng trưởng GDP của Việt Nam           (inflation_gdp.py)
    /docs      tài liệu API tự sinh (Swagger UI)
    /healthz   kiểm tra sức khỏe cho Render

Chạy:  uvicorn main:app --reload
"""
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from core import BASE_DIR, render
from pages import bai1, bai2, bai3, bai4

app = FastAPI(
    title="Bài tập Lập trình Python nâng cao",
    description="Bốn bài tập: chuyển động Brown, bảng điều khiển cổ phiếu, hồi quy tuyến tính, lạm phát và GDP.",
    version="1.0.0",
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
for page in (bai1, bai2, bai3, bai4):
    app.include_router(page.router)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home(request: Request):
    return render(request, "index.html", "home")


@app.get("/healthz", response_class=PlainTextResponse, include_in_schema=False)
def healthz():
    return "ok"


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and "/api/" not in request.url.path:
        return render(request, "404.html", "", status_code=404)
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)
