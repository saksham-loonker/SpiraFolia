# Method A, slip margin: report

Branch `method-A`. Commit: the one that adds this file (see `git log -1`); code in `foliation/margin.py`, `tests/test_margin.py`, `dev/margin_eval.py`, small hooks in `foliation/scroll.py`. No pull request. `bench/` and `dev/run.py` are unchanged.

## What was built

* `foliation/margin.py`: exact margin by ONE minimum cut in the residual graph of the last solve (`Problem.phi`, the final problem of `Joint.solve`, i.e. after `settle`). `Margins.cut(U, R)` = extra energy if U moves up by one wrap and R stays; `Margins.both(a, b)` = smaller of the two directed cuts = margin of the difference of two places. The cut itself (set S) is returned.
* The claim (min/max with x and x+1 never cost more, so the cheapest labelling is x + 1_S) is proved in the module docstring from L-natural convexity, and tested: `tests/test_margin.py` compares the cut with brute force over all labellings in {-2..2}^6 on 60 random problems, for sets U, R and for the pair margin (any change of the difference). Passes. Full suite: 93 passed.
* Option `FOLIATION_MARGIN=1` (read in one place, `Joint`-solve in `Scroll.solve`; off by default). It writes the margin of every sheet of at least 8000 ridge points against all other such sheets as `margin` in `layersNNN.npz`, and `problem.npz`. With it on or off the printed numbers are identical (checked below).
* `dev/margin_eval.py`: scoring of margin versus right/wrong pairs, using the pairs of `bench/papyrus.py` (same sampling, same points); references are used for scoring only.

## Numbers (first slab, `--slabs 1`; method run reuses the baseline's patches, relations, fibres)

Method on = baseline, every printed number identical (the method changes no wrap number).

| z 9984, first slab | baseline | method |
|---|---|---|
| on papyrus: exact / within one / scored | 0.8906 / 0.9793 / 0.743 | 0.8906 / 0.9793 / 0.743 |
| elsewhere: exact / within one / scored | 0.5670 / 0.9364 / 0.424 | same |
| all segments exact / within one | 0.7991 / 0.9668 | same |
| pairs: same 30-100 / 100-300 / 300-1000 | 0.9731 / 0.9544 / 0.9202 | same |
| pairs: next wrap / two or three | 0.9576 / 0.9126 | same |
| hand points relative / same | 0.98 (50) / 1.0 (105) | same |

| z 8320, first slab | baseline | method |
|---|---|---|
| on papyrus: exact / within one / scored | 0.9368 / 0.9991 / 0.803 | same |
| elsewhere exact | 0.7120 | same |
| all segments exact / within one | 0.9126 / 0.9890 | same |
| pairs: 30-100 / 100-300 / 300-1000 | 0.9909 / 0.9826 / 0.9679 | same |
| pairs: next wrap / two or three | 0.9828 / 0.9605 | same |
| hand points relative / same | 0.9756 (82) / 1.0 (466) | same |

Baselines against the brief: z 9984 exact 0.8906 versus 0.920 in the brief, z 8320 0.9368 versus 0.953. I looked into it: the scoring tiles are a random draw; the same solved z 9984 slab scored with five other draws gives exact 0.8906, 0.8667, 0.8983, 0.8960, 0.9027 (within one 0.977 to 0.994, "300 to 1000" 0.9199 to 0.9261), so the difference is the draw (two segments with 0.48 and 0.60 exact decide it), and the pair scores, which do not depend on it, agree with the brief within about 1 point. The solve was certified optimal. I did not find another cause. (Draws were scored on a copy of the references with only the tile draw changed; they are not used anywhere else.)

Time and memory (this machine, 4 cores): baseline runs 1244 s / 11.0 GB (z 9984) and 946 s / 7.2 GB (z 8320), including patch extraction. Method runs 1045 s / 2.9 GB and 729 s / 2.8 GB, with patches reused, of which the margins are 558 s (710 sheets, 3 workers) and 467 s (787 sheets). One margin of two single groups: 1.8 s (z 9984) and 1.2 s (z 8320) of one core; one cut 2 to 6 s for a sheet against the largest. Memory is a graph of 4.8 million relations (few GB).

## Does a low margin predict a wrong number? (the claim that matters)

10 000 pairs at z 9984 (2000 per kind), 5 000 at z 8320 (1000 per kind; smaller because the pair margins at z 9984 took 68 minutes). Pairs of one segment, both on papyrus, from the same code as `bench/papyrus.py`; "right" = difference of the wrap numbers is right. Share right in the sample: 0.9439 (z 9984), 0.9750 (z 8320). AUC = chance that a right pair has a higher score than a wrong one. "Kept" = largest share of pairs above a threshold that are right at least 99 % / 98 % / 95 %.

| z 9984 | AUC | kept at 99 % | 98 % | 95 % |
|---|---|---|---|---|
| pair margin (2 cuts) | 0.792 | 0.256 | 0.641 | 0.963 |
| sheet margin against largest sheet | 0.648 | 0 | 0 | 0.949 |
| five disturbed solves (agreement 0 to 5) | 0.675 | 0 | 0 | 0.985 |
| distance of the two points (floor) | 0.557 | 0.002 | 0.002 | 0.836 |

| z 8320 | AUC | kept at 99 % | 98 % | 95 % |
|---|---|---|---|---|
| pair margin | 0.826 | 0.885 | 0.964 | 1.000 |
| sheet margin | 0.644 | 0 | 0.959 | 1.000 |
| five disturbed solves | 0.665 | 0 | 0.988 | 1.000 |
| distance | 0.561 | 0.008 | 0.486 | 1.000 |

Reading: the pair margin separates right from wrong pairs clearly better than five disturbed solves (AUC 0.79 / 0.83 against 0.68 / 0.67) and is the only score that gets to 99 % right for a sizeable share (26 % of pairs at z 9984, 89 % at z 8320). The five solves are better at the 95 % level (they keep 98.5 %), because agreement 5 of 5 holds 94 % of the pairs and is 96 % right, i.e. they are coarse (six values). The margin's decile table at z 9984: lowest decile 77 % right, then 87 %, 95 %, 97 %, ..., top decile 99.4 %. The sheet margin (a sheet against the largest sheet or the rest) says little, AUC 0.64 to 0.65. At z 9984 the by-kind AUCs of the pair margin are 0.72 to 0.85 (worst: same wrap 100 to 1000, 0.72 / 0.73), five solves 0.60 to 0.73. Disturbed solves (weights times exp(0.7 n)) changed the difference in 1.6 to 2.8 % (z 9984) and 0.7 to 1.0 % (z 8320) of the pairs.

Cost: the five disturbed solves (warm-started from the optimum, so they are cheaper than from scratch) took 111 to 137 s each at z 9984 and 65 to 87 s at z 8320, for ALL pairs at once, about 11 and 6 minutes. The pair margins took 1.8 s of one core per pair (4105 s wall on 4 cores for 8404 pairs). So the margin is not cheaper than five solves for a map of the whole volume, only for a modest number of chosen pairs (fewer than about 300 per core and solve-equivalent); its edge is separation and that the weakest seam is returned.

## Counts, failures, caveats

* Variants tried: 1 margin method (pair margin; sheet margin against the largest sheet as a second form; sheet margin against all other large sheets written with the layers). No constant was tuned on the scores. The only constant changed was the size limit of the written sheet margins, 2000 to 8000 ridge points, because the first run at 2000 (1280 sheets) was estimated at about two hours; I stopped that run before it finished and chose 8000 on time alone (710 sheets).
* Failed or not done: no three-slab runs (`--slabs 3`), neither baseline nor method; the method changes no numbers, and the margin quality at three slabs is not measured. No margin per patch is written (per sheet only). The z 8320 evaluation uses 1000 pairs per kind, not 2000. Pairs of the same group of patches (4.6 % / 5.4 % of the sample) have margin infinity and are scored as the top, whether or not they are right. The disturbed solves start from the optimum. A first pair evaluation had nothing to restart; no other failures.
* The z 9984 baseline differs from the brief's (0.8906 against 0.920): see above.
* I did not read other heights of Scroll 1, nor PHerc0139.

## Overlap with other projects

The disturbed solves with random weights are what turncount (five recounts with disturbed evidence) and sheetwalk (four recounts with random weights) use for confidence; I implemented that form only as the comparison. The margin itself (one cut in the final residual graph, exact for the L-natural convex energy, with its proof and a brute-force test) is not in those projects as far as I know; I did not read their code.

## Verdict

The exact slip margin by one cut is correct (brute-force tested) and separates right from wrong pairs better than five disturbed solves (AUC about 0.8 against 0.67 at both heights, the only score that reaches 99 % right for many pairs), but it costs about 2 s of one core per pair, so it is a sharper but not a cheaper confidence measure and it changes no wrap number.
