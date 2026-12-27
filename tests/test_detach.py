import numpy as np
from foliation import detach


def scene(middle):
    """Two flat walls 10 voxels apart and between them, over the middle half, a sheet at distance `middle` from the first one.

    Patches every 4 voxels; a stacking goes from each wall patch to what lies straight above it."""
    g = np.arange(0, 80, 4)
    Y, X = (v.ravel() for v in np.meshgrid(g, g, indexing='ij'))
    inside = (Y >= 24) & (Y < 56) & (X >= 24) & (X < 56)
    n, m = len(Y), inside.sum()
    A, B = np.arange(n), n + np.arange(n)
    S = 2 * n + np.arange(m)
    C = np.zeros((2 * n + m, 3))
    C[:, 1], C[:, 2] = np.r_[Y, Y, Y[inside]], np.r_[X, X, X[inside]]
    C[B, 0], C[S, 0] = 10, middle
    q = np.r_[np.zeros(n, int), np.ones(n, int), np.full(m, 2)]
    x = np.r_[np.zeros(n, int), np.full(n, 2), np.ones(m, int)]
    i = np.r_[A[inside], S, A[~inside]]
    j = np.r_[S, B[inside], B[~inside]]
    dist = np.r_[np.full(m, middle), np.full(m, 10 - middle), np.full(n - m, 10)].astype(float)
    stack = (i, j, np.ones(len(i)), dist, np.zeros(len(i), int))
    cont = (np.zeros(0, int),) * 4
    return C, np.full(len(q), 20.0), q, x, stack, cont


def run(C, cnt, q, x, stack, cont, **o):
    return detach.find(C, cnt, q, x, stack, cont, dict(detach.options('on'), smax=2000, **o))[0]


def test_strip_between_direct_neighbours():
    C, cnt, q, x, stack, cont = scene(5)
    # a second pair of large sheets elsewhere gives the local distance between wraps
    n = len(q)
    C2 = C[:400] + [30, 0, 0]
    C3 = C[:400] + [40, 0, 0]
    k = np.arange(400)
    C, cnt, q, x = np.r_[C, C2, C3], np.r_[cnt, np.full(800, 20.0)], np.r_[q, np.full(400, 3), np.full(400, 4)], np.r_[
        x, np.full(400, 5), np.full(400, 6)
    ]
    more = (n + k, n + 400 + k, np.ones(400), np.full(400, 10.0), np.zeros(400, int))
    stack = tuple(np.r_[a, b] for a, b in zip(stack, more))
    assert list(run(C, cnt, q, x, stack, cont)) == [False, False, True, False, False]
    assert not run(C, cnt, q, x, stack, cont, far=0.5).any()


def test_wrap_with_a_hole_is_kept():
    C, cnt, q, x, stack, cont = scene(10)
    i, j, w, dist, sc = stack
    C[q == 1, 0] = 20
    dist = np.where(q[j] == 1, np.where(q[i] == 0, 20.0, 10.0), dist)  # through the hole: two wraps
    n = len(q)
    k = np.arange(400)
    C, cnt, q, x = (
        np.r_[C, C[:400] + [30, 0, 0], C[:400] + [40, 0, 0]],
        np.r_[cnt, np.full(800, 20.0)],
        np.r_[q, np.full(400, 3), np.full(400, 4)],
        np.r_[x, np.full(400, 5), np.full(400, 6)],
    )
    stack = tuple(
        np.r_[a, b]
        for a, b in zip((i, j, w, dist, sc), (n + k, n + 400 + k, np.ones(400), np.full(400, 10.0), np.zeros(400, int)))
    )
    assert not run(C, cnt, q, x, stack, cont).any()


def test_open_variant():
    C, cnt, q, x, stack, cont = scene(5)
    assert run(C, cnt, q, x, stack, cont, open=1)[2]
    assert detach.options('') is None
