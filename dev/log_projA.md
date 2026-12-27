# Project A: towards a whole-scroll certified solve of PHerc0139

Times are UTC. Scripts: scratchpad r2/A (common.py, step.py, pipeline2.sh, solve.py, compare.py), copied to dev/projA/.

## 2026-12-27 11:1x  Where the memory goes (frozen 0.5.0, line numbers of foliation/ at a7662ae)

Per slab, independent of the number of slabs: relations (scroll.py:352 relate, tiled in y/x with block 4096) and surfaces (scroll.py:548).
The joint solve (scroll.py:490) holds the whole region at once:

| what | where | bytes, 0.5.0 |
|---|---|---|
| group number of every patch (2.5 million a slab) | scroll.py:141 | 8 a patch |
| merged relations (i, j, d, side, w), twice while concatenated | scroll.py:172 | 14 a relation, 28 at the peak |
| the full problem i, j, d, lo, hi, all int64 | scroll.py:185-198, 210 | 40 a relation |
| int64 copies of the four end arrays for the coarse grouping | scroll.py:213 | 32 a relation |
| contraction: five copies, key, unique with inverse | solve.py:27-50 | about 100+ a relation, temporary |
| a cut: t, R, F, phi, k, un in numpy, then i, j, cf, cr copied twice | solve.py:96-103, mincut.py:138 | about 80 a relation, temporary |
| the network: to int32 x2, rc int64 x2, rev int32 x2, at int64 | mincut.py:11-38 | 40 per arc pair |
| second (settle) problem built while the first is alive | scroll.py:224-228 | 40 a relation |


## 2026-12-27 11:28-14:05  19 slabs, joint solve alone (patches and relations present), own process, ru_maxrss

`CODE=<code> python -u solve.py r2/A/<dir> 19` under the shared lock (dev/projA/solve.py).

| code | peak | run time | certified | layers |
|---|---|---|---|---|
| 0.5.0 (/home/user/vesuviusmesh) | 5.368 GB | 827.9 s | yes | reference |
| compact solve (commit d785e72) | 2.063 GB | 559.2 s | yes | every array of all 19 layers files identical to the 0.5.0 run (50,954,318 patches; compare.py) |

2,384,931 groups of patches, 14,901,213 relations. The compact solve's peak is set while the problem is built (first log line,
91 s); no later stage goes above it. Times were taken with other (light) jobs on the machine.

**Correction of an earlier statement.** README says the 19-slab joint solve peaks at 7.7 GB. It does not: in the 0.5.0 log of
that run (scratchpad/logs/tallnew.log) 7.7 GB is reached while the relations of slabs 18 and 19 are computed (655 s), and the
solve stays under it. Relations are a per-slab cost that does not grow with the number of slabs (slab 20 alone, with the slab
above it: 9.02 GB, 88 s, `step.py relate 19 30`). The solve alone peaks at 5.37 GB.

Also compared with scratchpad/tallnew/layers (older run): all arrays identical except `points`, the settings hash, which those
files were written without.

## 2026-12-27 11:12  The y/x box of PHerc0139 test 1 is not the whole cross-section

Level 4 of the prediction, outer case blocks removed by a 5x5 opening (dev/projA/frac.py): the box y 2048..4864, x 1280..4992
holds 74.4% of the papyrus foreground at z 3072..7936, 72.4% over 25 slabs, 69.9% over 30, 66.9% over the whole height
(every 256th slice). A picture at four heights (dev/projA/box.py, pic) shows the scroll reaching past the top, bottom and left of
the box. README and the download's README call the region "the whole cross-section": that is wrong and should be changed. A
whole-scroll solve needs a box with about 1.34 to 1.5 times as much papyrus per slab as measured here.
The method is unchanged by this; scores of test 1 are on traces and are what they are.

## 2026-12-27  Method change: compact joint solve (branch projA, d785e72)

Same energy, same start, same moves; only storage differs, so the labels are the same by construction:
- the set a cut moves is the sink side of a maximum preflow, which is the same for every maximum preflow, and capacities are the
  same integers as before; the start of the coarsest level comes from the same float64 arrays in the same order.
- relations: i, j int32, d int16, lo, hi int32 (int64 if a value does not fit);
- a cut builds arcs only for relations with R + F > 0, directly into int32 arrays; phi is int32;
- contraction by sort, search and one pass; the first full problem is freed before the second is built; int32 group numbers.
Tests: tests/test_compact.py (60 random problems against the 0.5.0 moves written out plainly, small and beyond int32; contraction
against a dictionary), all 186 tests of the suite pass (61 s).
