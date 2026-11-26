import numpy as np

from brownian import HALF_SIZE, reflect, simulate


def test_reflect_inside_box():
    x = np.linspace(-1000, 1000, 100001)
    y = reflect(x)
    assert y.min() >= -HALF_SIZE and y.max() <= HALF_SIZE


def test_reflect_known_values():
    assert reflect(np.array([5.5]))[0] == 4.5
    assert reflect(np.array([-5.5]))[0] == -4.5
    assert reflect(np.array([12.0]))[0] == -2.0  # 12 -> 10 - 2 sau hai lần phản xạ


def test_particles_never_leave_box():
    for sigma in (0.05, 0.15, 2.0, 30.0):  # kể cả bước nhảy dài hơn cả hộp
        pos = simulate(4, 2000, sigma, seed=1)
        assert np.abs(pos).max() <= HALF_SIZE


def test_shape_and_reproducibility():
    a = simulate(3, 100, seed=7)
    assert a.shape == (101, 3, 3)
    assert np.array_equal(a, simulate(3, 100, seed=7))


def test_increments_are_gaussian_in_free_regime():
    pos = simulate(1, 200, 0.01, half=1000.0, seed=3)  # hộp rất lớn: không phản xạ
    d = np.diff(pos[:, 0, :], axis=0)
    assert abs(d.std() - 0.01) < 0.002
