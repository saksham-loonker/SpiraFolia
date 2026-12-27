# Method D, guided bridging: clean negative result

Branch `method-D`, based on `dev/baseline-0.5` (0567814). Code: `foliation/bridges.py`, hooks in `foliation/scroll.py`, measurement `dev/bridges_measure.py`. `bench/` and `dev/run.py` are untouched. The method is an environment variable, `FOLIATION_BRIDGES` (unset or `0` is off, so results equal the baseline). The commit hash is in the final message.

## What was built
From a patch at the open edge of a sheet (contact gap > 1.9 rad, as in `gap_edges`), a walker steps 2 voxels along the tangent through the lasagna normal field (level 4, trilinear, sign chosen by continuity, direction corrected by the local normal), for up to 100 voxels. It ties to the first patch whose centre lies within 5 voxels sideways and 4 voxels height of the walker, with |cos| of the normals > 0.85. A walk back from there must come within 6 voxels sideways and 4 in height of the start. Further filters: the partner's open side faces the start, the two are not stacked (within two contacts), height small against the local wrap distance (median stacking probe distance in 64-voxel cells), chord at least 24 voxels (shorter ties are left to the straight gap edges), no tie across the cut of the axis. The weight is `w * exp(-chord/decay) * cos * exp(-0.5 (offset / (h pitch))^2)`. The references play no part in the walk or the solve.

## Measurement before the solve: share of right bridges by chord length (voxels)
Scoring only, on tiles of bench/papyrus.py that lie on papyrus. A tie counts as right if the far end lies within 3 voxels of the same hand-made segment, on the same wrap, as the near end; wrong if 6 or more; between, and where the segment does not reach, it is not judged (about 60 % of walks at 24 to 120 voxels are not judged). The judge was checked by moving one end by one wrap along the normal: 0 of ~1600 judged ties stayed right, in both directions and both heights.

z 9984, 29529 arrivals:

| tie | 0-24 | 24-40 | 40-60 | 60-80 | 80-120 |
|---|---|---|---|---|---|
| existing straight gap edges | 0.972 (5447) | | | | |
| every arrival | 0.986 | 0.804 | 0.761 | 0.802 | 0.711 |
| walk returns | 0.990 | 0.901 | 0.864 | 0.903 | 0.855 |
| returns, height < 0.2 pitch | 0.996 | 0.956 | 0.940 | 0.975 | 0.938 |
| + facing, no stack (the filter used in the solve) | 0.996 (4466) | 0.974 (458) | 0.953 (320) | 0.980 (200) | 0.942 (121) |
| same filter, height < 0.1 pitch | 0.997 | 0.986 (292) | 0.966 (179) | 0.991 (106) | 0.918 (61) |
| control, straight line, same filter 0.2 | 0.993 | 0.965 (260) | 0.906 (85) | 0.870 (23) | 0.500 (8) |

z 8320, 29292 arrivals: filter used in the solve 0.996 (4642) | 0.972 (285) | 0.944 (160) | 0.966 (89) | 0.861 (36); control (straight, same filter) 0.997 | 0.983 (118) | 0.976 (41) | 1.000 (13) | 0.000 (1). Full tables: `bridges_9984.txt`, `bridges_8320.txt`.

So filtered bridges are 94 to 98 % right at 24 to 120 voxels, but the question that matters is whether they say something the baseline does not know. Where the baseline's own numbers disagree with a filtered bridge (`bridges_*_vs_baseline.txt`, z 9984, height < 0.2 pitch): 71 / 26 / 38 / 17 / 6 judged ties per length bin, the bridge right in 0.99 / 0.92 / 0.82 / 0.82 / 0.83 of them. That is about 160 judged ties of 8500 filtered bridges (the baseline already agrees with 97 % of the bridges). I did not measure the baseline's own accuracy at those places by length, so I cannot say whether the bridge is better than the number it would overrule. At z 8320 there are 38 judged disagreements in all.

## Solves (first slab, `--slabs 1`; numbers as printed)

| first slab, on papyrus | baseline 9984 | default 9984 | baseline 8320 | default 8320 |
|---|---|---|---|---|
| exact | 0.8906 | 0.8908 | 0.9368 | 0.9368 |
| within one | 0.9793 | 0.9792 | 0.9991 | 0.9991 |
| scored | 0.743 | 0.743 | 0.803 | 0.803 |
| elsewhere exact / within one | 0.5670 / 0.9364 | 0.5680 / 0.9367 | 0.7120 / 0.9396 | 0.7113 / 0.9396 |
| all segments exact / within one | 0.7991 / 0.9668 | 0.7992 / 0.9669 | 0.9126 / 0.9890 | 0.9126 / 0.9890 |
| same wrap 30-100 | 0.9731 | 0.9733 | 0.9909 | 0.9909 |
| same wrap 100-300 | 0.9544 | 0.9547 | 0.9826 | 0.9827 |
| same wrap 300-1000 | 0.9202 | 0.9209 | 0.9679 | 0.9678 |
| next wrap | 0.9576 | 0.9583 | 0.9828 | 0.9828 |
| two or three wraps | 0.9126 | 0.9126 | 0.9605 | 0.9605 |
| hand points relative / same | 0.98 (50) / 1.0 (105) | same | 0.9756 (82) / 1.0 (466) | same |
| optimal | True | True | True | True |

Default = `FOLIATION_BRIDGES=1`: height 0.2 pitch, weight 0.5, decay 50, shortest chord 24; 101872 bridges kept at z 9984. Change in exact on papyrus: +0.02 points at z 9984, 0 at z 8320. The clear-gain bar (+0.5 points at z 9984) is missed by a factor of 25.

Other settings at z 9984 (exact on papyrus / 300 to 1000):
- height 0.2, weight 3, decay 200, shortest 24 (`strong_9984`): 0.8372 / 0.9182, 5 points worse. Many ties, each right 95 %, but the wrong ones shift whole sheets: all-segments exact fell from 0.7991 to 0.7534 while within one rose 0.9668 to 0.9700.
- height 0.3, weight 3, decay 200, shortest 0 (`all_9984`, 298835 bridges): 0.8365 / 0.9171.
- height 0.1, weight 1, decay 100, shortest 24 (`strict_9984`): 0.8907 / 0.9205.

The stack-free, return-checked, normal-field-guided filter helps over the straight-line control in the long bins (0.94 against 0.87 at 60 to 80 at z 9984), but the control also had far fewer arrivals (a straight line rarely finds a partner), and neither adds numbers the baseline lacks.

## Baseline check
My baseline exact at z 9984 is 0.8906 against 0.920 in the brief, and 0.9368 against 0.953 at z 8320. The other columns agree to about half a point (300 to 1000: 0.9202 vs 0.925; next wrap 0.9576 vs 0.962; two or three 0.9126 vs 0.924; 8320 within one 0.9991 vs 0.999). The brief says the earlier numbers used a slightly different draw of the scoring tiles. I did not find a cause beyond that and did not change anything. All comparisons are against my own baseline, as the brief asks.

## Cost
- Walk: 45 s for 36k starts near the references, 53 to 55 s for all 1.36 million starts (4 cores, numba), plus ~3 GB for the normal field of the box (level 4, read from S3 on the first call; not cached between runs).
- Solve with bridges: +100 000 to 300 000 relations (about +1.5 to 5 %). Time from the start of the joint problem to "solved": baseline 9984 about 457 s (664 s to 1122 s in its log); with bridges 9984 about 415 to 430 s (default 485 s - 70 s), so no measurable cost in the solve; the walk adds about 55 s. The runs differ in machine load, so I do not claim a speed-up.
- Peak memory of a bridge run: 6.5 GB at 9984 (baseline run 8.9 GB with extraction; 6.3 GB at 8320, baseline 7.6 GB).
- Baseline seconds: 1221 s / 8.9 GB (9984), 995 s / 7.6 GB (8320), including extraction.

## Count
Variants whose full solve was run: 5 (default at both heights, strong, all, strict at 9984). Variants of the walker examined in the measurement only: 3 height limits (0.3, 0.2, 0.1), with and without facing, with and without the stack check, one cosine variant, and a straight-line control. Constants were chosen on the scores of the two development heights.

## Not done
`--slabs 3` was not run: there is no clear gain at one slab. No other height was read.

## Failures
A numba closure error in the first walk (fixed), and a name clash of my helper script with a stdlib module (renamed). No failed solves. The push to `method-D` succeeded (the remote says the repository moved to VesuviusMesh).

## Overlap with other projects
I read none of the other projects' code for this test. The walk through a normal field with sign chosen by continuity resembles the field spreading described for windvote and sheetwalk in the brief; the straight-line gap edge and the open-side test are the repository's own (`graph.py`).

## Verdict
Guided bridges across holes up to 120 voxels are 94 to 98 % right where filtered, but the baseline already agrees with 97 % of them and the few places where they differ are too few and not reliable enough to move `exact`: +0.02 points at z 9984 and 0.00 at z 8320 with the default setting, and 5 points worse with heavier weights.
