# Method F, fold orientation: no gain, a clean negative result

Branch `method-F`. Off by default: environment variable `FOLIATION_FOLD` (read once, `foliation/scroll.py`; value `1` or e.g. `cell=4,seed=0.5`). With it off the relations file is identical array by array to the baseline's (checked at z 9984). `bench/` and `dev/run.py` are untouched.

## What it does
`foliation/fold.py`. Lasagna `nx`, `ny` (level 4) give a normal field with no sign. Cells of 4 x 4 x 4 voxels of level 4 (16 voxels of ours) take the principal direction of their normals (cells with less than half of their voxels holding data are empty); cells within 64 voxels of the axis are empty. Cells where |cos to outward| > 0.5 are seeds with the axis's sign; the sign spreads over 6 neighbours as a maximum spanning forest, most similar neighbour first (windvote does this for its own field; I read its description in the brief, not its code). `graph.assemble(faces=...)`: where the baseline's |cosine| to the axis is <= CLEAR, a patch whose normal agrees with the field (|cos| > 0.7) gets the field's side as its prior, with the strength of "just beyond CLEAR" so that the spread over contacts and stackings still competes.

## Count first (z 9984; z 8320 in brackets)
| | z 9984 | z 8320 |
|---|---|---|
| patches | 7,195,350 | 6,993,236 |
| patches with an unclear axis (|cos| <= 0.5) | 1,978,687 | 1,124,824 |
| patches that change side | 174,889 | 56,815 |
| share of the surface (points) | 2.2 % | 0.7 % |
| patches on the hand-made segments whose side is known from the segment's own normals | 128,156 | 162,859 |
| of them baseline wrong side | 11 | 0 |
| of them method wrong side | 5 | 0 |
| patches on segments that change side | 6 (all 6 baseline wrong, all now right) | 0 |
| scored reference points on a changed patch | 0.01 % | 0.0 % |
| baseline wrong points that lie on a changed patch | 0.07 % | 0 % |

The 175k (57k) changed patches lie where there are no hand-made segments, so I cannot say if they are right. Where a reference exists, the baseline is almost never wrong about the side (11 of 31,438 unclear patches at z 9984), so there is nothing to win. Wrong points of the baseline are not concentrated at changed patches (3.2 % of them lie within 40 voxels of a changed patch, against 1.4 % of all scored points: weak, small numbers).

Why the field cannot do more: at z 9984 the axis fixes 74 % of the data cells at the 16-voxel scale; the spread then reaches every cell. For unclear patches the axis's sign (baseline orient, via contacts) is already right in 99.9 % of those on segments. A field sign from cells with |cos| in 0.0 to 0.5 is wrong in a large share where the grid is fine (see variants).

## Scores, first slab, baseline against method (cell=4, seed=0.5), numbers as printed
z 9984:
| | baseline | method |
|---|---|---|
| on papyrus: exact / within one / scored | 0.8906 / 0.9793 / 0.743 | 0.8906 / 0.9793 / 0.743 |
| elsewhere | 0.5670 / 0.9364 / 0.424 | 0.5670 / 0.9363 / 0.424 |
| all segments (winding.py) exact / within one | 0.7991 / 0.9668 | 0.7993 / 0.9668 |
| pairs same wrap 30 to 100 | 0.9731 | 0.9731 |
| same wrap 100 to 300 | 0.9544 | 0.9544 |
| same wrap 300 to 1000 | 0.9202 | 0.9202 |
| next wrap | 0.9576 | 0.9576 |
| two or three wraps | 0.9126 | 0.9127 |
| hand points relative (steps) | 0.98 (50) | 1.0 (50) |
| hand points same (steps) | 1.0 (105) | 1.0 (105) |
| seconds, peak GB (full run incl. patches) | 1542, 8.9 | 717 (patches reused), 7.5 |

z 8320: baseline and method are identical to every printed digit: on papyrus 0.9368 / 0.9991 / 0.803; elsewhere 0.7120 / 0.9396 / 0.397; all segments 0.9126 / 0.9890; pairs 0.9909, 0.9826, 0.9679, 0.9828, 0.9605; hand points 0.9756 (82), 1.0 (466). Baseline 1147 s, 7.1 GB; method 338 s (patches reused), 5.9 GB. Both certified optimal everywhere.

Clear gain (+0.5 points exact on papyrus at z 9984): not reached (0.0). Per the brief I stopped after the first slab; `--slabs 3` was not run.

## Cost
Reading the three lasagna volumes and the field: 9 to 12 s and 0.9 GB per height at 8 voxel cells; the extra relation stage 110 to 130 s (relations are about the same as baseline, 4.9 GB). The solve is not slower.

## Variants tried: 15 (14 side tests against the segments + the full solve at the chosen one)
Side tests (scoring only; "wrong" = unclear patches on segments with a known side, baseline 11 wrong of 31,438, axis sign alone 207): cell=2: 12,528 wrong; cell=1: 20,891; cell=3: 16; cell=4: 6 (chosen); cell=6: 43; cell=8: 10; seed=0.3: 2,981; seed=0.2: 1,640; seed=0.1: 139; seed=0.05: 108; cell=1,seed=0.1: 145; cell=4,seed=0.2: 80; cell=4,seed=0.8: 4,404; cell=4,match=0.0: 5. Only coarse cells with seed 0.5 beat the baseline's side count (6 against 11), by 5 patches. Full solves: cell=4 at both heights (cell=2 only to the relations stage and the count at z 9984: 484,262 patches changed, 12,527 wrong on segments, not solved). The constants were chosen on these two heights.

## Failures, caveats
- First run of `fold.py` failed to compile (generator in a numba function); fixed.
- The brief's baseline for z 9984 is exact 0.920, 300 to 1000 0.925, next wrap 0.962, two or three 0.924; mine is 0.8906, 0.9202, 0.9576, 0.9126, z 8320 0.9368 against 0.953. The scoring tile draw is said to differ; I did not find another cause and did not look further, so "close" is as measured: 3 points lower at z 9984, 1.6 lower at z 8320. My baseline is the one compared.
- On a fine grid (cell 1 to 2) the sign wrongly flips across thin folds: where the field's normal turns past 90 degrees to the outward direction between two seeds the spread follows similarity, not direction, and a patch whose normal makes a 0.3 to 0.5 angle with the axis ends up on the inverse side (see the sweep). I did not investigate adding the field only as a weak prior.
- A single count of "wrong side" uses the segments' normals oriented by the median radial sign; its 11 baseline errors could include errors of the segments themselves.
- No test of the field under `--slabs 3`; the memory of the field for three slabs was not measured.

## Overlap
windvote does the same kind of spread (clear cells to most similar neighbour) for its own field; turncount spreads the outward side from neighbours with a weak pull to the axis, which is what the baseline already does. This is a variant of ideas already in use; I read only the brief's descriptions.

## Verdict
Fold orientation changes the side of 175k (z 9984) and 57k (z 8320) patches but none of the scores moves (all lines identical to 4 digits at z 8320, +0.0 exact at z 9984), because the baseline's sides are already right on the 31k to 10k checkable unclear patches and no baseline error lies on a changed patch: no gain, stop.
