import numpy as np
import pytest

import stock
from fastapi.testclient import TestClient

from main import app


@pytest.fixture(scope="module")
def raw():
    return stock.load()


@pytest.fixture(scope="module")
def d(raw):
    return stock.build(raw)


def test_load_shape_and_values(raw):
    assert raw.shape == (365, 7)
    assert np.isfinite(raw).all() and (raw > 0).all()


def test_each_day_within_ten_percent_band(raw):
    # giả định của đề: 7 mức giá/ngày nằm trong biên +-10% quanh giá tham chiếu => max/min <= 11/9
    assert (raw.max(axis=1) / raw.min(axis=1)).max() <= 11 / 9 + 1e-9


def test_build_fields(raw, d):
    assert (d["high"] >= d["low"]).all()
    assert (d["low"] <= d["open"]).all() and (d["open"] <= d["high"]).all()
    assert np.allclose(d["close"], raw[:, -1]) and np.allclose(d["mean"], raw.mean(axis=1))
    assert d["date"][0] == np.datetime64("2023-01-01") and d["date"][-1] == np.datetime64("2023-12-31")


def test_pct_change():
    r = stock.pct_change(np.array([100.0, 110.0, 99.0]))
    assert np.isnan(r[0]) and r[1] == pytest.approx(10.0) and r[2] == pytest.approx(-10.0)


def test_moving_average_matches_convolution():
    x = np.arange(1.0, 11.0)
    ma = stock.moving_average(x, 3)
    assert np.isnan(ma[:2]).all()
    assert np.allclose(ma[2:], np.convolve(x, np.ones(3) / 3, mode="valid"))


def test_date_index_clamps(d):
    assert stock.date_index(d, "1999-01-01", 5) == 0
    assert stock.date_index(d, "2999-01-01", 5) == 364
    assert stock.date_index(d, "khong-phai-ngay", 7) == 7


def test_query_kpis_consistent(d):
    q = stock.query(d, 10, 99, metric="close")
    k = q["kpis"]
    assert k["days"] == 90
    assert k["change"] == pytest.approx((d["close"][99] / d["close"][10] - 1) * 100)
    assert k["max"] == d["close"][10:100].max() and k["min"] == d["close"][10:100].min()
    assert k["up"] + k["down"] <= 90
    assert len(q["series"]["date"]) == 90 and q["series"]["ret"][0] is not None  # ngày đầu khoảng vẫn có % thay đổi


def test_query_first_day_overall_has_no_return(d):
    q = stock.query(d, 0, 30)
    assert q["series"]["ret"][0] is None and q["table"][0]["ret"] is None


def test_filter_and_sort(d):
    up = stock.query(d, 0, 364, flt="up", per=100)
    assert all(r["ret"] > 0 for r in up["table"])
    down = stock.query(d, 0, 364, flt="down", per=100)
    assert all(r["ret"] < 0 for r in down["table"])
    best = stock.query(d, 0, 364, sort="ret_desc", per=5)["table"]
    assert best[0]["ret"] == max(r["ret"] for r in stock.query(d, 0, 364, per=100, all_rows=True)["table"] if r["ret"] is not None)
    rets = [r["ret"] for r in stock.query(d, 0, 364, sort="ret_asc", all_rows=True)["table"][:-1]]
    assert rets == sorted(rets)
    asc = [r["date"] for r in stock.query(d, 0, 364, sort="date_desc", all_rows=True)["table"]]
    assert asc == sorted(asc, reverse=True)


def test_paging(d):
    q1 = stock.query(d, 0, 364, per=10, page=1)
    qlast = stock.query(d, 0, 364, per=10, page=999)
    assert q1["pages"] == 37 and qlast["page"] == 37 and len(qlast["table"]) == 5 and q1["total"] == 365


def test_bad_params_rejected(d):
    with pytest.raises(ValueError):
        stock.query(d, 0, 10, metric="xxx")


def test_swapped_range_ok(d):
    assert stock.query(d, 50, 10)["kpis"]["days"] == 41


def test_monthly_covers_year(d):
    m = stock.query(d, 0, 364)["monthly"]
    assert len(m) == 12 and sum(x["n"] for x in m) == 364


# ---------- API ----------
@pytest.fixture()
def client():
    return TestClient(app)


def test_api_meta(client):
    j = client.get("/bai2/api/meta").json()
    assert j["days"] == 365 and j["start"] == "2023-01-01" and j["end"] == "2023-12-31"


def test_api_stock_defaults_and_valid_json(client):
    r = client.get("/bai2/api/stock")
    assert r.status_code == 200 and b"NaN" not in r.content
    j = r.json()
    assert j["total"] == 365 and len(j["table"]) == 10 and j["kpis"]["days"] == 365


def test_api_stock_params_and_garbage(client):
    j = client.get("/bai2/api/stock?from=2023-03-01&to=2023-03-31&metric=high&ma=5&filter=up&sort=ret_desc&per=5").json()
    assert j["kpis"]["days"] == 31 and j["metric"] == "high" and len(j["table"]) <= 5
    j = client.get("/bai2/api/stock?from=abc&metric=zzz&ma=-5&per=99999&page=x&sort=nope").json()
    assert j["metric"] == "close" and len(j["table"]) == 100


def test_api_export_csv(client):
    r = client.get("/bai2/api/export.csv?from=2023-01-01&to=2023-01-10")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    lines = r.content.decode("utf-8-sig").strip().splitlines()
    assert lines[0].startswith("Ngày,Mở cửa") and len(lines) == 11


def test_healthz_and_index(client):
    assert client.get("/healthz").content == b"ok"
    assert client.get("/bai2/").status_code == 200


# ---------- ipywidgets ----------
def test_dashboard_builds_and_reacts(monkeypatch):
    pytest.importorskip("ipywidgets"); pytest.importorskip("pandas"); pytest.importorskip("seaborn")
    import matplotlib
    matplotlib.use("Agg")
    import dashboard
    dash = dashboard.build_dashboard()
    p = dash.parts
    for kind in dashboard.CHARTS:
        p["chart"].value = kind
    p["quick"].value = "90 ngày"
    assert p["range"].value == (275, 364)
    p["filter"].value = "Chỉ ngày giảm"; p["sort"].value = "% thay đổi nhỏ nhất"
    p["next"].click(); p["export"].click()
    assert "data:text/csv;base64" in p["link"].value
    p["reset"].click()
    assert p["range"].value == (0, 364)
