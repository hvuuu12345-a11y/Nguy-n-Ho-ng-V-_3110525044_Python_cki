"""Bài 3 - Hai widget ipywidgets: tính BMI và dự đoán cholesterol.  (TỆP NỘP BÀI, phần widget)

Cách dùng (Jupyter hoặc VS Code Interactive Window):
    from regression_widgets import show
    show()

Mô hình hồi quy nằm trong regression.py.
"""
from __future__ import annotations

import regression as rg

_DATA = None
_MODELS = None


def _model():
    global _DATA, _MODELS
    if _MODELS is None:
        _DATA = rg.load_data()
        _MODELS = rg.fit_models(_DATA)
    return _DATA, _MODELS


def bmi_text(height_cm: float, weight_kg: float) -> str:
    b = rg.calc_bmi(height_cm, weight_kg)
    c = rg.classify_bmi(b)
    return f"BMI = {b:.2f}  →  {c['en']} ({c['vi']}) - rủi ro sức khỏe: {c['risk']}"


def prediction_text(height_cm: float, weight_kg: float, age: float) -> str:
    data, models = _model()
    r = rg.predict_cholesterol(height_cm, weight_kg, age, models["age_bmi"], data)
    lines = [f"BMI = {r['bmi']:.2f} ({r['category']['en']})", f"Cholesterol dự đoán ≈ {r['chol']:.2f}"]
    if r["extrapolated"]:
        lines.append(f"⚠ Ngoài khoảng dữ liệu huấn luyện (tuổi {data['age'].min():g}–{data['age'].max():g}, "
                     f"BMI {data['bmi'].min():g}–{data['bmi'].max():g}): kết quả chỉ là ngoại suy.")
    return "\n".join(lines)


def bmi_widget():
    """Widget 1: nhập chiều cao (cm), cân nặng (kg) -> chỉ số BMI."""
    import ipywidgets as widgets
    h = widgets.BoundedFloatText(value=165, min=50, max=250, step=0.5, description="Cao (cm):")
    w = widgets.BoundedFloatText(value=60, min=10, max=300, step=0.5, description="Nặng (kg):")
    btn = widgets.Button(description="Tính BMI", button_style="primary")
    out = widgets.Output()

    def run(_=None):
        with out:
            out.clear_output()
            print(bmi_text(h.value, w.value))
    btn.on_click(run)
    box = widgets.VBox([widgets.HTML("<b>Widget 1: Tính chỉ số BMI</b>"), h, w, btn, out])
    box.run, box.inputs = run, (h, w)
    return box


def cholesterol_widget():
    """Widget 2: nhập chiều cao, cân nặng, tuổi -> BMI -> dự đoán cholesterol bằng hồi quy theo (tuổi, BMI)."""
    import ipywidgets as widgets
    h = widgets.BoundedFloatText(value=165, min=50, max=250, step=0.5, description="Cao (cm):")
    w = widgets.BoundedFloatText(value=60, min=10, max=300, step=0.5, description="Nặng (kg):")
    a = widgets.BoundedIntText(value=35, min=1, max=120, description="Tuổi:")
    btn = widgets.Button(description="Dự đoán cholesterol", button_style="success")
    out = widgets.Output()

    def run(_=None):
        with out:
            out.clear_output()
            print(prediction_text(h.value, w.value, a.value))
    btn.on_click(run)
    box = widgets.VBox([widgets.HTML("<b>Widget 2: Dự đoán cholesterol</b>"), h, w, a, btn, out])
    box.run, box.inputs = run, (h, w, a)
    return box


def show() -> None:
    """Hiển thị cả hai widget (không trả về gì để Jupyter không in lặp)."""
    from IPython.display import display
    display(bmi_widget())
    display(cholesterol_widget())


if __name__ == "__main__":
    show()
