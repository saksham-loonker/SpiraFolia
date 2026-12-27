import numpy as np
from foliation import fold, graph


def test_spread_follows_a_fold():
    """A field whose normal turns by more than a right angle against the outward direction keeps one sign."""
    n = 40
    a = np.linspace(0, np.pi * 1.4, n)
    N = np.zeros((1, 1, n, 3), np.float32)
    N[0, 0, :, 1], N[0, 0, :, 2] = np.cos(a), np.sin(a)
    N *= np.random.default_rng(0).choice([-1.0, 1.0], n)[None, None, :, None]
    seed = np.zeros(n, np.int8)
    seed[0] = np.sign(N[0, 0, 0, 1])
    s = fold._spread(N.reshape(-1, 3), seed, (1, 1, n))
    v = N[0, 0] * s[:, None]
    assert np.allclose(v[:, 1], np.cos(a), atol=1e-6) and np.allclose(v[:, 2], np.sin(a), atol=1e-6)


def test_spread_stops_at_cells_without_data():
    N = np.zeros((1, 1, 5, 3), np.float32)
    N[..., 2] = 1
    N[0, 0, 2] = 0
    seed = np.array([1, 0, 0, 0, 0], np.int8)
    assert list(fold._spread(N.reshape(-1, 3), seed, (1, 1, 5))) == [1, 1, 0, 0, 0]


def test_the_field_decides_only_where_the_axis_cannot():
    class S:
        m, cnt = 2, np.array([10.0, 9.0])
        C = np.array([[0.0, 0.0, 100.0], [0.0, 100.0, 0.0]])
        N = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]])  # radial for the first, tangential for the second
        cell = 8

    none = (np.zeros(0, int),) * 2
    axis = graph.Axis(lambda z: np.zeros((len(z), 3)))
    for f, want in ((-1, [1, -1]), (1, [1, 1])):
        g = graph.assemble(
            S, (*none, np.zeros(0)), (*none, np.zeros(0), np.zeros(0), np.zeros(0)), w_gap=0, axis=axis,
            faces=lambda C, N: np.full(len(C), f, np.int8),
        )
        assert list(g.sign) == want
