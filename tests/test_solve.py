"""The solver must return the global optimum: checked against the exact LP (its polytope is integral)."""

import numpy as np, pytest
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, hstack, identity
from foliation.solve import Problem


def lp_optimum(p):
    n = len(p.i)
    r = np.arange(n)
    D = coo_matrix((np.r_[np.ones(n), -np.ones(n)], (np.r_[r, r], np.r_[p.j, p.i])), (n, p.m))
    A = hstack([D, identity(n), -identity(n)])  # x_j - x_i + u - v = d ;  cost lo u + hi v
    f = linprog(
        np.r_[np.zeros(p.m), p.lo, p.hi],
        A_eq=A.tocsr(),
        b_eq=p.d,
        bounds=[(None, None)] * p.m + [(0, None)] * (2 * n),
        method='highs',
    )
    assert f.status == 0
    return f.fun


@pytest.mark.parametrize('seed', range(40))
def test_global_optimum(seed):
    r = np.random.RandomState(seed)
    m = r.randint(3, 60)
    nc, ns = r.randint(1, 4 * m), r.randint(1, 4 * m)
    p = Problem(
        m,
        r.randint(0, m, nc),
        r.randint(0, m, nc),
        r.rand(nc),
        r.randint(-1, 2, nc),
        r.randint(0, m, ns),
        r.randint(0, m, ns),
        r.rand(ns),
        a=1.0,
        b=r.choice([0.02, 0.3]),
    )
    x = p.solve()
    assert p.optimal
    assert abs(p.energy(x) - lp_optimum(p)) < 0.5


def test_any_start_reaches_the_same_energy():
    r = np.random.RandomState(7)
    m = 80
    p = Problem(
        m,
        r.randint(0, m, 200),
        r.randint(0, m, 200),
        r.rand(200),
        np.zeros(200, int),
        r.randint(0, m, 200),
        r.randint(0, m, 200),
        r.rand(200),
    )
    e = {p.energy(p.solve(x)) for x in (None, np.zeros(m), r.randint(-9, 9, m))}
    assert len(e) == 1


@pytest.mark.parametrize('seed', range(25))
def test_mincut_matches_scipy(seed):
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_flow
    from foliation.mincut import mincut

    r = np.random.RandomState(seed)
    m = r.randint(2, 200)
    n = r.randint(1, 6 * m)
    i, j, c, b, un = (
        r.randint(0, m, n),
        r.randint(0, m, n),
        r.randint(0, 50, n),
        r.randint(0, 50, n) * (r.rand(n) < 0.5),
        r.randint(-60, 60, m),
    )
    k = i != j
    i, j, c, b = i[k], j[k], c[k], b[k]
    y, val, rest = mincut(m, i, j, c, b, un)
    assert (
        val == (un * y).sum() + (c * (~y[i] & y[j])).sum() + (b * (y[i] & ~y[j])).sum()
    )  # the reported value is attained
    assert (
        (rest >= 0).all() and (rest <= c + b).all() and (rest[~y[i] & y[j]] == 0).all()
    )  # a valid flow that fills the cut
    pos, neg = np.nonzero(un > 0)[0], np.nonzero(un < 0)[0]
    G = coo_matrix(
        (
            np.r_[c, b, un[pos], -un[neg]],
            (np.r_[i, j, np.full(len(pos), m), neg], np.r_[j, i, pos, np.full(len(neg), m + 1)]),
        ),
        (m + 2, m + 2),
    ).tocsr()
    f = maximum_flow(csr_matrix((G.data.astype(np.int32), G.indices, G.indptr), G.shape), m, m + 1).flow_value
    assert val == f - (-un[neg]).sum()  # and it is the minimum
