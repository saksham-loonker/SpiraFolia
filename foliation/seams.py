"""Weakest-seam solve (off by default, see OPTION in scroll.py).

After the solve, many slips are cheap: a seam of little total weight separates two large sheets that are consistent in
themselves. Every such seam is found as a constrained minimum cut in the residual graph of the last solve (raise one sheet,
hold the other). The lasagna density is then integrated only for the stacked pairs that cross the seam; if many of them agree
on the number of wraps, one relation between the two sheets is added, and the problem is solved again from where it was."""

import time
import numpy as np
from scipy.ndimage import map_coordinates
from . import io
from .mincut import mincut
from .solve import SCALE, Problem

GRAD = (
    'https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/lasagna/'
    '20260411134726-lasagna-20260419180421-L2/PHercParis4-20260411134726-las-sd2-5b17ff6c_grad_mag.ome.zarr'
)
STEP = 4  # voxels of the surface prediction per voxel of the density
BIG = 10**12  # forces a node to one side of a cut

DEFAULTS = dict(
    path=GRAD,
    size=20000,  # ridge points of a large sheet
    link=2.0,  # stacking weight between two large sheets that makes them neighbours
    seams=300,  # most sheet pairs tried per round
    cap=3000.0,  # largest margin (in stacking weights) that still counts as a weak seam
    pairs=20,  # stacked pairs that must cross a seam
    agree=0.6,  # share of them that must round to the same shift
    off=0.3,  # largest distance of the median from that shift
    beta=1.0,  # weight per unit of crossing stacking weight times (2 agree - 1)
    rounds=3,
    keep=1,  # 0: also leave out pooled relations that confirm the current numbers
)


def options(text):
    """'1' or 'name=value,...' on top of DEFAULTS."""
    o = dict(DEFAULTS)
    for item in text.split(','):
        if '=' in item:
            k, v = item.split('=', 1)
            o[k] = type(DEFAULTS[k])(v)
    return o


def density(s, J, path):
    """Every stacked pair of patches of the problem: its two nodes, the cut jump, the stacking weight and the integral of the
    lasagna density between the two patches (times the cosine to their normal), nan where there is no data."""
    vol = io.Volume(path, '4')
    lo = s.origin // STEP
    G = vol.read(lo, (s.origin + s.shape + STEP - 1) // STEP + 1).astype(np.float32)
    seen = (G > 0).astype(np.float32)
    patches = {k: s.load('patches', k) for k in J.at}
    CN = {k: (p['C'].astype(np.float32), p['N'].astype(np.float32)) for k, p in patches.items()}
    out = []
    for k in J.at:
        r = s.load('relations', k)
        i, j = J.nodes(k, r, 'si'), J.nodes(k, r, 'sj')
        u = np.nonzero((i >= 0) & (j >= 0) & (i != j))[0]
        ends = []
        for e in ('si', 'sj'):
            idx, step = r[e][u], r[e + 'k'][u]
            C, N = np.zeros((len(u), 3), np.float32), np.zeros((len(u), 3), np.float32)
            for t in (-1, 0, 1):
                m = step == t
                if m.any():
                    C[m], N[m] = CN[k + t][0][idx[m]], CN[k + t][1][idx[m]]
            ends.append((C, N))
        (A, Na), (B, Nb) = ends
        D = B - A
        n = Na + np.where(np.einsum('ij,ij->i', Na, Nb) < 0, -1, 1)[:, None] * Nb
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]
        h = np.abs(np.einsum('ij,ij->i', D, n))
        g, w = np.zeros(len(u), np.float32), np.zeros(len(u), np.float32)
        for t in (np.arange(8) + 0.5) / 8:
            q = (A + t * D + s.origin) / STEP - lo - 0.5 + 0.5 / STEP
            v = map_coordinates(G, q.T, order=1, mode='nearest')
            m = map_coordinates(seen, q.T, order=1, mode='nearest')
            g += v
            w += m
        val = np.where(w > 0.9 * 8, g / np.maximum(w, 1e-6) * h, np.nan)
        out.append((i[u], j[u], r['sc'][u].astype(np.int64), r['sw'][u].astype(np.float32), val.astype(np.float32)))
    return tuple(np.concatenate(v) for v in zip(*out))


class Cuts:
    """Constrained minimum cuts in the residual graph of an optimal labelling."""

    def __init__(s, p, x):
        S, gain = p.best_move(x)  # leaves a flow in p.phi that fits x
        s.optimal = gain == 0
        t = x[p.j] - x[p.i]
        R = np.where(t >= p.d, p.hi, -p.lo)
        F = np.where(t <= p.d, p.lo, -p.hi)
        phi = p.phi
        s.un = np.rint(np.bincount(p.j, phi, p.m) - np.bincount(p.i, phi, p.m)).astype(np.int64)
        k = np.nonzero(R + F > 0)[0]
        s.m, s.i, s.j, s.cf, s.cr = p.m, p.i[k], p.j[k], (R - phi)[k], (F + phi)[k]
        s.p, s.x, s.E = p, x, p.energy(x)

    def margin(s, up, held):
        """Cheapest set to raise that contains `up` and avoids `held`, and what it costs."""
        un = s.un.copy()
        un[up] -= BIG
        un[held] += BIG
        S = mincut(s.m, s.i, s.j, s.cf, s.cr, un)[0]
        return S, s.p.energy(s.x + S) - s.E


def pool(o, S, x, pairs, unit, diag=None):
    """The shift of S against the rest that the density across the seam asks for, or None."""
    i, j, sc, sw, val = pairs
    a, b = S[i], S[j]
    k = np.nonzero((a != b) & np.isfinite(val))[0]
    if len(k) < o['pairs']:
        if diag is not None:
            diag.append((len(k), np.nan, np.nan, np.nan))
        return None
    e = (val[k] / unit - (x[j[k]] - x[i[k]] - sc[k])) * np.where(b[k], 1.0, -1.0)
    med = float(np.median(e))
    shift = int(np.rint(med))
    share = float((np.rint(e) == shift).mean())
    spread = float(np.percentile(e, 75) - np.percentile(e, 25))
    if diag is not None:
        diag.append((len(k), med, share, float(sw[k].sum())))
    if share < o['agree'] or abs(med - shift) > o['off'] or abs(shift) > 2:
        return None
    w = o['beta'] * float(sw[k].sum()) * max(2 * share - 1, 0)
    return (shift, w, len(k), share, spread, med) if w > 0 else None


def neighbours(o, J, x, q, size):
    """Pairs of large sheets that are stacked on each other, the firmest first."""
    i, j, _, _, w = J.stack
    a, b = q[i], q[j]
    big = size >= o['size']
    k = (a != b) & big[a] & big[b]
    n = len(size)
    key = np.minimum(a[k], b[k]).astype(np.int64) * n + np.maximum(a[k], b[k])
    u, inv = np.unique(key, return_inverse=True)
    W = np.bincount(inv, w[k], len(u))
    od = np.argsort(W, kind='stable')  # weakest contact first
    od = od[W[od] >= o['link']][: o['seams']]
    return [(int(u[v] // n), int(u[v] % n)) for v in od], int(big.sum())


def refine(s, J, p, x, o, log):
    """`p`, `x`: the last problem of the joint solve and its optimum. Returns the new labelling and whether it is certified."""
    t0 = time.time()
    pairs = density(s, J, o['path'])
    i, j, sc, _, val = pairs
    ok = (x[j] - x[i] - sc == 1) & np.isfinite(val)
    unit = float(np.median(val[ok]))
    q25, q75 = np.percentile(val[ok], (25, 75))
    log(
        f'seams: {len(val)} stacked pairs, density on {np.isfinite(val).mean():.3f} of them, one wrap = {unit:.0f} '
        f'(quartiles {q25:.0f}, {q75:.0f}; {(np.rint(val[ok] / unit) == 1).mean():.3f} round to one) [{time.time() - t0:.0f} s]'
    )
    x0, added = x, {}  # (node, node) -> (difference asked, weight)
    base = p
    optimal = True
    for it in range(o['rounds']):
        t0 = time.time()
        now = extend(base, added)
        now.phi = p.phi if len(p.i) == len(now.i) else np.r_[base.phi, np.zeros(len(now.i) - len(base.i))]
        cuts = Cuts(now, x)
        base.phi = now.phi[: len(base.i)]
        q = J.sheets(x)
        size = np.bincount(q, J.cnt)
        todo, nbig = neighbours(o, J, x, q, size)
        cross = np.nonzero((q[pairs[0]] != q[pairs[1]]) & (x[pairs[1]] - x[pairs[0]] - pairs[2] == 1))[0]  # only these can cross a seam between two sheets
        sub = tuple(v[cross] for v in pairs)
        order = np.lexsort((-J.cnt, q))  # the heaviest node of every sheet
        head = order[np.r_[True, q[order][1:] != q[order][:-1]]]
        margins, found, changed, diag = [], {}, 0, []
        for a, b in todo:
            A, B = q == a, q == b
            u, v = head[a], head[b]
            for up, held, sign in ((A, B, -1), (B, A, 1)):  # raising A lowers x_B - x_A
                t1 = time.time()
                S, m = cuts.margin(up, held)
                margins.append(m / SCALE)
                if len(margins) <= 4:
                    log(f'  cut {len(margins)}: {time.time() - t1:.1f} s, {int(S.sum())} nodes, cost {m / SCALE:.1f}')
                r = pool(o, S, x, sub, unit, diag) if m / SCALE < o['cap'] else None
                if r is None or (r[0] == 0 and not o['keep']):
                    continue
                d = int(x[v] - x[u] + sign * r[0])
                key = (int(u), int(v))
                if key not in found or r[1] > found[key][1]:
                    found[key] = (d, r[1], r, m / SCALE)
        new = dict(added)
        for key, (d, w, r, m) in found.items():
            new[key] = (d, w)
        shifts = [f for f in found.values() if f[2][0] != 0]
        log(
            f'seams round {it + 1}: {nbig} large sheets, {len(todo)} neighbour pairs, margins quartiles '
            f'{np.percentile(margins, (25, 50, 75)).round(1).tolist() if margins else []}, {len(found)} relations '
            f'pooled, {len(shifts)} of them ask for a shift [{time.time() - t0:.0f} s]'
        )
        for d, w, r, m in sorted(shifts, key=lambda f: -f[1])[:10]:
            log(f'  shift {r[0]:+d} weight {w:.0f} margin {m:.1f} pairs {r[2]} agree {r[3]:.2f} median {r[5]:+.2f}')
        if diag:
            d = np.array(diag)
            log(f'  pooled {len(d)} weak seams: crossing pairs quartiles {np.nanpercentile(d[:, 0], (25, 50, 75)).tolist()}, with enough pairs {int(np.isfinite(d[:, 1]).sum())}, median shift (rounded) counts {dict(zip(*np.unique(np.rint(d[np.isfinite(d[:, 1]), 1]), return_counts=True)))}, agreement quartiles {np.nanpercentile(d[:, 2], (25, 50, 75)).round(2).tolist() if np.isfinite(d[:, 2]).any() else []}')
        for r in sorted((r for r in diag if np.isfinite(r[1]) and abs(np.rint(r[1])) >= 1), key=lambda r: -r[2])[:12]:
            log(f'  candidate: pairs {r[0]} median {r[1]:+.2f} agree {r[2]:.2f} crossing weight {r[3]:.0f}')
        if not found:
            break
        t0 = time.time()
        added = new
        now = extend(base, added)
        now.phi = np.r_[base.phi, np.zeros(len(now.i) - len(base.i))]
        y = now.solve(x)
        optimal = now.optimal
        p = now
        changed = int(min((y - x != np.median(y - x)).sum(), len(x)))
        log(f'seams round {it + 1}: {changed} nodes changed, {now.steps} cuts [{time.time() - t0:.0f} s]')
        x = y
        if not changed:
            break
    moved = (x - x0) - int(np.median(x - x0))
    log(f'seams: {int((moved != 0).sum())} of {len(x)} nodes differ from the plain solve')
    return x, optimal


def extend(p, added):
    """`p` with one relation |x_v - x_u - d| of weight w for every entry of `added`."""
    if not added:
        return Problem.raw(p.m, p.i, p.j, p.d, p.lo, p.hi)
    u, v = (np.array([k[n] for k in added], np.int64) for n in (0, 1))
    d = np.array([a[0] for a in added.values()], np.int64)
    w = np.rint(SCALE * np.array([a[1] for a in added.values()])).astype(np.int64)
    return Problem.raw(p.m, np.r_[p.i, u], np.r_[p.j, v], np.r_[p.d, d], np.r_[p.lo, w], np.r_[p.hi, w])
