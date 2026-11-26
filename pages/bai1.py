"""Router Bài 1: mô phỏng chuyển động Brown (numpy phía server, canvas phía client)."""
import os

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from brownian import HALF_SIZE, simulate
from core import num, render

NAME = "bai1"
router = APIRouter(prefix="/bai1", tags=["Bài 1 · Chuyển động Brown"])


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def index(request: Request):
    return render(request, "bai1.html", NAME, half=HALF_SIZE)


@router.get("/api/simulate", summary="Mô phỏng chuyển động Brown trong hộp [-5, 5]³")
def api_simulate(request: Request):
    n = num(request, "particles", 3, 1, 6, int)
    steps = num(request, "steps", 1000, 50, 3000, int)
    sigma = num(request, "sigma", 0.15, 0.01, 0.6, float)
    seed = num(request, "seed", int.from_bytes(os.urandom(3), "big"), 0, 2**31 - 1, int)
    pos = simulate(n, steps, sigma, seed=seed).round(3)
    return {"half": HALF_SIZE, "seed": seed, "sigma": sigma, "positions": pos.tolist()}
