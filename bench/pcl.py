"""Point collections written by foliation-pcl against the references of tests 1 and 2.

    python bench/pcl.py PHerc0139 ROOT WORK FOLDER
    python bench/pcl.py PHercParis4 ROOT WORK FOLDER

FOLDER holds relative_windings.json, and same_windings.json if there is one. Each pair of points that follow each other in a collection is a
claim: the windings of the two points differ by the difference of their wind_a (relative) or not at all (same). A pair is
checked where both points lie on the same hand-made segment (PHercParis4: a segment point within 8 voxels, and within 3
along its normal) or near the same group of traces (PHerc0139, as in winding.py: a trace point within 8 voxels), and is
right if the references differ by the same number of windings."""

import argparse
import json
import os
import sys
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import papyrus  # noqa: E402
import winding  # noqa: E402
from foliation import io  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402

REACH, OFF = (
    8.0,
    3.0,
)  # a point is on a reference sheet if a reference point is this near, and this near along its normal


def claims(folder, s, name):
    """Point pairs (zyx in the region, winding of each as the collection says), one row per pair."""
    A, B, WA, WB = [], [], [], []
    with open(os.path.join(folder, name + '.json')) as f:
        doc = json.load(f)
    for c in doc['collections'].values():
        p = [c['points'][k] for k in sorted(c['points'], key=int)]
        P = np.array([q['p'][::-1] for q in p], float) - s.origin
        t = s.axis.turn(P)
        if 'wind_a' in p[0]:  # wind_a along a ray, plus each point's angle measured from the first point's
            w = np.array([q['wind_a'] for q in p], float) + t[0] + winding.wrap(t - t[0])
        else:  # pieces of one turn written by foliation-scroll: winding = turn + angle, the turn the same for all
            w = t
        A.append(P[:-1]), B.append(P[1:]), WA.append(w[:-1]), WB.append(w[1:])
    return np.concatenate(A), np.concatenate(B), np.concatenate(WA), np.concatenate(WB)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('scroll', choices=('PHerc0139', 'PHercParis4'))
    p.add_argument('root')
    p.add_argument('work')
    p.add_argument('folder')
    p.add_argument('--json', help='write the scores here')
    a = p.parse_args()
    with open(f'{a.work}/region.json') as f:
        me = json.load(f)
    paris = a.scroll == 'PHercParis4'
    axis = f'{a.root}/paris4/umbilicus.json' if paris else f'{winding.HERE}/PHerc0139_axis_9um.json'
    s = Scroll(
        me['path'], me['origin'], me['shape'], io.load_umbilicus(axis), a.work, me['level'], hand=me['hand'], log=None
    )
    if paris:  # every point of the hand-made segments, about 8 voxels apart, with its normal
        P, N, V, H = [], [], [], []
        for h, name in enumerate(winding.HAND):
            g = papyrus.segment(f'{a.root}/paris4', name, s)
            if g is not None:
                ok = np.isfinite(g[2])
                P.append(g[0][ok]), N.append(g[1][ok]), V.append(g[2][ok]), H.append(np.full(ok.sum(), h))
        P, N, V, H = (np.concatenate(x) for x in (P, N, V, H))
    else:  # the hand traces, about 10 voxels apart
        P, V, L = winding.traces(a.root, s)
        H, N = (L > 43).astype(int), None
    tree = cKDTree(P)

    def nearest(Q):
        d, i = tree.query(Q, distance_upper_bound=REACH, workers=4)
        ok = np.isfinite(d)
        i = np.minimum(i, len(P) - 1)
        if N is not None:
            ok &= np.abs(np.einsum('ij,ij->i', Q - P[i], N[i])) < OFF
        return ok, i

    out = {}
    for name in ('relative_windings', 'same_windings'):
        if not os.path.exists(os.path.join(a.folder, name + '.json')):
            continue
        A, B, WA, WB = claims(a.folder, s, name)
        inside = (A[:, 0] >= 0) & (A[:, 0] < s.shape[0]) & (B[:, 0] >= 0) & (B[:, 0] < s.shape[0])
        oa, ia = nearest(A)
        ob, ib = nearest(B)
        ok = oa & ob & (H[ia] == H[ib])
        e = np.rint((WB - WA) - (V[ib] - V[ia]))
        r = dict(pairs=int(len(A)), pairs_in_region=int(inside.sum()), checked=int(ok.sum()))
        r['right'] = float((e[ok] == 0).mean()) if ok.any() else None
        r['within_one'] = float((np.abs(e[ok]) <= 1).mean()) if ok.any() else None
        if name == 'relative_windings':
            step = np.rint(WB - WA)[ok]
            r['checked_by_step'] = {
                str(int(d)): dict(checked=int((step == d).sum()), right=float((e[ok][step == d] == 0).mean()))
                for d in np.unique(step)
                if (step == d).sum() >= 20
            }
        out[name] = r
        print(name, json.dumps(r))
    if a.json:
        with open(a.json, 'w') as f:
            json.dump(out, f, indent=1)


if __name__ == '__main__':
    main()
