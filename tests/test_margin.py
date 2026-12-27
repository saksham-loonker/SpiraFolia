import itertools
import numpy as np
from foliation.margin import Margins
from foliation.solve import Problem


def random_problem(rng, m=6, n=11):
    i, j = rng.integers(m, size=(2, n))
    k = i != j
    i, j = i[k], j[k]
    n = len(i)
    lo, hi = rng.integers(0, 40, size=(2, n))
    return Problem.raw(m, i, j, rng.integers(-1, 2, size=n), lo, hi)


def test_one_cut_is_the_exact_margin():
    rng = np.random.default_rng(0)
    for _ in range(60):
        p = random_problem(rng)
        x = p.solve(np.zeros(p.m))
        assert p.optimal
        M = Margins(p, x)
        Z = np.array(list(itertools.product(range(-2, 3), repeat=p.m)))
        E = np.array([p.energy(x + z) for z in Z]) - p.energy(x)
        order = rng.permutation(p.m)
        U, R = order[:2], order[2:4]
        k = (Z[:, U] == 1).all(1) & (Z[:, R] == 0).all(1)
        value, S = M.cut(U, R)
        assert value == E[k].min()
        assert S[U].all() and not S[R].any()
        assert p.energy(x + S) - p.energy(x) == value
        a, b = order[0], order[1]
        wrong = Z[:, a] != Z[:, b]  # any change of the difference
        assert round(M.both([a], [b]) * 20000) == E[wrong].min()
