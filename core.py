"""Dùng chung cho các router: thư mục gốc, bộ dựng mẫu Jinja2 và hàm đọc tham số an toàn."""
from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def render(request: Request, name: str, active: str, status_code: int = 200, **ctx):
    """Dựng một trang; `active` là tab đang mở (home, bai1 ... bai4)."""
    return templates.TemplateResponse(request, name, {"active": active, **ctx}, status_code=status_code)


def num(request: Request, name: str, default, lo, hi, cast=int):
    """Đọc tham số số học từ query string: sai kiểu thì dùng mặc định, ngoài khoảng thì kẹp vào [lo, hi]."""
    try:
        v = cast(request.query_params.get(name, default))
    except (TypeError, ValueError):
        v = default
    if cast is float and v != v:        # NaN
        v = default
    return max(lo, min(hi, v))
