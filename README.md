# Bài tập Lập trình Python nâng cao: 4 bài trên một website

Website FastAPI chạy bằng uvicorn, phong cách sang trọng "Ivory & Gold" (sáng: giấy ngà, vàng đồng) và "Midnight & Champagne" (tối: xanh đêm, vàng champagne). Tự theo hệ điều hành, hoặc bấm nút ◐ trên thanh tab để đổi tay (trình duyệt nhớ lựa chọn). Mỗi bài là một tab:

| Địa chỉ | Bài | Tệp nộp bài (`.py`) | Thư viện chính |
|---|---|---|---|
| `/bai1/` | Mô phỏng chuyển động Brown của các hạt bụi trong hộp kín | `brownian.py` | numpy, matplotlib.animation |
| `/bai2/` | Bảng điều khiển phân tích biến động giá cổ phiếu | `dashboard.py` (ipywidgets), `stock.py` | ipywidgets, numpy |
| `/bai3/` | Hồi quy tuyến tính: cholesterol theo tuổi và BMI | `regression.py`, `regression_widgets.py` | scikit-learn, ipywidgets |
| `/bai4/` | Lạm phát và tăng trưởng GDP của Việt Nam | `inflation_gdp.py` | seaborn, numpy |

Tài liệu API tự sinh nằm ở `/docs`.

## Cấu trúc
```
|-- main.py                 tạo ứng dụng FastAPI, gắn 4 router, trang chủ, /healthz
|-- core.py                 bộ dựng mẫu Jinja2 và hàm đọc tham số
|-- requirements.txt
|-- requirements-dev.txt    thêm pytest, matplotlib, seaborn, ipywidgets ...
|-- render.yaml
|-- .gitignore
|-- brownian.py  stock.py  dashboard.py  regression.py  regression_widgets.py  inflation_gdp.py
|-- pages/                  router từng bài: bai1.py ... bai4.py
|-- templates/              base.html, index.html, 404.html, bai1.html ... bai4.html
|-- static/
|   |-- css/style.css       giao diện Ivory & Gold / Midnight & Champagne (biến màu ở đầu tệp)
|   |-- js/                 bai1.js ... bai4.js (JavaScript thuần, vẽ bằng canvas)
|   |-- img/                biểu đồ seaborn, ảnh chụp widget ipywidgets
|   `-- video/brownian.mp4  video nộp bài của Bài 1
|-- data/                   abc-11.csv, health.csv, vietnam_gdp_growth_*.csv, vietnam_inflation_*.csv
`-- tests/                  82 test cho 4 bài và toàn website
```

## Chạy trên VS Code
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows;  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload       # mở http://127.0.0.1:8000
```
Nếu PowerShell chặn `activate`: chạy `Set-ExecutionPolicy -Scope Process Bypass` trước. Đổi cổng: `uvicorn main:app --reload --port 5000`.
Trong VS Code có sẵn cấu hình chạy ở `.vscode/launch.json` (F5): web và từng bài.

Chạy test và các tệp nộp bài (cần bản đầy đủ):
```bash
pip install -r requirements-dev.txt
pytest                          # 82 test phải đạt
python regression.py            # Bài 3: in kết quả, xuất biểu đồ seaborn vào static/img/bai3/
python inflation_gdp.py         # Bài 4: in kết quả, xuất biểu đồ seaborn vào static/img/bai4/
python brownian.py --frames 300 --out output/brownian_demo.mp4   # Bài 1: bản thử nhanh
```
Bản ipywidgets của Bài 2 và Bài 3 chạy trong Jupyter hoặc VS Code Interactive Window (mở `dashboard.py` / `regression_widgets.py`, chọn *Run Current File in Interactive Window*).

## Ghi chú về từng bài
- **Bài 1** (code của bạn, giữ nguyên `brownian.py`): bước ngẫu nhiên Gauss 3 chiều, hộp `[-5, 5]³` phản xạ ở thành bằng hàm `reflect`. Video nộp bài: `static/video/brownian.mp4`.
- **Bài 2**: `abc-11.csv` không có tiêu đề và không có ngày (365 dòng × 7 cột). Mỗi dòng được hiểu là một ngày giao dịch, 7 cột là 7 mức giá trong ngày: Mở cửa = cột 1, Đóng cửa = cột 7, Cao nhất / Thấp nhất / Trung bình lấy từ 7 giá; ngày gán liên tiếp từ `2023-01-01`. Đây là giả định, sửa ở `stock.py` nếu đề quy ước khác.
- **Bài 3**: ba mô hình `chol ~ age`, `chol ~ bmi`, `chol ~ age + bmi` (R² lần lượt 0,878; 0,481; 0,882). Chỉ có 18 mẫu nên có thêm R² Leave-One-Out.
- **Bài 4**: Pearson ≈ −0,02, Spearman ≈ −0,04 giữa lạm phát và tăng trưởng GDP (1996–2024). Độ trễ k là `corr(GDP năm t, lạm phát năm t+k)`.

## Đưa lên GitHub
```bash
git init -b main                # nếu chưa có
git add .
git commit -m "4 bai tap Python nang cao"
git remote add origin https://github.com/<ten-ban>/python-nang-cao.git
git push -u origin main
```
`static/video/brownian.mp4` (14 MB) nằm trong repo nên video hiện ngay trên web. GitHub từ chối tệp trên 100 MB.

## Triển khai lên Render
1. Vào <https://dashboard.render.com> → **New → Blueprint** (hoặc **Web Service**) → chọn repo vừa đẩy.
2. Blueprint tự đọc `render.yaml`. Nếu tạo Web Service thủ công, điền:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`
   - Health Check Path: `/healthz`
   - Environment: `PYTHON_VERSION=3.11.9`
3. Bấm **Deploy**. Sau vài phút có địa chỉ dạng `https://python-nang-cao.onrender.com`; mỗi bài nằm ở `/bai1/` … `/bai4/`.

Gói Free của Render "ngủ" sau một thời gian không có truy cập, lần mở đầu có thể chậm khoảng nửa phút.
`requirements.txt` cố ý không có matplotlib, seaborn, pandas, ipywidgets; các thư viện đó chỉ cần ở máy bạn.
