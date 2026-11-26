import math

import numpy as np
import pytest

import regression as rg
from fastapi.testclient import TestClient

from main import app


@pytest.fixture(scope="module")
def data():
    return rg.load_data()


@pytest.fixture(scope="module")
def models(data):
    return rg.fit_models(data)


def test_load_data(data):
    assert set(data) == {"age", "bmi", "chol"}
    assert all(len(v) == 18 for v in data.values())


def test_correlation_matrix(data):
    c = rg.correlation(data)
    assert c.shape == (3, 3) and np.allclose(np.diag(c), 1) and np.allclose(c, c.T)
    assert c[0, 2] == pytest.approx(0.9367, abs=1e-3)   # age - chol
    assert c[1, 2] == pytest.approx(0.6934, abs=1e-3)   # bmi - chol
    assert c[0, 1] == pytest.approx(0.6914, abs=1e-3)   # age - bmi


def test_models_match_numpy_least_squares(data, models):
    for key, (_, feats) in rg.CASES.items():
        X = np.column_stack([np.ones(18)] + [data[f] for f in feats])
        beta = np.linalg.lstsq(X, data["chol"], rcond=None)[0]
        assert models[key]["intercept"] == pytest.approx(beta[0])
        assert models[key]["coef"] == pytest.approx(beta[1:])


def test_model_quality_ordering(models):
    assert models["age"]["r2"] > 0.87 and models["bmi"]["r2"] < 0.5
    assert models["age_bmi"]["r2"] >= models["age"]["r2"]            # thêm biến thì R² huấn luyện không giảm
    assert models["age"]["r2_loo"] > models["bmi"]["r2_loo"]
    assert models["age_bmi"]["equation"].startswith("chol = ")


def test_known_two_variable_coefficients(models):
    m = models["age_bmi"]
    assert m["intercept"] == pytest.approx(0.4555, abs=1e-3)
    assert m["coef"] == pytest.approx([0.0541, 0.0334], abs=1e-3)


def test_bmi_values():
    assert rg.calc_bmi(170, 65) == pytest.approx(22.4913, abs=1e-3)
    assert rg.calc_bmi(100, 25) == pytest.approx(25.0)


@pytest.mark.parametrize("bmi,en", [(10, "Underweight"), (18.49, "Underweight"), (18.5, "Normal"), (24.9, "Normal"),
                                    (25, "Overweight"), (29.9, "Overweight"), (30, "Obese class I"),
                                    (34.9, "Obese class I"), (35, "Obese class II"), (39.9, "Obese class II"),
                                    (40, "Obese class III"), (60, "Obese class III")])
def test_bmi_classification_boundaries(bmi, en):
    assert rg.classify_bmi(bmi)["en"] == en


@pytest.mark.parametrize("h,w", [(0, 60), (-170, 60), (170, 0), (300, 60), (170, 500), ("abc", 60), (None, 60), (float("nan"), 60)])
def test_bmi_rejects_bad_input(h, w):
    with pytest.raises(ValueError):
        rg.calc_bmi(h, w)


def test_prediction_matches_equation(data, models):
    m = models["age_bmi"]
    r = rg.predict_cholesterol(170, 65, 40, m, data)
    expected = m["intercept"] + m["coef"][0] * 40 + m["coef"][1] * r["bmi"]
    assert r["chol"] == pytest.approx(expected) and not r["extrapolated"]
    assert rg.predict_cholesterol(170, 65, 60, m, data)["chol"] > r["chol"]      # già hơn -> cholesterol cao hơn


def test_prediction_flags_extrapolation(data, models):
    assert rg.predict_cholesterol(170, 65, 90, models["age_bmi"], data)["extrapolated"]
    assert rg.predict_cholesterol(160, 95, 40, models["age_bmi"], data)["extrapolated"]
    with pytest.raises(ValueError):
        rg.predict_cholesterol(170, 65, 0, models["age_bmi"], data)


# ---------- API ----------
@pytest.fixture()
def client():
    return TestClient(app)


def test_api_model(client):
    j = client.get("/bai3/api/model").json()
    assert j["n"] == 18 and len(j["models"]) == 3 and len(j["bands"]) == 6
    assert all("model" not in m for m in j["models"]) and len(j["models"][2]["fitted"]) == 18
    assert j["corr"]["matrix"][0][2] == pytest.approx(0.9367, abs=1e-3)


def test_api_bmi(client):
    j = client.get("/bai3/api/bmi?height=170&weight=65").json()
    assert j["bmi"] == pytest.approx(22.49, abs=0.01) and j["category"]["en"] == "Normal"
    assert client.get("/bai3/api/bmi?height=abc&weight=65").status_code == 400
    assert client.get("/bai3/api/bmi").status_code == 400


def test_api_predict(client):
    j = client.get("/bai3/api/predict?height=170&weight=65&age=40").json()
    assert j["chol"] == pytest.approx(3.37, abs=0.02) and j["extrapolated"] is False
    assert client.get("/bai3/api/predict?height=170&weight=65&age=-3").status_code == 400
    assert client.get("/bai3/api/predict?height=170&weight=65&age=1e9").status_code == 400


def test_healthz_and_index(client):
    assert client.get("/healthz").content == b"ok" and client.get("/bai3/").status_code == 200


# ---------- ipywidgets ----------
def test_widgets_build_and_text():
    pytest.importorskip("ipywidgets")
    import regression_widgets as rw
    assert "22.49" in rw.bmi_text(170, 65) and "Normal" in rw.bmi_text(170, 65)
    assert "Cholesterol dự đoán" in rw.prediction_text(170, 65, 40)
    assert "ngoại suy" in rw.prediction_text(170, 65, 100)
    b1, b2 = rw.bmi_widget(), rw.cholesterol_widget()
    b1.run(); b2.run()
