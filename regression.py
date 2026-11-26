"""Bài 3 - Hồi quy tuyến tính: cholesterol theo tuổi và chỉ số BMI.  (TỆP NỘP BÀI)

Mô hình (scikit-learn, LinearRegression)
----------------------------------------
    1) chol = a + b1 * age                  cholesterol là hàm của tuổi
    2) chol = a + b1 * bmi                  cholesterol là hàm của BMI
    3) chol = a + b1 * age + b2 * bmi       cholesterol là hàm hai biến của tuổi và BMI

BMI = cân nặng (kg) / (chiều cao (m))^2. Widget dự đoán nhận chiều cao, cân nặng, tuổi: chiều cao và cân nặng
cho BMI, rồi mô hình 3 dự đoán cholesterol.

Chạy:
    python regression.py                  # in kết quả và xuất biểu đồ seaborn vào static/img/bai3/
    python regression.py --no-figures     # chỉ in kết quả (không cần matplotlib / seaborn)

Widget ipywidgets nằm trong regression_widgets.py; trang web nằm trong app.py.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.model_selection import LeaveOneOut, cross_val_predict

DATA_FILE = Path(__file__).parent / "data" / "health.csv"
COLUMNS = ("age", "bmi", "chol")

# (cận trên, tên tiếng Anh, tên tiếng Việt, mức rủi ro sức khỏe) theo bảng BMI của đề
BMI_BANDS = [
    (18.5, "Underweight", "Thiếu cân", "Low"),
    (25.0, "Normal", "Bình thường", "Average"),
    (30.0, "Overweight", "Thừa cân", "Mildly increased"),
    (35.0, "Obese class I", "Béo phì độ I", "Moderate"),
    (40.0, "Obese class II", "Béo phì độ II", "Severe"),
    (math.inf, "Obese class III", "Béo phì độ III", "Very Severe"),
]
CASES = {
    "age": ("Cholesterol theo tuổi", ("age",)),
    "bmi": ("Cholesterol theo BMI", ("bmi",)),
    "age_bmi": ("Cholesterol theo tuổi và BMI", ("age", "bmi")),
}
LIMITS = {"height": (50.0, 250.0), "weight": (10.0, 300.0), "age": (1.0, 120.0)}


def load_data(path: Path | str = DATA_FILE) -> dict[str, np.ndarray]:
    t = np.genfromtxt(path, delimiter=",", names=True)
    data = {c: np.asarray(t[c], dtype=float) for c in COLUMNS}
    if any(not np.isfinite(v).all() for v in data.values()):
        raise ValueError("Dữ liệu có giá trị thiếu")
    return data


def correlation(data: dict[str, np.ndarray]) -> np.ndarray:
    """Ma trận hệ số tương quan Pearson theo thứ tự (age, bmi, chol)."""
    return np.corrcoef(np.vstack([data[c] for c in COLUMNS]))


def fit_models(data: dict[str, np.ndarray]) -> dict[str, dict]:
    """Huấn luyện ba mô hình. Trả về hệ số, R², RMSE và R² theo Leave-One-Out cho từng mô hình."""
    y = data["chol"]
    out = {}
    for key, (label, feats) in CASES.items():
        X = np.column_stack([data[f] for f in feats])
        model = LinearRegression().fit(X, y)
        pred = model.predict(X)
        loo = cross_val_predict(LinearRegression(), X, y, cv=LeaveOneOut())
        terms = " ".join(f"{c:+.4f}·{f}" for c, f in zip(model.coef_, feats))
        out[key] = {
            "label": label, "features": list(feats), "model": model,
            "coef": [float(c) for c in model.coef_], "intercept": float(model.intercept_),
            "r2": float(r2_score(y, pred)), "rmse": float(np.sqrt(np.mean((y - pred) ** 2))),
            "r2_loo": float(r2_score(y, loo)), "fitted": pred.tolist(),
            "equation": f"chol = {model.intercept_:.4f} {terms}",
        }
    return out


def _check(name: str, value) -> float:
    lo, hi = LIMITS[name]
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Giá trị '{name}' không phải số") from None
    if not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError(f"'{name}' phải nằm trong khoảng {lo:g}–{hi:g}")
    return v


def calc_bmi(height_cm: float, weight_kg: float) -> float:
    """BMI = kg / m². Chiều cao tính bằng cm."""
    h, w = _check("height", height_cm), _check("weight", weight_kg)
    return w / (h / 100.0) ** 2


def classify_bmi(bmi: float) -> dict:
    for upper, en, vi, risk in BMI_BANDS:
        if bmi < upper:
            return {"en": en, "vi": vi, "risk": risk}
    raise ValueError("BMI không hợp lệ")


def predict_cholesterol(height_cm: float, weight_kg: float, age: float, fit: dict, data: dict | None = None) -> dict:
    """Dự đoán cholesterol bằng mô hình 2 biến `fit` (kết quả của fit_models()['age_bmi'])."""
    a = _check("age", age)
    bmi = calc_bmi(height_cm, weight_kg)
    chol = float(fit["model"].predict([[a, bmi]])[0])
    data = data or load_data()
    inside = data["age"].min() <= a <= data["age"].max() and data["bmi"].min() <= bmi <= data["bmi"].max()
    return {"bmi": bmi, "category": classify_bmi(bmi), "chol": chol, "extrapolated": not inside}


# ----------------------------------------------------------------------------
# Biểu đồ seaborn (chỉ cần khi chạy python regression.py)
# ----------------------------------------------------------------------------
def make_figures(data: dict, models: dict, outdir: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    import seaborn as sns

    sns.set_theme(style="whitegrid")
    outdir.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(data)
    paths = []

    def save(fig, name):
        p = outdir / name
        fig.savefig(p, dpi=110, bbox_inches="tight"); plt.close(fig); paths.append(p)

    fig, ax = plt.subplots(figsize=(5, 4))
    sns.heatmap(df.corr(), annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, ax=ax)
    ax.set_title("Ma trận tương quan"); save(fig, "correlation.png")

    g = sns.pairplot(df, kind="reg", height=2.3, plot_kws={"line_kws": {"color": "C3"}})
    g.fig.suptitle("Quan hệ từng cặp biến", y=1.02); save(g.fig, "pairplot.png")

    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for a, f, k in zip(ax, ("age", "bmi"), ("age", "bmi")):
        sns.scatterplot(data=df, x=f, y="chol", ax=a, s=55)
        xs = np.linspace(df[f].min(), df[f].max(), 50)
        m = models[k]
        a.plot(xs, m["intercept"] + m["coef"][0] * xs, "C3", lw=2, label=f"R² = {m['r2']:.3f}")
        a.set_title(models[k]["label"]); a.legend()
    save(fig, "single_models.png")

    m3 = models["age_bmi"]
    ag, bm = np.meshgrid(np.linspace(df.age.min(), df.age.max(), 20), np.linspace(df.bmi.min(), df.bmi.max(), 20))
    zz = m3["intercept"] + m3["coef"][0] * ag + m3["coef"][1] * bm
    fig = plt.figure(figsize=(6.5, 5.5)); ax3 = fig.add_subplot(111, projection="3d")
    ax3.scatter(df.age, df.bmi, df.chol, c="C3", s=35); ax3.plot_surface(ag, bm, zz, alpha=.35)
    ax3.set_xlabel("age"); ax3.set_ylabel("bmi"); ax3.set_zlabel("chol")
    ax3.set_title(f"Mặt phẳng hồi quy 2 biến (R² = {m3['r2']:.3f})"); save(fig, "plane3d.png")
    return paths


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=DATA_FILE)
    ap.add_argument("--out", type=Path, default=Path("static/img/bai3"))
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args()

    data = load_data(a.data)
    print(f"{len(data['chol'])} mẫu | tuổi {data['age'].min():g}–{data['age'].max():g} | "
          f"BMI {data['bmi'].min():g}–{data['bmi'].max():g} | chol {data['chol'].min():g}–{data['chol'].max():g}")
    print("\nMa trận tương quan (age, bmi, chol):")
    print(np.round(correlation(data), 3))
    models = fit_models(data)
    print(f"\n{'Mô hình':<34}{'R²':>8}{'RMSE':>8}{'R² LOO':>9}")
    for m in models.values():
        print(f"{m['label']:<34}{m['r2']:>8.4f}{m['rmse']:>8.4f}{m['r2_loo']:>9.4f}   {m['equation']}")
    ex = predict_cholesterol(170, 65, 40, models["age_bmi"], data)
    print(f"\nVí dụ: 170 cm, 65 kg, 40 tuổi -> BMI {ex['bmi']:.2f} ({ex['category']['en']}), cholesterol ≈ {ex['chol']:.2f}")
    if not a.no_figures:
        for p in make_figures(data, models, a.out):
            print("Đã lưu", p)


if __name__ == "__main__":
    main()
