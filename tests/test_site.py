"""Kiểm thử toàn website: các trang, thanh tab, API của Bài 1, tài nguyên tĩnh."""
import re
from pathlib import Path

import numpy as np
import pytest

from fastapi.testclient import TestClient

from main import app

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture()
def client():
    return TestClient(app)


PAGES = ["/bai1/", "/bai2/", "/bai3/", "/bai4/"]


def test_home_lists_four_lessons(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.text
    for p in PAGES:
        assert f'href="{p}"' in html
    assert html.count('class="lesson"') == 4


@pytest.mark.parametrize("path,n", [(p, i + 1) for i, p in enumerate(PAGES)])
def test_each_page_has_nav_with_active_tab(client, path, n):
    r = client.get(path)
    assert r.status_code == 200
    html = r.text
    assert html.count('class="tabs"') == 1 and html.count('aria-current="page"') == 1
    assert re.search(rf'href="/bai{n}/" aria-current="page"', html)
    assert f'window.SITE_BASE = "/bai{n}/"' in html and f"js/bai{n}.js" in html
    assert f"Bài {n}" in html


def test_no_trailing_slash_redirects(client):
    for p in PAGES:
        r = client.get(p.rstrip("/"), follow_redirects=False)
        assert r.status_code in (301, 307, 308) and r.headers["Location"].endswith(p)


def test_404_page_and_healthz(client):
    r = client.get("/khong-co")
    assert r.status_code == 404 and "Không tìm thấy trang" in r.text and 'class="tabs"' in r.text
    assert client.get("/healthz").content == b"ok"


def test_all_static_assets_referenced_exist(client):
    for path in ["/"] + PAGES:
        html = client.get(path).text
        for url in set(re.findall(r'(?:src|href)="(/static/[^"]+)"', html)):
            assert client.get(url).status_code == 200, url


def test_static_files_in_repo():
    for f in ["static/video/brownian.mp4", "static/css/style.css", "static/js/bai1.js", "static/js/bai4.js",
              "static/img/bai3/correlation.png", "static/img/bai2/ipywidgets.png", "static/img/bai3/ipywidgets.png", "static/img/bai4/series.png", "data/abc-11.csv", "data/health.csv"]:
        assert (ROOT / f).is_file(), f


# ---------- Bài 1: API mô phỏng ----------
def test_bai1_simulate_shape_and_box(client):
    j = client.get("/bai1/api/simulate?particles=4&steps=300&sigma=0.4&seed=5").json()
    pos = np.array(j["positions"])
    assert pos.shape == (301, 4, 3) and np.abs(pos).max() <= j["half"] and j["seed"] == 5


def test_bai1_simulate_reproducible_and_clamped(client):
    a = client.get("/bai1/api/simulate?seed=9&steps=100").json()["positions"]
    b = client.get("/bai1/api/simulate?seed=9&steps=100").json()["positions"]
    assert a == b
    j = client.get("/bai1/api/simulate?particles=999&steps=99999&sigma=abc").json()
    pos = np.array(j["positions"])
    assert pos.shape == (3001, 6, 3) and j["sigma"] == 0.15
    assert np.abs(pos).max() <= 5


def test_bai1_page_embeds_video(client):
    assert "video/brownian.mp4" in client.get("/bai1/").text
    r = client.get("/static/video/brownian.mp4", headers={"Range": "bytes=0-99"})
    assert r.status_code in (200, 206)
