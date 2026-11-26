"""Bài 1 - Mô phỏng chuyển động Brown của các hạt bụi trong hộp đóng kín.

Mô hình
-------
Mỗi hạt là một bước ngẫu nhiên Gauss 3 chiều (xấp xỉ rời rạc của quá trình Wiener):

    S_n = S_{n-1} + X_n,   X_n ~ N(0, sigma^2 * dt * I_3)

Điều kiện biên (hạt không bay ra khỏi hộp [-L, L]^3): phản xạ ở các thành hộp.
Thay vì kiểm tra từng bước, ta tính đường đi tự do rồi "gập" nó vào hộp bằng
phép phản xạ (gập tam giác). Cách này tương đương chính xác với phản xạ ở thành
hộp, kể cả khi một bước nhảy dài hơn bề rộng hộp, và chạy hoàn toàn vector hoá.

Chạy:
    python brownian.py                # xuất static/video/brownian.mp4
    python brownian.py --frames 300   # bản thử nhanh
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np

HALF_SIZE = 5.0  # hộp là [-5, 5]^3, giống video mẫu


def reflect(x: np.ndarray, half: float = HALF_SIZE) -> np.ndarray:
    """Gập mọi giá trị vào đoạn [-half, half] bằng phản xạ ở hai đầu."""
    period = 4.0 * half
    y = np.mod(x + half, period)
    y = np.where(y > 2.0 * half, period - y, y)
    return y - half


def simulate(
    n_particles: int = 3,
    n_steps: int = 1000,
    sigma: float = 0.15,
    half: float = HALF_SIZE,
    dt: float = 1.0,
    seed: int | None = None,
) -> np.ndarray:
    """Trả về mảng vị trí kích thước (n_steps + 1, n_particles, 3), luôn nằm trong hộp."""
    rng = np.random.default_rng(seed)
    start = rng.uniform(-0.8 * half, 0.8 * half, size=(1, n_particles, 3))
    steps = rng.normal(0.0, sigma * np.sqrt(dt), size=(n_steps, n_particles, 3))
    free_path = np.concatenate([start, start + np.cumsum(steps, axis=0)], axis=0)
    return reflect(free_path, half)


# ----------------------------------------------------------------------------
# Xuất video bằng matplotlib.animation
# ----------------------------------------------------------------------------
CMAPS = ["Blues", "Reds", "Greens", "Purples", "Oranges", "Greys"]
DOT_COLORS = ["darkblue", "darkred", "darkgreen", "indigo", "saddlebrown", "dimgray"]


def make_animation(pos: np.ndarray, half: float = HALF_SIZE, trail: int | None = None, start: int = 0):
    """Dựng FuncAnimation: khung 3D bên trái, ba hình chiếu xy, yz, xz bên phải.

    trail: số điểm gần nhất được giữ lại làm vết (None = giữ toàn bộ đường đi).
    start: khung đầu tiên cần vẽ (dùng để vẽ nối tiếp một video dài).
    """
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    n_frames, n_p, _ = pos.shape
    fig = plt.figure(figsize=(11, 8), dpi=100)
    gs = fig.add_gridspec(3, 2, width_ratios=[2.4, 1], wspace=0.12, hspace=0.5,
                          left=0.03, right=0.97, top=0.95, bottom=0.07)
    ax3 = fig.add_subplot(gs[:, 0], projection="3d")
    ax3.set_xlim(-half, half); ax3.set_ylim(-half, half); ax3.set_zlim(-half, half)
    ax3.set_box_aspect((1, 1, 1))
    ax3.set_xlabel("x"); ax3.set_ylabel("y"); ax3.set_zlabel("z")
    ax3.set_xticks([]); ax3.set_yticks([]); ax3.set_zticks([])

    planes = [(0, 1, "xy"), (1, 2, "yz"), (0, 2, "xz")]
    ax2 = []
    for row, (_, _, name) in enumerate(planes):
        a = fig.add_subplot(gs[row, 1])
        a.set_xlim(-half, half); a.set_ylim(-half, half); a.set_aspect("equal")
        a.set_title(name, fontsize=11, pad=3)
        a.set_xticks([-half, 0, half]); a.set_yticks([-half, 0, half])
        a.grid(True, linestyle=":", alpha=0.7)
        ax2.append(a)

    scat3, scat2, heads3, heads2, labels = [], [], [], [], []
    for j in range(n_p):
        cmap = CMAPS[j % len(CMAPS)]
        p0 = pos[0, j]
        scat3.append(ax3.scatter([p0[0]], [p0[1]], [p0[2]], c=[1.0], cmap=cmap,
                                 vmin=0, vmax=1, s=16, alpha=0.85, depthshade=False))
        heads3.append(ax3.plot([p0[0]], [p0[1]], [p0[2]], "o", ms=7, mfc=DOT_COLORS[j % 6],
                               mec="black", mew=0.8)[0])
        s2, h2 = [], []
        for a, (i, k, _) in zip(ax2, planes):
            s2.append(a.scatter([p0[i]], [p0[k]], c=[1.0], cmap=cmap, vmin=0, vmax=1, s=6))
            h2.append(a.plot([p0[i]], [p0[k]], "o", ms=5, mfc=DOT_COLORS[j % 6],
                             mec="black", mew=0.6)[0])
        scat2.append(s2); heads2.append(h2)

    # Chú thích toạ độ hiện tại: 3 hạt đầu xếp như video mẫu, các hạt sau xếp thêm bên dưới
    slots = [(0.03, 0.965), (0.03, 0.025), (0.33, 0.025), (0.03, 0.995), (0.33, 0.995), (0.60, 0.025)]
    for j in range(n_p):
        x, y = slots[j % len(slots)]
        fig.text(x, y, "●", color=DOT_COLORS[j % 6], fontsize=13, va="center")
        labels.append(fig.text(x + 0.025, y, "", fontsize=11, va="center"))

    def update(f):
        lo = 0 if trail is None else max(0, f - trail + 1)
        seg = pos[lo:f + 1]
        shade = np.linspace(0.25, 1.0, len(seg))  # cũ nhạt -> mới đậm
        for j in range(n_p):
            x, y, z = seg[:, j, 0], seg[:, j, 1], seg[:, j, 2]
            scat3[j]._offsets3d = (x, y, z)
            scat3[j].set_array(shade)
            heads3[j].set_data_3d([x[-1]], [y[-1]], [z[-1]])
            for s, h, (i, k, _) in zip(scat2[j], heads2[j], planes):
                s.set_offsets(np.c_[seg[:, j, i], seg[:, j, k]])
                s.set_array(shade)
                h.set_data([seg[-1, j, i]], [seg[-1, j, k]])
            px, py, pz = pos[f, j]
            labels[j].set_text(f"({px:.2f},{py:.2f},{pz:.2f})")
        fig.suptitle(f"Chuyển động Brown trong hộp kín - bước {f}/{n_frames - 1}", fontsize=10, y=0.995)
        return []

    return fig, FuncAnimation(fig, update, frames=range(start, n_frames), interval=33, blit=False, cache_frame_data=False)


def export_video(pos: np.ndarray, out: Path, fps: int = 30, trail: int | None = None, start: int = 0) -> Path:
    from matplotlib.animation import FFMpegWriter

    out.parent.mkdir(parents=True, exist_ok=True)
    fig, ani = make_animation(pos, trail=trail, start=start)
    writer = FFMpegWriter(fps=fps, codec="libx264", bitrate=2400,
                          extra_args=["-pix_fmt", "yuv420p"])
    t0 = time.time()
    ani.save(str(out), writer=writer,
             progress_callback=lambda i, n: print(f"\r  khung {i + 1}/{n}", end="") if i % 25 == 0 else None)
    print(f"\nĐã lưu {out} ({time.time() - t0:.0f}s)")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--particles", type=int, default=3)
    ap.add_argument("--frames", type=int, default=1000, help="số bước mô phỏng = số khung hình")
    ap.add_argument("--sigma", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=2025)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--trail", type=int, default=None, help="chỉ giữ N điểm gần nhất làm vết")
    ap.add_argument("--start", type=int, default=0, help="chỉ vẽ từ khung này trở đi (để nối video)")
    ap.add_argument("--out", type=Path, default=Path("static/video/brownian.mp4"))
    a = ap.parse_args()

    pos = simulate(a.particles, a.frames, a.sigma, seed=a.seed)
    assert np.all(np.abs(pos) <= HALF_SIZE + 1e-9), "có hạt ra khỏi hộp"
    print(f"{a.particles} hạt, {a.frames} bước, toạ độ lớn nhất = {np.abs(pos).max():.3f} (<= {HALF_SIZE})")
    export_video(pos, a.out, a.fps, a.trail, a.start)


if __name__ == "__main__":
    main()
