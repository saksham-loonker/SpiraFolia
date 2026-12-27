# Project D: where sheetwalk beats us on Scroll 1 (development heights z 8320 and z 9984 only)

All times UTC. No score at z 13824, z 15232 or on PHerc0139 was opened or computed by the code here. (README.md, which
was read for background, prints the already published ones.)

## 2026-12-27 11:12 to 11:44: per-point comparison, baseline reproduced

`dev/projD/points.py S Z OUT.npz --jury DIR` (under the shared lock, peak 4.6 GB at z 8320 and 4.7 GB at z 9984, a few minutes
each). Output: `dev/projD/points_output.txt`. Both programs reproduce the stored bench/scores_0.5 numbers exactly:

| height | program | right of covered | covered | pairs two or three wraps |
|---|---|---|---|---|
| z 8320 | foliation 0.5.0 | 97.38 | 80.65 | 99.00 (12,437) |
| z 8320 | sheetwalk 1.1.0 | 96.29 | 80.80 | 98.47 (12,604) |
| z 9984 | foliation 0.5.0 | 90.31 | 73.19 | 93.45 (9,510) |
| z 9984 | sheetwalk 1.1.0 | 89.41 | 74.35 | 92.87 (9,895) |

So the deficit that motivated this project (README result 3, unseen heights) is **not present at either development height**:
foliation is ahead there on covered points right and on pairs two or three wraps apart. Whatever is learned from these two
heights may not be what decides the unseen ones, and that cannot be checked here.

## 2026-12-27 11:45: the map (`dev/projD/map.py`, full output `dev/projD/map_output.txt`, figures `dev/figs_projD/`)

Reference points on clear papyrus, one offset per segment and program:

| | z 8320 | z 9984 |
|---|---|---|
| covered by both and scored | 414,922 | 311,415 |
| both right | 405,223 | 292,839 |
| ours wrong, sheetwalk right | 2,218 | 3,510 |
| ours right, sheetwalk wrong | 2,035 | 4,123 |
| both wrong | 5,446 | 10,943 |
| of those, same number from both programs | 4,025 | 10,235 |
| ours not covered, sheetwalk right | 19,882 | 22,066 |
| sheetwalk not covered, ours right | 16,433 | 21,309 |

- **Both wrong is the largest class of errors**, and 74% (z 8320) and 94% (z 9984) of it is the same number from both
  programs: a shared error of the input or a fault of the reference. Which of the two was not decided.
- **What is only ours** is not whole pieces. Of the surfaces carrying "ours wrong, sheetwalk right" points, those 80% or more
  wrong hold 9 of 2,218 points (z 8320) and 172 of 3,510 (z 9984). The rest are parts of large pieces one turn off
  (error -1: 1,625 and 902; +1: 593 and 2,556; +2: 0 and 52).
- One place makes 60% of it at z 8320: surface w007_0, segment `...-5753_-6`, 1,339 points, one turn low.
- **Bridged areas.** Share of both-covered points where ours is wrong, by distance on our surface to the nearest cell with
  support below 0.5: at z 8320 on the cell 5.5%, 1..40 voxels 7.8%, 41..100 3.8%, 101..300 1.6%, farther 0.9%; at z 9984
  9.6%, 10.8%, 6.1%, 1.8%, 1.9%. sheetwalk's error rate at the same points is about as high (6.1%, 7.5%, 4.5%, 1.3%, 0.9%
  and 9.2%, 10.4%, 6.6%, 2.1%, 2.1%): these are hard places for both, not a weakness of ours alone.
- **Smaller pieces** (wNNN_R, R>0) carry 58 of 2,218 and 148 of 3,510 of our lost points. Their error rate is 3.7% at z 8320
  (largest pieces 1.8%) and 25% at z 9984 (4.5%). This belongs to step 7 of the plan (smaller pieces) and is not acted on here.
- Radius, angle, slab, turn and segment tables are in the output file; none shows a pattern that holds at both heights.
- **Pairs two or three wraps apart** (both programs cover both ends): z 8320: ours wrong 112 of 11,359, sheetwalk 141; ours
  wrong and sheetwalk right 55. z 9984: ours 527 of 8,416, sheetwalk 484; ours only 204. Of our-only pairs: an end within 40
  voxels of a bridged cell 44 of 55 and 137 of 204; an end on a smaller piece 0 and 8; the wrong end is on a piece that is
  mostly right in all but 2; our difference is too small (a sheet lost between) 29 and 130, too large 26 and 74.
  So the dominant error is **a slip of one turn over part of a large piece, close to a bridged area**, not a whole piece off.

## jury (github.com/RaduGoga/jury, commit 4c49eaf of 2026-12-26)

What it says (its own claims, not re-run here):
- Four published counts of Scroll 1 (sheetwalk, turncount, voluta, scrollturns) "fail in different places" (README.md:3) and
  "Past a slip a whole region of a count is off by the same integer" (README.md:6), so it lets them vote on steps between
  neighbouring points and solves one integer field.
- Its held-out table (README.md, "Result"): share of pairs of hand-made marks right, sheetwalk / turncount / voluta /
  scrollturns / fused = counted rows 85.3/73.7/85.1/77.5/87.9, strips 92.0/74.7/93.5/82.1/96.6, verified patches
  85.4/69.4/83.4/80.3/92.1, fibres 47.8/32.1/54.2/44.7/58.3. foliation is not among the four.
- notebooks/01_patru_numaratori.ipynb lines 248-263 (output): best single count against "at least one of four right": rows
  91.9/96.6, strips 99.0/99.8, fibres 69.4/87.9, patches 92.6/99.0; correlation of errors 0.46, 0.16, 0.32, 0.20.
- notebooks/03_arbitrul_si_testul.ipynb lines 142-160 (output): the step to the neighbouring sheet is where a plain vote is
  weakest (60 to 67% right) and a learned referee helps (90 to 92%), though that referee did not improve the whole count.
- It does not publish a map of which place is disputed and which count is right there; its results files are aggregates.

Compared with this map: jury finds errors of the counts largely in different places. Here, between foliation and sheetwalk
on the hand-made segments, the larger share of the wrong points is wrong in both with the same number. These are different
references (marks there, segments here) and different pairs of programs, so it is not a contradiction.

**jury's corrections applied to sheetwalk** (`corrections/paris4/sheetwalk/*.tif`, my own re-implementation of jury/surfaces.py
`running`, not run against their code, so take it with care): z 8320 96.23 right of covered (without 96.29), pairs two or three
wraps 97.44 (98.47); z 9984 88.45 (89.41), 85.91 (92.87). No gain on these references. The corrected number changes between
neighbouring grid points in 2.5 to 7% of pairs on five surfaces looked at, spread over all angles.

## 2026-12-27 15:42: one fix, ray order: REJECTED

Idea (like sheetwalk's counting along rays, used only as a check, with no reference and no other program's output): along a
ray from the axis the turn numbers must rise with the radius. `dev/projD/rays.py` keeps the heaviest rising set of crossings
of the written surfaces and flags the rest; `dev/projD/drop_flagged.py` writes a copy of the surfaces without the flagged
grid cells (162,984 of 2,373,416 grid points at z 8320, 6.87%; 310,745 of 2,451,966 at z 9984, 12.67%). Scored with
`bench/surfaces.py`, unchanged (`bash fix.sh` under the shared lock; output `dev/projD/fix_output.txt`; it had finished before
the machine restarted at about 15:41). Default off: the package and the written surfaces are not changed.

| clear papyrus | right of covered | at most one off | covered | right of all | pairs: same wrap 300 to 1000 | next wrap | two or three wraps |
|---|---|---|---|---|---|---|---|
| z 8320 baseline | 97.38 | 99.60 | 80.65 | 78.53 | 97.89 | 99.36 | 99.00 |
| z 8320 ray rule | 97.49 | 99.64 | 78.56 | 76.59 | 97.89 | 99.36 | 99.02 |
| z 9984 baseline | 90.31 | 99.16 | 73.19 | 66.10 | 94.97 | 97.42 | 93.45 |
| z 9984 ray rule | 90.07 | 99.03 | 64.49 | 58.08 | 95.25 | 97.59 | 92.90 |

It does not help both heights: at z 9984 covered points right falls, and at both heights it loses far more covered papyrus
than it gains. bench/winding.py (segments, hand points) scores the solved patches, which a change to written surfaces does
not touch; it was not re-run.

Why it cannot work: the flagged cells hold few of the errors (182 of 8,170 at z 8320, 757 of 16,560 at z 9984), and at
z 9984 they are right more often than the rest (4.06% wrong against 5.00%). Three other settings of the detector
(`dev/projD/variants.py`), flagged reference points / of them wrong:

| setting | z 8320 | z 9984 |
|---|---|---|
| 8 voxels of height, join 6 (used above) | 2,359 / 182 | 18,652 / 757 |
| 4 voxels, join 12 | 219 / 31 | 234 / 41 |
| 8 voxels, join 12, equal numbers allowed | 222 / 6 | 160 / 34 |
| 2 voxels, join 8 | 139 / 21 | 184 / 44 |

The stricter settings are more often right about what they flag (at z 9984, 18 to 24% wrong), but flag at most 44 wrong
points. A slip of one turn over part of a piece is mostly consistent with its neighbours along the ray, so ray order does
not see it.

## Stopped here (2026-12-27): no clear gain

No method change. Not tried: any change to the solve (for example the weight of relations across gaps), which would need
new relations and solves at both heights; whether method A's slip margin is low on the slipped places found above.
