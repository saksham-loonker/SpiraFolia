# Method E: detached layers. Verdict: no clear gain, stop

**Branch** `method-E` (from `dev/baseline-0.5`). Commit: see `git log -1` of the branch (the report is in the last commit). `bench/` and `dev/run.py` are unchanged. The option is the environment variable `FOLIATION_DETACH` (off by default, read in one place, `Joint.solve` in `foliation/scroll.py`); the rule is `foliation/detach.py`; the diagnostic that only reads a finished run is `dev/detach_diag.py`; `tests/test_detach.py` checks the rule on a synthetic strip, a wrap with a hole and the open variant. All 92 old tests passed before the change.

## The rule
After the solve (with the small-sheet weakening) a sheet is a **detached layer** if (1) it has fewer than `smax` ridge points, (2) the weightiest sheet on its inner side (A) and on its outer side (B) are different sheets (chain A - strip - B, every stacking counting one step), and (3) around the strip (within `reach` = 40 voxels) A and B are also stacked directly on each other with a count of two wraps over a normal distance of at most `far` times the local wrap distance (median of one-step stackings between large sheets, per 128-voxel cell), with at least `share` of the smaller of the two chain weights. A hole in a real wrap lets probes through over about two distances, which `far` rejects. Strips get stacking weight 0 and the problem is solved again from the last labelling with the flow kept (still certified optimal). A second form (`open=1`: the strip has no broken contact to any sheet but A and B) was only counted, not solved.

## 1. Where the strips lie (baseline output, one slab, before any change to the solve)
Wrong = a point of a hand-made segment on papyrus whose number differs from that segment's most common offset (reference used for scoring only). Details in `detach_diag_*.txt`.

| z | constants | strips | share of points | wrong within 20 voxels of a strip | wrong overall | wrong points within 20 voxels |
|---|---|---|---|---|---|---|
| 9984 | smax 8000 | 1135 | 0.285 % | 0.42 (426 points) | 0.109 | 1.7 % of all wrong, 0.3 % of right |
| 9984 | smax 30000 | 1200 | 0.703 % | 0.26 (1005) | | 1.9 % / 0.7 % |
| 8320 | smax 8000 | 1281 | 0.383 % | 0.26 (412) | 0.063 | 1.4 % / 0.3 % |
| 8320 | smax 30000 | 1361 | 0.913 % | 0.27 (595) | | 2.2 % / 0.4 % |

So the strips do lie where numbers are wrong (2.5 to 4 times the overall rate), but they hold only 1.4 to 5 % of all wrong points (for the widest setting smax 100000: 5.0 % at 9984): there is little to repair, and about as many of the points right next to a strip are right as wrong.

## 2. Solves (first slab, `--slabs 1`) and the three-slab check
Baseline = same patches, relations, fibres; method = only the second solve changed. The scoring draw is the one `dev/run.py` makes; with other draws of the tiles the baseline at 9984 gives exact 0.8667, 0.8983, 0.8960 (draws 1 to 3, same patches), i.e. a spread of about 3 points from the draw alone.

| run | exact | within one | same wrap 300-1000 | next wrap | two/three wraps |
|---|---|---|---|---|---|
| z 9984 baseline | 0.8906 | 0.9793 | 0.9202 | 0.9576 | 0.9126 |
| z 9984 loose (smax 30000, far 1.5, share 0.2) | 0.8373 | 0.9782 | 0.9187 | 0.9577 | 0.9114 |
| z 9984 strict (smax 8000, far 1.2, share 0.5) | 0.9013 | 0.9799 | 0.9208 | 0.9575 | 0.9133 |
| z 8320 baseline | 0.9368 | 0.9991 | 0.9679 | 0.9828 | 0.9605 |
| z 8320 loose | 0.8230 | 0.9975 | 0.9658 | 0.9828 | 0.9575 |
| z 8320 strict | 0.9368 | 0.9991 | 0.9679 | 0.9828 | 0.9605 |
| z 9984, 3 slabs, baseline | 0.8905 | 0.9869 | 0.9287 | 0.9488 | 0.9104 |
| z 9984, 3 slabs, strict | 0.8905 | 0.9869 | 0.9287 | 0.9488 | 0.9104 |

Other lines of `dev/run.py` (elsewhere, all segments, hand points) are in the `dev/results/*.json`; for example z 9984 baseline: elsewhere exact 0.5670, all segments 0.7991/0.9668, hand points 0.98 / 1.0; strict: elsewhere 0.5306, all segments 0.8128/0.9682, hand points 0.98 / 1.0. Three slabs, baseline and strict: elsewhere 0.5321, all segments 0.7777 (0.7776 strict) / 0.9604, hand points 0.9062 / 0.9919 for both.

* The loose variant is clearly worse at both heights (exact -5.3 and -11.4 points): it also unties real thin wraps.
* The strict variant at one slab passes the bar at 9984 on paper (+1.07 exact, 300-1000 +0.06), loses nothing at 8320 (identical) - but the whole gain is one hand-made segment (`20260623141135-w046-052_jordi`, 0.479 -> 0.578), it is smaller than the 3-point spread of the scoring draw, and it **vanishes with three slabs** (97 strips found, every number identical to the baseline). I therefore count it as no clear gain. Three slabs at z 8320 were not run (gain not confirmed at 9984).

## 3. Cost, failures, variants
* Time and memory as printed by `dev/run.py` (they only cover what each run did itself): baselines 1464 s / 8.9 GB (9984), 1273 s / 7.2 GB (8320) including patch extraction; the method runs reused the patches, relations and fibres and took 527 s / 5.2 GB and 304 s / 4.9 GB (strict, one slab); three slabs: baseline 6108 s / 8.9 GB, method 3030 s / 13.3 GB (sampled from the system, about 12.4 GB peak at the detection step; this is close to the 15 GB limit). Solve stage alone at 9984, one slab: baseline 463 s, strict 513 s including relations load and the second solve, i.e. about 50 s more; this is a rough reading of the log, not a clean measurement.
* **Failure:** the first three-slab method run was killed for lack of memory in my re-solve (the old problems were still alive); I freed them and used float32 for the patch arrays in the detection and ran it again. The one-slab runs used float64 there.
* **Variants tried:** 2 solved variants at each height (loose, strict) plus 5 constant sets only counted on the baseline output (smax 8000 / 30000 / 100000, far 2, open); 7 in all, constants chosen after seeing the two heights' scores.
* Not done: three slabs at z 8320; the `open=1` form in a solve; a control that moves the same number of random small sheets.

## 4. Overlap with other projects
I did not read their repositories. The only related ideas are the ones already in the baseline (stackings of small sheets weakened in proportion to their size; recto-only patches count 0.2). The sheet-chain test with direct two-wrap probes between the walls is my own reading of the brief.

## Verdict
Detached strips can be found and lie where numbers are wrong, but they cover under 5 % of the wrong points, a loose rule hurts, and the one strict setting that helped at one slab (one segment, within the noise of the scoring draw) does nothing at three slabs, so method E is a clean negative result.
