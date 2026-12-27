import itertools
import numpy as np
from foliation import seams
from foliation.solve import Problem


def test_constrained_cut_matches_brute_force():
    r = np.random.default_rng(0)
    for _ in range(40):
        m, n = 8, 16
        i, j = r.integers(0, m, n), r.integers(0, m, n)
        k = i != j
        p = Problem.raw(m, i[k], j[k], r.integers(-1, 2, n)[k], r.integers(0, 50000, n)[k], r.integers(0, 50000, n)[k])
        x = p.solve(np.zeros(m, np.int64))
        cuts = seams.Cuts(p, x)
        up, held = np.zeros(m, bool), np.zeros(m, bool)
        up[0], held[1] = True, True
        S, cost = cuts.margin(up, held)
        E = p.energy(x)
        best = min(
            p.energy(x + np.r_[1, 0, b]) - E for b in itertools.product((0, 1), repeat=m - 2)
        )  # node 0 raised, node 1 held
        assert S[0] and not S[1]
        assert cost == best


def test_relation_moves_a_weak_seam():
    # two pairs of nodes, held together by a seam that is cheap to shift
    p = Problem.raw(4, np.r_[0, 2, 1], np.r_[1, 3, 2], np.r_[0, 0, 0], np.r_[100, 100, 1], np.r_[100, 100, 1])
    x = p.solve(np.zeros(4, np.int64))
    q = seams.extend(p, {(0, 3): (1, 10 / seams.SCALE)})
    y = q.solve(x)
    assert q.optimal and y[3] - y[0] == 1
