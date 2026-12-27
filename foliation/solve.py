"""Globally optimal integer layer indices.

    minimise   sum_cont  w |x_j - x_i - d|  +  sum_stack  w ( a max(0, 1 - (x_j - x_i)) + b max(0, (x_j - x_i) - 1) )

Every term is convex in an integer difference, so the energy is L-natural convex: a labelling that no single
"add 1 (or subtract 1) on some subset of nodes" move improves is a GLOBAL minimum (Murota), and the best such move is
one minimum cut (Bioucas-Dias & Valadao, PUMA).  The flow of each cut is carried over to the next.

A relation is stored in 18 bytes (node numbers int32, offset int16, slopes int32; int64 where a value does not fit), and a
cut only builds arcs for the relations that are at their kink: the others are linear around x and enter as unary terms.
"""

import numba as nb
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import cg
from .mincut import cut, network

SCALE = 20000  # integer capacities


def narrow(v, t):
    """v as type t if every value fits, else as int64."""
    v = np.asarray(v)
    if v.dtype != t and len(v):
        r = np.iinfo(t)
        if v.min() < r.min or v.max() > r.max:
            return v.astype(np.int64, copy=False)
    return v.astype(t, copy=False)


@nb.njit(cache=True)
def _energy(i, j, d, lo, hi, x):
    e = 0
    for k in range(len(i)):
        r = x[j[k]] - x[i[k]] - d[k]
        e += -r * lo[k] if r < 0 else r * hi[k]
    return e


@nb.njit(cache=True)
def _slopes(i, j, d, lo, hi, x, phi, un):
    """Clip the flow of the last cut into the subdifferential at x, add it to the unary terms and count the relations at
    their kink (cost if only j moves, plus cost if only i moves, above zero)."""
    n = 0
    for k in range(len(i)):
        t = x[j[k]] - x[i[k]]
        R = hi[k] if t >= d[k] else -lo[k]
        F = lo[k] if t <= d[k] else -hi[k]
        p = min(max(np.int64(phi[k]), -F), R)
        phi[k] = p
        un[j[k]] += p
        un[i[k]] -= p
        n += R + F > 0
    return n


@nb.njit(cache=True)
def _edges(i, j, d, lo, hi, x, phi, ei, ej, cf, cr):
    n = 0
    for k in range(len(i)):
        t = x[j[k]] - x[i[k]]
        R = hi[k] if t >= d[k] else -lo[k]
        F = lo[k] if t <= d[k] else -hi[k]
        if R + F > 0:
            ei[n], ej[n] = i[k], j[k]
            cf[n], cr[n] = R - phi[k], F + phi[k]
            n += 1


@nb.njit(cache=True)
def _flows(i, j, d, lo, hi, x, phi, rc, at):
    """phi of the relations at their kink: the forward capacity minus what the flow left of it."""
    n = 0
    for k in range(len(i)):
        t = x[j[k]] - x[i[k]]
        R = hi[k] if t >= d[k] else -lo[k]
        F = lo[k] if t <= d[k] else -hi[k]
        if R + F > 0:
            phi[k] = R - rc[at[n]]
            n += 1


@nb.njit(cache=True)
def _keys(i, j, d, group, n, key):
    """(group pair, offset) of every relation in the direction x_j - x_i with i < j, -1 for those inside a group."""
    for k in range(len(i)):
        a, b, c = group[i[k]], group[j[k]], np.int64(d[k])
        if a == b:
            key[k] = -(2**62)
        else:
            if a > b:
                a, b, c = b, a, -c
            key[k] = (a * n + b) * 8 + (c + 3)


@nb.njit(cache=True)
def _add(i, j, group, lo, hi, at, slo, shi):
    """Sum the slopes of the relations that fall together; at[k] is the place of relation k."""
    for k in range(len(i)):
        a, b = group[i[k]], group[j[k]]
        if a != b:
            q = at[k]
            slo[q] += lo[k] if a < b else hi[k]
            shi[q] += hi[k] if a < b else lo[k]


class Problem:
    @classmethod
    def raw(cls, m, i, j, d, lo, hi):
        p = cls.__new__(cls)
        p.m = m
        p.i, p.j, p.d, p.lo, p.hi = narrow(i, np.int32), narrow(j, np.int32), narrow(d, np.int16), narrow(lo, np.int32), narrow(hi, np.int32)
        return p

    def contract(self, group, n):
        """The same energy restricted to labellings that are constant on every group."""
        group = np.ascontiguousarray(group, np.int64)
        key = np.empty(len(self.i), np.int64)
        _keys(self.i, self.j, self.d, group, n, key)
        u = np.sort(key)
        first = np.ones(len(u), bool)
        first[1:] = u[1:] != u[:-1]
        first &= u != -(2**62)
        u = u[first]
        del first
        at = np.empty(len(key), np.int32)
        for a in range(0, len(key), 1 << 22):
            at[a : a + (1 << 22)] = np.searchsorted(u, key[a : a + (1 << 22)])
        del key
        lo, hi = np.zeros(len(u), np.int64), np.zeros(len(u), np.int64)
        _add(self.i, self.j, group, self.lo, self.hi, at, lo, hi)
        del at
        ij = u // 8
        d = (u % 8 - 3).astype(np.int16)
        del u
        lo, hi = narrow(lo, np.int32), narrow(hi, np.int32)
        return Problem.raw(n, (ij // n).astype(np.int32), (ij % n).astype(np.int32), d, lo, hi)

    def __init__(self, m, ci, cj, cw, cd, si, sj, sw, a=1.0, b=0.001, sc=0):
        self.m = m
        self.i = np.r_[ci, si].astype(np.int64)
        self.j = np.r_[cj, sj].astype(np.int64)
        ns = len(si)
        self.d = np.r_[
            np.asarray(cd, np.int64), np.zeros(ns, np.int64) + 1 + sc
        ]  # the kink (sc: index jump where a stacking pair straddles the cut)
        self.lo = np.rint(SCALE * np.r_[cw, a * np.asarray(sw)]).astype(np.int64)  # slope below the kink
        self.hi = np.rint(SCALE * np.r_[cw, b * np.asarray(sw)]).astype(np.int64)  # slope above the kink
        k = (self.i != self.j) & (self.lo + self.hi > 0)
        self.i, self.j = narrow(self.i[k], np.int32), narrow(self.j[k], np.int32)
        self.d, self.lo, self.hi = narrow(self.d[k], np.int16), narrow(self.lo[k], np.int32), narrow(self.hi[k], np.int32)

    def energy(self, x):
        return int(_energy(self.i, self.j, self.d, self.lo, self.hi, np.ascontiguousarray(x, np.int64)))

    def warm(self, iters=12, x=None):
        """IRLS on the real relaxation, rounded."""
        m = self.m
        x = np.zeros(m) if x is None else x.astype(float)
        nc, comp = connected_components(coo_matrix((np.ones(len(self.i)), (self.i, self.j)), (m, m)), directed=False)
        w = np.maximum(self.lo, self.hi) / SCALE
        for it in range(iters):
            r = x[self.j] - x[self.i] - self.d
            if it:
                w = np.where(r < 0, self.lo, self.hi) / SCALE / np.maximum(np.abs(r), 0.05) + 1e-6
            A = coo_matrix((np.r_[w, w], (np.r_[self.i, self.j], np.r_[self.j, self.i])), (m, m)).tocsr()
            dg = np.asarray(A.sum(1)).ravel() + 1e-6
            rhs = np.bincount(self.j, w * self.d, m) - np.bincount(self.i, w * self.d, m)
            L = diags(dg) - A
            del A
            M = diags(1 / dg)
            x, _ = cg(L, rhs, x0=x, rtol=1e-3, maxiter=300, M=M)
            del L, M
        x -= np.bincount(comp, x, nc)[comp] / np.maximum(np.bincount(comp, minlength=nc)[comp], 1)
        return x

    def best_move(self, x):
        """The subset S minimising E(x + 1_S), by one minimum cut. Returns (S mask, gain >= 0).

        phi holds one slope per relation, always inside the subdifferential of its term at x. It is the flow of the cut, and
        since a cut edge is saturated it stays valid after the move, so the next cut continues where this one stopped."""
        x = np.ascontiguousarray(x, np.int64)
        rel = self.i, self.j, self.d, self.lo, self.hi, x
        slope = np.int32 if self.lo.dtype == np.int32 and self.hi.dtype == np.int32 else np.int64
        cap = np.int32 if not len(self.i) or int(self.lo.max()) + int(self.hi.max()) < 2**31 else np.int64
        phi = getattr(self, 'phi', None)
        phi = np.zeros(len(self.i), slope) if phi is None else narrow(phi, slope)
        un = np.zeros(self.m, np.int64)
        n = _slopes(*rel, phi, un)
        ei, ej = np.empty(n, np.int32), np.empty(n, np.int32)
        cf, cr = np.empty(n, cap), np.empty(n, cap)
        _edges(*rel, phi, ei, ej, cf, cr)
        net = network(self.m, ei, ej, cf, cr)
        del ei, ej, cf, cr
        S, val = cut(self.m, net, un)
        _flows(*rel, phi, net[2], net[4])
        self.phi = phi
        return (S, -val) if val < 0 else (np.zeros(self.m, bool), 0)

    def solve(self, x=None, max_steps=400, log=None):
        """Moves until no cut improves. The energy depends on differences only, so lowering a subset equals raising the rest: one failed cut proves optimality."""
        x = np.rint(self.warm() if x is None else x).astype(np.int64)
        E = self.energy(x)
        self.optimal = False
        self.steps = 0
        while not self.optimal and self.steps < max_steps:
            S, gain = self.best_move(x)
            self.steps += 1
            self.optimal = gain == 0
            if gain:
                x = x + S
                E2 = self.energy(x)
                assert E2 == E - gain, (E, E2, gain)
                if log:
                    log(f'  cut {self.steps:3d} moved {int(min(S.sum(), self.m - S.sum())):7d}  E {E} -> {E2}')
                E = E2
        return x


def cascade(C, ci, cj, cw, cd, si, sj, sizes, wmin=0.3):
    """Patches that share a coarse cell and touch firmly move together. A group that is stacked on itself is split at the next
    smaller cell size, after the last size into single patches."""
    m = len(C)
    g = np.arange(m)
    left = np.ones(m, bool)
    firm = (cw > wmin) & (cd == 0)
    off = m
    for size in sizes:
        q = (C // size).astype(np.int64)
        q = (q[:, 0] << 42) | (q[:, 1] << 21) | q[:, 2]
        k = firm & left[ci] & left[cj] & (q[ci] == q[cj])
        n, h = connected_components(coo_matrix((np.ones(k.sum(), np.int8), (ci[k], cj[k])), (m, m)), directed=False)
        bad = np.zeros(n, bool)
        t = h[si] == h[sj]
        bad[h[si[t]]] = True
        ok = left & ~bad[h]
        g[ok] = off + h[ok]
        off += n
        left &= ~ok
    return np.unique(g, return_inverse=True)[1]


def solve_multilevel(p, C, g, sizes=(48, 24), log=None):
    """Coarse to fine; the last level is the full problem, so its failed move still certifies the global optimum."""
    x = None
    for size in sizes:
        q = cascade(C, g.ci, g.cj, g.cw, g.cd, g.si, g.sj, (size,))
        n = int(q.max()) + 1
        c = p.contract(q, n)
        if x is not None:
            x = np.rint(np.bincount(q, x, n) / np.bincount(q, minlength=n))
        if log:
            log(f' level {size}: {n} nodes, {len(c.i)} relations')
        x = c.solve(x, log=log)[q]
    return p.solve(x, log=log)


def layers(s, regraph, a=1.0, b=0.001, axis=None, settle=8000, log=None):
    """Graph, problem, optimal layer indices, sheets and the ridge patches worth meshing.

    A second pass lets the stacking relations of a sheet with fewer than `settle` ridge points count in proportion to
    its size. Debris wedged between two wraps then no longer outvotes a large sheet; if it ends up on an index that is
    already taken, it is left out of the mesh. If the direction of winding is unknown (axis.hand None) both are tried on the
    coarsest level and the one the data contradict less is solved in full."""

    def problem(g):
        return Problem(g.m, g.ci, g.cj, g.cw, g.cd, g.si, g.sj, g.sw, a, b, g.sc)

    if axis is not None and axis.hand is None:
        E = {}
        for h in (1, -1):
            axis.hand = h
            g = regraph(axis)
            p = problem(g)
            q = cascade(s.C, g.ci, g.cj, g.cw, g.cd, g.si, g.sj, (48,))
            c = p.contract(q, int(q.max()) + 1)
            E[h] = p.energy(c.solve()[q])
        axis.hand = min(E, key=E.get)
        if log:
            log(f'direction of winding: {axis.hand:+d} (energy {E[1]} for +1, {E[-1]} for -1)')
    g = regraph(axis)
    p = problem(g)
    x = solve_multilevel(p, s.C, g, log=log)
    first = p.optimal
    size = lambda x: (lambda q: (q, np.bincount(q, s.cnt)[q]))(sheets(g.m, g.ci, g.cj, g.cd, g.cw, x, 0.05))
    q, n = size(x)
    if settle:
        f = np.minimum(n / settle, 1.0)
        w = g.sw
        g.sw = w * f[g.si] * f[g.sj]
        r = problem(g)
        r.phi = p.phi if len(r.i) == len(p.i) else None
        p = r
        x = p.solve(x, log=log)
        p.optimal &= first
        g.sw = w
        q, n = size(x)
    bad = x[g.sj] - x[g.si] < 1 + g.sc
    bad &= g.sw > 0.3
    loose = np.zeros(int(q.max()) + 1, bool)
    for i in (g.si[bad], g.sj[bad]):
        loose[q[i[n[i] < settle]]] = True
    return g, p, x, q, ~loose[q]


def sheets(m, ci, cj, cd, cw, x, wmin=0.0):
    """Connected sheets: continuity edges the optimum kept."""
    k = (x[cj] - x[ci] == cd) & (cw > wmin)
    return connected_components(coo_matrix((np.ones(k.sum(), np.int8), (ci[k], cj[k])), (m, m)), directed=False)[1]
