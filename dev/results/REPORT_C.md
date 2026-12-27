# Method C, finer recto: stopped at the first measurement

Branch `method-C`, from `dev/baseline-0.5` at 0567814. The commit is the branch head.

**Verdict: recto level 1 (4.8 um) almost never separates what level 2 (9.6 um) shows as one band, so there is nothing for this method to gain, and it was not built.**

`foliation/`, `bench/` and `dev/run.py` are unchanged. Added: `dev/measure_fine.py` (the measurement) and four JSON files in `dev/results/`.

## The measurement

`python dev/measure_fine.py HEIGHT WORK --root ROOT` on a finished baseline, first slab. Along the normal, -10 to 10 voxels, it counts the bands of m7, recto level 2 and recto level 1. 3000 places of each kind:

- right, wrong, missing: hand-segment points on papyrus, by what the baseline says there, drawn by tile weight;
- close: random patches with a patch of another wrap (baseline numbers) 2 to 8 voxels away along the normal.

This is a diagnostic only: it uses the references to choose places, and nothing from it goes into the solver.

"Level 1 only" below: inside the m7 band at the place, level 1 shows two or more bands where level 2 shows at most one.

| | right | wrong | missing | close |
|---|---|---|---|---|
| **z 9984** | | | | |
| level 1 only | 0.10 % | 0.97 % | 0.13 % | 1.10 % |
| same, no band filtering | 0.13 % | 1.10 % | 0.20 % | 2.50 % |
| same, gap 1 voxel and centres 3 apart | 0.10 % | 0.47 % | 0.07 % | 0.40 % |
| level 2 shows 2+ in the m7 band | 1.4 % | 6.8 % | 2.4 % | 12.0 % |
| m7 bands 6 voxels or wider (count) | 24 | 84 | 22 | 751 |
| of those, level 2 shows 2+ | 50 % | 46 % | 41 % | 43 % |
| of those, level 1 only | 4.2 % | 0.0 % | 4.5 % | 2.7 % |
| mean bands within 8 voxels: m7 / level 2 / level 1 | 1.16 / 1.42 / 1.35 | 1.14 / 1.61 / 1.55 | 1.21 / 1.62 / 1.54 | 1.55 / 1.73 / 1.65 |
| **z 8320** | | | | |
| level 1 only | 0.07 % | 0.63 % | 0.17 % | 0.53 % |
| same, no band filtering | 0.23 % | 0.97 % | 0.20 % | 1.07 % |
| same, gap 1 voxel and centres 3 apart | 0.07 % | 0.47 % | 0.03 % | 0.23 % |
| level 2 shows 2+ in the m7 band | 0.5 % | 5.1 % | 1.0 % | 6.1 % |
| m7 bands 6 voxels or wider (count) | 2 | 31 | 8 | 223 |
| of those, level 2 shows 2+ | 100 % | 48 % | 75 % | 60 % |
| of those, level 1 only | 0.0 % | 3.2 % | 0.0 % | 2.2 % |
| mean bands within 8 voxels: m7 / level 2 / level 1 | 1.11 / 1.25 / 1.20 | 1.28 / 1.69 / 1.63 | 1.22 / 1.51 / 1.47 | 1.53 / 1.87 / 1.84 |

- All rates are shares of all places of that kind, except the "of those" lines.
- Missing places: 80 % have no m7 band within 2 voxels (both heights). Of those, level 1 has a band there in 55 % (z 9984) and 47 % (z 8320), level 2 in 62 % and 55 %. Level 1 is no help there either.
- On-papyrus segment points by tile weight: right 66.3 %, wrong 8.1 %, missing 25.5 % (z 9984); 75.2 %, 5.1 %, 19.7 % (z 8320). Patches with a close other wrap: 5.1 % and 5.4 %.
- A wrong point is often far from the slip that caused it, so the "wrong" column does not bound the gain. The "close" column does not depend on where errors show, and it is as small.
- Alignment check (z 9984, close places): of four level-1 offsets, the one used agrees best with level 2 (same value at 91.4 % of samples, intersection over union 0.80; the others 0.73 to 0.76).

## Baseline against method

The method was stopped before it was built, so its columns are empty. First slab, on this branch:

| dev/run.py line | z 9984 baseline | z 9984 method | z 8320 baseline | z 8320 method |
|---|---|---|---|---|
| on papyrus: exact / within one / scored | 0.8906 / 0.9793 / 0.743 | not run | 0.9368 / 0.9991 / 0.803 | not run |
| elsewhere: exact / within one / scored | 0.5670 / 0.9364 / 0.424 | not run | 0.7120 / 0.9396 / 0.397 | not run |
| all segments: exact / within one | 0.7991 / 0.9668 | not run | 0.9126 / 0.9890 | not run |
| same wrap, 30 to 100 | 0.9731 | not run | 0.9909 | not run |
| same wrap, 100 to 300 | 0.9544 | not run | 0.9826 | not run |
| same wrap, 300 to 1000 | 0.9202 | not run | 0.9679 | not run |
| next wrap, below 100 | 0.9576 | not run | 0.9828 | not run |
| two or three wraps, below 150 | 0.9126 | not run | 0.9605 | not run |
| hand points, relative | 0.98 (50 steps) | not run | 0.9756 (82 steps) | not run |
| hand points, same | 1.0 (105 steps) | not run | 1.0 (466 steps) | not run |
| certified optimal | yes | | yes | |
| seconds / peak GB | 1539 / 8.8 | | 1299 / 7.0 | |

**These baselines are lower than the brief's.** Exact on papyrus is 0.891 against 0.920 at z 9984 and 0.937 against 0.953 at z 8320; at z 9984 the pair lines are 0.001 to 0.011 lower. I did not establish why. What I checked, at z 9984 only: m7 blocks without patches (about 6 % of the blocks with prediction, on three slices) lie outside the scroll, in solid mask fill, so I found no sign of silently failed reads. Per segment, exact is 0.88 or more except for two segments (0.60 and 0.48). Other agents' baselines on this branch should be compared with these.

## Tried, failures, overlap

- Method variants: 0. Nothing was tuned on a score. The measurement ran with one band rule and two alternatives of it (all in the table), and four alignment offsets.
- Failures: none that affect a number. `--slabs 3` was not run, since there is no method to compare. The measurement's own time and memory were not recorded.
- Overlap: I did not read the other projects' repositories.

## A lead, not tested

Where the m7 band is one, recto level 2 (which the branch already reads) shows two bands about five to ten times as often at wrong places as at right ones (6.8 % against 1.4 %, 5.1 % against 0.5 %). The branch uses recto only where m7 has nothing within 8 voxels, so it does not see these. This is a different method from C, it covers only a small share of places, and whether using it would help is unknown.
