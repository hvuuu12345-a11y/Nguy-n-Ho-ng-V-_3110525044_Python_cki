"""Router Bài 3: hồi quy cholesterol theo tuổi và BMI (scikit-learn phía server, canvas phía client)."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse

import regression as rg
from core import render

NAME = "bai3"
router = APIRouter(prefix="/bai3", tags=["Bài 3 · Hồi quy"])
DATA = rg.load_data()
MODELS = rg.fit_models(DATA)
CORR = rg.correlation(DATA)


def _bad(msg):
    return JSONResponse({"error": str(msg)}, status_code=400)


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def index(request: Request):
    return render(request, "bai3.html", NAME, n=len(DATA["chol"]))


@router.get("/api/model", summary="Dữ liệu, tương quan và ba mô hình hồi quy")
def api_model():
    models = [{k: v for k, v in dict(key=key, **m).items() if k != "model"} for key, m in MODELS.items()]
    return {
        "n": len(DATA["chol"]), "data": {c: v.tolist() for c, v in DATA.items()},
        "corr": {"labels": list(rg.COLUMNS), "matrix": CORR.round(4).tolist()}, "models": models,
        "ranges": {c: [float(v.min()), float(v.max())] for c, v in DATA.items()},
        "bands": [{"upper": None if b[0] == float("inf") else b[0], "en": b[1], "vi": b[2], "risk": b[3]} for b in rg.BMI_BANDS],
    }


@router.get("/api/bmi", summary="Tính BMI từ chiều cao (cm) và cân nặng (kg)")
def api_bmi(request: Request):
    q = request.query_params
    try:
        b = rg.calc_bmi(q.get("height"), q.get("weight"))
    except ValueError as e:
        return _bad(e)
    return {"bmi": b, "category": rg.classify_bmi(b)}


@router.get("/api/predict", summary="Dự đoán cholesterol từ chiều cao, cân nặng, tuổi")
def api_predict(request: Request):
    q = request.query_params
    try:
        return rg.predict_cholesterol(q.get("height"), q.get("weight"), q.get("age"), MODELS["age_bmi"], DATA)
    except ValueError as e:
        return _bad(e)
