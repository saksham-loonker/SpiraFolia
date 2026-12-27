"""The compact solver gives the labels of the plain one: int64 everywhere and one array per quantity, as in 0.5.0."""

import numpy as np
import pytest
from foliation.mincut import mincut
from foliation.solve import SCALE, Problem, narrow


def plain_solve(p, x):
    """The moves of 0.5.0. p.solve(x) must follow them one for one."""
    i, j, d, lo, hi = (np.asarray(v, np.int64) for v in (p.i, p.j, p.d, p.lo, p.hi))
    x, phi = x.copy(), None
    for _ in range(400):
        t = x[j] - x[i]
        R, F = np.where(t >= d, hi, -lo), np.where(t <= d, lo, -hi)
        phi = np.clip(0 if phi is None else phi, -F, R)
        un = np.bincount(j, phi, p.m).astype(np.int64) - np.bincount(i, phi, p.m).astype(np.int64)
        k = np.nonzero(R + F > 0)[0]
        S, val, rest = mincut(p.m, i[k], j[k], (R - phi)[k], (F + phi)[k], un)
        phi = phi.copy()
        phi[k] = R[k] - rest
        if val >= 0:
            return x
        x = x + S
    raise AssertionError


def problem(seed, big):
    r = np.random.RandomState(seed)
    m = r.randint(3, 80)
    n = r.randint(1, 6 * m)
    i, j = r.randint(0, m, n), r.randint(0, m, n)
    d = r.randint(-3, 4, n)
    top = 2**34 if big else 3 * SCALE  # beyond int32, as sums of hand-placed points can be
    lo, hi = r.randint(0, top, n, np.int64), r.randint(0, top, n, np.int64)
    k = (i != j) & (lo + hi > 0)
    return Problem.raw(m, i[k], j[k], d[k], lo[k], hi[k]), r


@pytest.mark.parametrize('seed', range(30))
@pytest.mark.parametrize('big', [False, True])
def test_same_labels_as_the_plain_solver(seed, big):
    p, r = problem(seed, big)
    assert p.i.dtype == np.int32 and p.d.dtype == np.int16
    x = r.randint(-4, 5, p.m)
    y = p.solve(x)
    assert p.optimal and np.array_equal(y, plain_solve(p, x))


@pytest.mark.parametrize('seed', range(20))
def test_contract_sums_parallel_relations(seed):
    p, r = problem(seed, seed % 2 == 0)
    n = r.randint(1, p.m + 1)
    g = r.randint(0, n, p.m)
    c = p.contract(g, n)
    want = {}
    for i, j, d, lo, hi in zip(*(v.tolist() for v in (p.i, p.j, p.d, p.lo, p.hi))):
        a, b = int(g[i]), int(g[j])
        if a == b:
            continue
        if a > b:
            a, b, d, lo, hi = b, a, -d, hi, lo
        s = want.setdefault((a, b, d), [0, 0])
        s[0] += lo
        s[1] += hi
    got = {(i, j, d): [lo, hi] for i, j, d, lo, hi in zip(*(v.tolist() for v in (c.i, c.j, c.d, c.lo, c.hi)))}
    assert got == want and list(got) == sorted(got)


def test_narrow_keeps_large_values():
    assert narrow(np.array([1, -1]), np.int32).dtype == np.int32
    assert narrow(np.array([2**40]), np.int32).tolist() == [2**40]
    assert narrow(np.zeros(0, np.int64), np.int16).dtype == np.int16
