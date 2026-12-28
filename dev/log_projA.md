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

## 2026-12-27  Other programs that solve a whole scroll (read, not run)

windvote (github.com/Polymindefinitivo/windvote, commit 8298f4a, PHerc0332):
- whole scroll (92 mm) as one problem, 637,744 patches (REPORT.md lines 43-45); nodes are patches of up to 1000 cells of 8 fit
  voxels, one integer each (REPORT.md lines 31-34), 69 million cells (line 268);
- 77 min on two CPU cores, never more than 4 GB of memory, about 8 GB of disk (REPORT.md lines 268-280);
- "solved to the global optimum with minimum cuts, for the whole scroll at once" (README.md, How it works, step 4), after a
  lossless reduction; moves of 4, 2 and 1 (windvote/votes.py:50); slabs only for memory, their touching slices vote on each
  other (REPORT.md lines 43-45);
- in the code, capacities and energies are double, a move counts if it lowers the energy by more than 1e-9 relative, and the
  loop also stops after 400 moves; it returns the number of moves, not an optimality flag (windvote/native/graph.cpp:356-413;
  votes.py:50, 67-70). Three passes of patches, votes and solve, so the whole pipeline is not one optimum (REPORT.md "Repeat").
- scores, its own figures: PHerc0332 slice lines 65.3 / 88.9 % within a quarter / half winding; PHerc0139 slices 480-544 of
  its 77 um grid against 37 traced windings 79.0 % exact, 99.1 % within one (REPORT.md section PHerc0139).

pherc139-unrolled (github.com/AndreasHad04/pherc139-unrolled, commit 0462848):
- 118 turns over 17.9 cm, planes 1,404 to 20,514, 11,853 cm2 (README.md "What came out"); the whole height;
- one number per sheet per tile of the team's winding surface model v3, "all solved together for the whole scroll, 64.7 million
  points" (README.md "What I tried", 1-2);
- no memory, run time, hardware or exactness claim in the README, and the solver's code is not published ("The code follows
  under MIT in January", line 53), so neither its memory nor its optimality can be checked. Its settings were chosen among eight
  with the team's hand fibres in view (README.md line 113);
- its own checks: by eye, about one jump or cut fold every 6 cm of line; 15 % of the papyrus on no turn.

foliation solves far more unknowns than either (2.4 million groups for 46 mm of PHerc0139, out of 51 million patches) with
integer capacities and ends on a failed cut of the full problem, which is the certificate. It has not solved a whole scroll.

## 2026-12-27 19:40-21:14  25 slabs (z 3072..9472), same y/x box

Slabs 18..24 extracted, relations computed with the frozen code (dev/projA/pipeline2.sh; new files compressed, level 1; peak
7.5 to 9.3 GB and 88 to 111 s per slab of relations; extraction about 2.5 to 3 min per slab, 1.7 GB in the main process and
2.9 GB per worker). Relations of slabs 0..17 linked from test 1. Then both solves, one after the other (dev/projA/part.sh):

| code | peak | solve time | certified | layers |
|---|---|---|---|---|
| 0.5.0 | 9.348 GB | 2473.4 s | yes | reference |
| compact | 3.828 GB | 1984.6 s | yes | all 200 arrays identical (sha256 per array, hash.py) |

4,619,540 groups, 28,388,163 relations.

One flaw of this region: relations of slab 17 are test 1's, computed against test 1's slab 18 (cut off at z 7936), while
slab 18 was extracted again here with the slabs above. Indices across the 17/18 boundary are therefore partly wrong. Both
codes solve the same input, so the identity check holds, and the size of the problem is hardly affected; the numbering of
this region should not be used.

## 2026-12-27 20:10  Slabs are not alike (dev/projA/slabstat.py, one slab alone, frozen code)

| slab | patches | raw continuity | raw stacking | groups | merged relations |
|---|---|---|---|---|---|
| 5 | 2,454,660 | 9,861,322 | 7,315,696 | 84,549 | 510,057 |
| 12 | 2,810,982 | 11,279,584 | 8,603,723 | 143,116 | 833,846 |
| 17 | 2,896,817 | 11,677,718 | 8,797,394 | 123,852 | 733,652 |
| 18 | 3,141,790 | 12,483,441 | 9,926,336 | 203,660 | 1,203,951 |
| 19 | 3,434,019 | 12,991,716 | 10,869,694 | 434,567 | 2,485,178 |
| 21 | 3,432,810 | 13,495,578 | 10,918,703 | 310,224 | 1,854,332 |
| 23 | 3,627,609 | 13,517,012 | 11,497,291 | 535,010 | 3,034,014 |

Slabs 19 to 24 hold more patches (+35%) and, more important, group far less well (the grouping splits a group that is stacked on
itself), so 6 more slabs doubled the joint problem (14.9 to 28.4 million relations). Memory does not grow linearly with the
number of slabs; it grows with the number of merged relations, which depends on how disordered the scroll is at that height.
Any extrapolation "per slab" from test 1 alone would be far too low.

## 2026-12-28 03:11-04:51  30 slabs (z 3072..10752)

Slabs 25..29 extracted (about 110 s each), relations of 24..29 (60 to 80 s, peak 7.1 to 9.0 GB each), then both solves
(dev/projA/part.sh 30), one after the other under the shared lock.

| code | peak | solve time | certified | layers |
|---|---|---|---|---|
| 0.5.0 | 11.687 GB | 2757.4 s | yes | reference |
| compact | 4.633 GB | 2276.9 s | yes | all 240 arrays identical |

5,778,228 groups, 35,583,431 relations.

## The three points, and what they say about 82 slabs

| slabs | groups | relations | 0.5.0 peak | compact peak |
|---|---|---|---|---|
| 19 | 2,384,931 | 14,901,213 | 5.368 GB | 2.063 GB |
| 25 | 4,619,540 | 28,388,163 | 9.348 GB | 3.828 GB |
| 30 | 5,778,228 | 35,583,431 | 11.687 GB | 4.633 GB |

Against slabs the growth is not linear (compact: +0.29 GB a slab from 19 to 25, +0.16 from 25 to 30). Against merged relations it
is close to linear (least squares over the three points, residuals under 0.1 GB):
compact peak = 0.22 + 0.125 GB per million relations; 0.5.0 peak = 0.80 + 0.304 GB per million.

EXTRAPOLATION, not a measurement, to 82 slabs. The number of relations of the other 52+ slabs is unknown, so three rates:

| relations a slab, as in | relations at 82 slabs | compact, test box | compact, box x1.34 to x1.49 (whole cross-section) | 0.5.0, test box |
|---|---|---|---|---|
| test 1 (0.78 M) | 64 M | 8 GB | 11 to 12 GB | 20 GB |
| the 30-slab mean (1.19 M) | 97 M | 12 GB | 17 to 18 GB | 30 GB |
| slabs 19 to 29 (1.88 M) | 154 M | 20 GB | 26 to 29 GB | 48 GB |

So on 15 GB the compact solve would take the whole height of the test box only if the rest is on average no worse than the 30
slabs measured, and the whole cross-section of the whole scroll only if it is about as ordered as test 1. Neither is shown.
Also not measured here: relations of a wider box, the surface and writing stages at 82 slabs, and the run time.

Disk: at test-1 density a slab takes about 0.38 GB of patches, 0.34 GB of relations and 0.2 GB of surfaces, about 75 GB for 82
slabs; this machine has about 10 GB free. Relations compressed at zlib level 1 are about half the size (0.15 to 0.17 GB a slab).

The whole-scroll solve is therefore unfinished. What is finished is the compact solve: same labels, 2.5 times less memory.
