import numpy as np
import pytest

import inflation_gdp as ig
from fastapi.testclient import TestClient

from main import app


@pytest.fixture(scope="module")
def d():
    return ig.load()


def test_load_shapes(d):
    assert len(d["gdp_all"]) == 40 and d["gdp_all_year"][0] == 1985 and d["gdp_all_year"][-1] == 2024
    assert len(d["year"]) == len(d["gdp"]) == len(d["infl"]) == 29
    assert d["year"][0] == 1996 and d["year"][-1] == 2024


def test_known_values(d):
    i = {int(y): v for y, v in zip(d["year"], d["infl"])}
    g = {int(y): v for y, v in zip(d["year"], d["gdp"])}
    assert i[2008] == pytest.approx(23.1) and i[2011] == pytest.approx(18.7) and i[2000] == pytest.approx(-1.7)
    assert g[2021] == pytest.approx(2.6) and g[2022] == pytest.approx(8.5)


def test_rank_with_ties():
    assert ig.rank([10, 20, 20, 30]).tolist() == [1.0, 2.5, 2.5, 4.0]


def test_pearson_spearman_basic():
    x = np.arange(10.0)
    assert ig.pearson(x, 2 * x + 1) == pytest.approx(1.0) and ig.pearson(x, -x) == pytest.approx(-1.0)
    assert ig.spearman(x, x ** 3) == pytest.approx(1.0)
    assert np.isnan(ig.pearson([1, 1, 1], [1, 2, 3]))


def test_spearman_matches_scipy(d):
    stats = pytest.importorskip("scipy.stats")
    assert ig.spearman(d["gdp"], d["infl"]) == pytest.approx(stats.spearmanr(d["gdp"], d["infl"])[0])
    assert ig.pearson(d["gdp"], d["infl"]) == pytest.approx(stats.pearsonr(d["gdp"], d["infl"])[0])


def test_overall_correlation_is_near_zero(d):
    r = ig.analyze(d)["stats"]
    assert r["pearson"] == pytest.approx(-0.023, abs=2e-3) and r["spearman"] == pytest.approx(-0.039, abs=2e-3)
    assert r["r2"] < 0.001 and abs(r["slope"]) < 0.01


def test_lag_definition(d):
    lags = {x["k"]: x["r"] for x in ig.lag_corr(d["gdp"], d["infl"])}
    assert lags[0] == pytest.approx(ig.pearson(d["gdp"], d["infl"]))
    assert lags[1] == pytest.approx(ig.pearson(d["gdp"][:-1], d["infl"][1:]))      # lạm phát năm sau
    assert lags[-1] == pytest.approx(ig.pearson(d["gdp"][1:], d["infl"][:-1]))     # lạm phát năm trước
    assert lags[1] == pytest.approx(0.168, abs=2e-3) and lags[-1] == pytest.approx(-0.145, abs=2e-3)
    assert max(abs(v) for v in lags.values()) < 0.2


def test_periods(d):
    p = {(x["from"], x["to"]): x for x in ig.period_stats(d["year"], d["gdp"], d["infl"])}
    assert sum(x["n"] for x in p.values()) == 29
    assert p[(2008, 2011)]["infl_mean"] == pytest.approx(14.43, abs=0.01) and p[(2008, 2011)]["infl_max"] == 23.1
    assert p[(2020, 2024)]["gdp_mean"] == pytest.approx(5.24, abs=0.01) and p[(2020, 2024)]["gdp_min"] == 2.6
    assert p[(2012, 2019)]["infl_min"] == 0.6
    assert max(p.values(), key=lambda x: x["infl_mean"])["from"] == 2008          # giai đoạn lạm phát cao nhất


def test_group_comparison(d):
    g = ig.compare_groups(d["year"], d["gdp"], d["infl"], 9.0)
    assert g["high"]["years"] == [2008, 2010, 2011, 2012] and g["high"]["n"] == 4 and g["low"]["n"] == 25
    assert g["high"]["gdp_mean"] == pytest.approx(6.00, abs=0.01) and g["low"]["gdp_mean"] == pytest.approx(6.50, abs=0.01)
    assert ig.compare_groups(d["year"], d["gdp"], d["infl"], 99.0)["high"]["gdp_mean"] is None


def test_window_selection(d):
    r = ig.analyze(d, 2008, 2012)
    assert r["year"] == [2008, 2009, 2010, 2011, 2012] and r["stats"]["n"] == 5
    assert len(r["gdp_all"]) == 40 and r["extremes"]["infl_max"]["year"] == 2008
    r = ig.analyze(d, 2030, 1990)                       # kẹp vào khoảng hợp lệ, đảo thứ tự được
    assert r["from"] == 1996 and r["to"] == 2024
    assert ig.analyze(d, 2030, 2040)["from"] == 1996       # ngoài dữ liệu -> toàn bộ
    assert ig.analyze(d, 2000, 2002)["lags"] == []       # quá ít điểm cho độ trễ


# ---------- API ----------
@pytest.fixture()
def client():
    return TestClient(app)


def test_api_default(client):
    r = client.get("/bai4/api/analysis")
    assert r.status_code == 200 and b"NaN" not in r.content
    j = r.json()
    assert j["stats"]["n"] == 29 and len(j["gdp_all"]) == 40 and len(j["lags"]) == 5 and len(j["periods"]) == 5


def test_api_params(client):
    j = client.get("/bai4/api/analysis?from=2005&to=2015&threshold=7").json()
    assert j["from"] == 2005 and j["to"] == 2015 and j["groups"]["threshold"] == 7.0
    j = client.get("/bai4/api/analysis?from=abc&to=xyz&threshold=nan").json()
    assert j["from"] == 1996 and j["to"] == 2024 and j["groups"]["threshold"] == 9.0
    j = client.get("/bai4/api/analysis?from=2010&to=2011").json()      # khoảng quá ngắn -> toàn bộ
    assert j["stats"]["n"] == 29
    assert client.get("/bai4/api/analysis?threshold=1000").json()["groups"]["threshold"] == 25.0


def test_healthz_and_index(client):
    assert client.get("/healthz").content == b"ok" and client.get("/bai4/").status_code == 200
