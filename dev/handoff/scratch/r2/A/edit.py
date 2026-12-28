import re
def sub(f, old, new, count=1):
    s = open(f).read()
    assert s.count(old) == count, (f, old, s.count(old))
    open(f, 'w').write(s.replace(old, new))

f = 'foliation/mincut.py'
sub(f, '''Unary terms are stored as excess (source arcs) and tcap (sink arcs), so the network has no explicit terminals.
"""''', '''Unary terms are stored as excess (source arcs) and tcap (sink arcs), so the network has no explicit terminals.

Arc numbers and node numbers are int32 and capacities keep the type they are given in: int32 where the two capacities of
every relation add up to less than 2^31, which bounds every residual capacity. Excess and flow are int64.
"""''')
sub(f, '''    rc = np.empty(2 * n, np.int64)
    rev = np.empty(2 * n, np.int32)
    at = np.empty(n, np.int64)''', '''    rc = np.empty(2 * n, cf.dtype)
    rev = np.empty(2 * n, np.int32)
    at = np.empty(n, np.int32)''')
s = open(f).read()
s = s[:s.index('def mincut(')] + '''def network(m, i, j, cf, cr):
    """The arcs of the cut: CSR pointers, heads, residual capacities, reverse arcs and the forward arc of every relation."""
    assert len(i) < 2**30 and m < 2**31 - 1 and cf.dtype == cr.dtype
    return _build(m, i, j, cf, cr)


def cut(m, net, un):
    """Run the flow on a network (its residual capacities are changed). Returns the y mask and the best value."""
    ptr, to, rc, rev, _ = net
    ex = np.maximum(un, 0).astype(np.int64)
    tcap = np.maximum(-un, 0).astype(np.int64)
    neg = int(tcap.sum())
    flow, d, _ = _run(m, ptr, to, rc, rev, ex, tcap)
    return d <= m, int(flow) - neg


def mincut(m, i, j, cf, cr, un):
    """min over y in {0,1}^m of  sum un*y + sum cf (1-y_i) y_j + cr y_i (1-y_j).

    Returns the y mask, the best value (<= 0) and what is left of cf after the flow."""
    t = np.int32 if not len(cf) or int(np.max(cf)) + int(np.max(cr)) < 2**31 else np.int64
    net = network(m, i.astype(np.int32), j.astype(np.int32), cf.astype(t), cr.astype(t))
    y, val = cut(m, net, un)
    return y, val, net[2][net[4]]
'''
open(f, 'w').write(s)

f = 'foliation/solve.py'
sub(f, '''one minimum cut (Bioucas-Dias & Valadao, PUMA).  The flow of each cut is carried over to the next.
"""''', '''one minimum cut (Bioucas-Dias & Valadao, PUMA).  The flow of each cut is carried over to the next.

A relation is stored in 18 bytes (node numbers int32, offset int16, slopes int32; int64 where a value does not fit), and a
cut only builds arcs for the relations that are at their kink: the others are linear around x and enter as unary terms.
"""''')
sub(f, '''import numpy as np
from scipy.sparse''', '''import numba as nb
import numpy as np
from scipy.sparse''')
sub(f, 'from .mincut import mincut\n', 'from .mincut import cut, network\n')
sub(f, '''class Problem:
    @classmethod''', '''def narrow(v, t):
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
    @classmethod''')
s = open(f).read()
a, b = s.index('    def raw(cls'), s.index('    def __init__(self, m, ci')
s = s[:a] + '''    def raw(cls, m, i, j, d, lo, hi):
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

''' + s[b:]
open(f, 'w').write(s)
sub(f, '''        k = (self.i != self.j) & (self.lo + self.hi > 0)
        self.i, self.j, self.d, self.lo, self.hi = (v[k] for v in (self.i, self.j, self.d, self.lo, self.hi))''', '''        k = (self.i != self.j) & (self.lo + self.hi > 0)
        self.i, self.j = narrow(self.i[k], np.int32), narrow(self.j[k], np.int32)
        self.d, self.lo, self.hi = narrow(self.d[k], np.int16), narrow(self.lo[k], np.int32), narrow(self.hi[k], np.int32)''')
sub(f, '''    def energy(self, x):
        return int(self.theta(x[self.j] - x[self.i]).sum())''', '''    def energy(self, x):
        return int(_energy(self.i, self.j, self.d, self.lo, self.hi, np.ascontiguousarray(x, np.int64)))''')
sub(f, '''            L = diags(dg) - A
            M = diags(1 / dg)
            x, _ = cg(L, rhs, x0=x, rtol=1e-3, maxiter=300, M=M)
''', '''            L = diags(dg) - A
            del A
            M = diags(1 / dg)
            x, _ = cg(L, rhs, x0=x, rtol=1e-3, maxiter=300, M=M)
            del L, M
''')
s = open(f).read()
a, b = s.index('        t = x[self.j] - x[self.i]\n        R = np.where'), s.index('    def solve(self, x=None, max_steps')
s = s[:a] + '''        x = np.ascontiguousarray(x, np.int64)
        rel = self.i, self.j, self.d, self.lo, self.hi, x
        slope = np.int32 if self.lo.dtype == np.int32 and self.hi.dtype == np.int32 else np.int64
        cap = np.int32 if not len(self.i) or int(self.lo.max()) + int(self.hi.max()) < 2**31 else np.int64
        phi = getattr(self, 'phi', None)
        phi = np.zeros(len(self.i), slope) if phi is None else phi.astype(slope, copy=False)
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

''' + s[b:]
open(f, 'w').write(s)

f = 'foliation/scroll.py'
sub(f, 'from .solve import SCALE, Problem, cascade\n', 'from .solve import SCALE, Problem, cascade, narrow\n')
sub(f, '''    k = i != j
    i, j, d, w = i[k], j[k], d[k], w[k]
    f = i > j''', '''    k = i != j
    i, j, d, w = i[k].astype(np.int64), j[k].astype(np.int64), d[k], w[k]
    f = i > j''')
sub(f, '''            s.group[k] = q
''', '''            s.group[k] = q.astype(np.int32)
''')
sub(f, '''        s.cont, s.stack = (tuple(np.concatenate(v) for v in zip(*(r[e] for r in R if len(r) > e))) for e in (0, 1))''', '''        def join(e):  # column by column, the parts freed as they are joined
            cols = [list(v) for v in zip(*(r[e] for r in R if len(r) > e))]
            for r in R:
                if len(r) > e:
                    r[e] = None
            out = []
            while cols:
                out.append(np.concatenate(cols.pop(0)))
            return tuple(out)

        s.cont, s.stack = join(0), join(1)''')
s = open(f).read()
a, b = s.index('    def problem(s, a, b, f=1.0):'), s.index('    def sheets(s, x):')
s = s[:a] + '''    def problem(s, a, b, f=1.0):
        i, j, d, _, w = s.cont
        si, sj, sd, up, sw = s.stack
        pi, pj, pd = s.pins
        pw = np.full(len(pi), PIN)
        pd = narrow(pd, np.int16)

        def slopes(steep_up, flat):  # SCALE times the weights of continuity, stacking and pins, in as small a type as fits
            st = np.where(up, steep_up, flat) * sw * f
            parts = w, st, pw
            t = np.int32 if all(not len(v) or SCALE * float(v.max()) < 2**31 - 1 for v in parts) else np.int64
            out, at = np.empty(sum(map(len, parts)), t), 0
            for v in parts:
                for k in range(0, len(v), 1 << 22):
                    q = v[k : k + (1 << 22)].astype(np.float64)
                    out[at : at + len(q)] = np.rint(SCALE * q)
                    at += len(q)
            return out

        return Problem.raw(
            s.n,
            np.concatenate([i, si, pi], dtype=np.int32),
            np.concatenate([j, sj, pj], dtype=np.int32),
            np.concatenate([d, sd, pd], dtype=np.int16 if pd.dtype == np.int16 else np.int64),
            slopes(a, b),
            slopes(b, a),
        )

''' + s[b:]
open(f, 'w').write(s)
sub(f, '''        e = [v.astype(np.int64) for v in (i, j, *s.stack[:2])]''', '''        e = i, j, *s.stack[:2]''')
sub(f, '''            x = c.solve(None if x is None else np.rint(np.bincount(q, x, n) / np.bincount(q, minlength=n)))[q]
''', '''            x = c.solve(None if x is None else np.rint(np.bincount(q, x, n) / np.bincount(q, minlength=n)))[q]
            del c, q
''')
sub(f, '''            r = s.problem(a, b, f[e[2]] * f[e[3]])
            r.phi = p.phi
            x = r.solve(x)
            ok &= r.optimal''', '''            phi = p.phi
            del p  # one full problem in memory at a time
            r = s.problem(a, b, f[e[2]] * f[e[3]])
            r.phi = phi
            del phi
            x = r.solve(x)
            ok &= r.optimal''')
