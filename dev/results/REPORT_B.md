# Method B, weakest-seam solve: negative result

Branch `method-B` (the commit that holds this file). Off by default; on with `FOLIATION_SEAMS=1` or `FOLIATION_SEAMS=name=value,...`
(`foliation/seams.py`, one hook in `foliation/scroll.py`). `bench/` and `dev/run.py` are untouched; with the option off the code path is the baseline
(my own z 9984 and z 8320 runs of `dev/run.py` give the baseline rows below). Only z 8320 and z 9984, first slab (`--slabs 1`). Three slabs were not run, because there was no clear gain.

## What was built

1. `Cuts`: constrained minimum cut in the residual graph of the last solve (the final, "settled" problem), i.e. raise sheet A, hold sheet B. Checked against brute force on random small problems (`tests/test_seams.py`).
2. Large sheets (>= 20000 points) that are stacked on each other, weakest contact first; for each pair both directed cuts give the seam and its margin (extra energy, in stacking weights).
3. Lasagna `grad_mag` (level 4) integrated between the two patches of every stacked pair (8 samples, times the distance along the normal). Unit = median over pairs the solution counts as one wrap (1393 at z 9984, 1256 at z 8320 in my units; 83 to 84 % of pairs round to one).
4. Pooled only over stacked pairs that cross the seam and that the solution has exactly one wrap apart: median of (integral / unit - 1) and the share of pairs that round to the same shift. If shift is not 0, enough pairs and agreement, one relation between the two sheets is added (weight = beta x crossing stacking weight x (2 agree - 1)); solve again from the last labelling with the flow kept; repeat.

## Results (first slab, on papyrus unless noted)

Baseline = `dev/run.py` as it is. Method = `FOLIATION_SEAMS` on a cached copy of the baseline's plain solve (same inputs, only the seam stage and the scoring rerun).

| | z 9984 base | z 9984 B6 (60 pairs, 1 round) | z 9984 B7 (250 pairs, 2 rounds, beta 3) | z 8320 base | z 8320 B6 |
|---|---|---|---|---|---|
| exact | 0.8906 | 0.8906 | 0.8906 | 0.9368 | 0.9368 |
| within one | 0.9793 | 0.9793 | 0.9793 | 0.9991 | 0.9991 |
| scored | 0.743 | 0.743 | 0.743 | 0.803 | 0.803 |
| elsewhere exact / within one / scored | 0.5670 / 0.9364 / 0.424 | same | 0.5670 / 0.9365 / 0.424 | 0.7120 / 0.9396 / 0.397 | same |
| all segments exact / within one | 0.7991 / 0.9668 | same | same | 0.9126 / 0.9890 | same |
| same wrap 30-100 | 0.9731 | 0.9731 | 0.9731 | 0.9909 | 0.9909 |
| same wrap 100-300 | 0.9544 | 0.9544 | 0.9544 | 0.9826 | 0.9826 |
| same wrap 300-1000 | 0.9202 | 0.9202 | 0.9202 | 0.9679 | 0.9679 |
| next wrap < 100 | 0.9576 | 0.9576 | 0.9576 | 0.9828 | 0.9828 |
| two or three wraps < 150 | 0.9126 | 0.9127 | 0.9126 | 0.9605 | 0.9605 |
| hand points relative / same | 0.98 (50) / 1.0 (105) | same | same | 0.9756 (82) / 1.0 (466) | same |
| time of the whole `dev/run.py` / of the seam stage | 1658 s / n.a. | about 440 s (stage) | about 4340 s (stage) | 1333 s / n.a. | about 260 s (stage) |
| peak memory | 8.9 GB (whole run) | 6.6 GB | 6.6 GB | 7.1 GB | 6.3 GB |

Gain at z 9984: exact 0.0000 (needed +0.5 points), "same wrap 300 to 1000" 0.0000. Loss at z 8320: 0.0000. The seam relations did move 82 to 107 thousand of 0.9 to 1.2 million nodes (7 to 9 %), but no change reaches the scored points (differences in the 5th decimal, in pairs only: B6 at z 9984, "two or three wraps" 0.91264 to 0.91267).

## Measurements worth keeping

- Weak seams exist: margins of the cheapest 60 neighbouring pairs of large sheets, quartiles 63 / 324 / 1391 (z 9984) in units of one stacking weight; the firmest pairs cost 20 000 to 60 000.
- The density says "same as the solve" at almost all of them: of 101 weak seams (z 9984), 88 round to shift 0, 10 to +1, 3 to -1; of 439 (B7), 372 round to 0. The pooled agreement is only 0.58 to 0.79 (quartiles) even where the shift is 0, i.e. a single pair is right about 80 %, and pooling over thousands of pairs does not make them agree beyond that, because their errors are correlated along a seam. Only 15 of 439 seams reached shift != 0 with agreement >= 0.5; the best had 0.58.
- Pooling over every crossing pair (before restricting to pairs already one wrap apart) gives median shifts of -28 and similar: the cut sets are half the volume and cross many slack stackings. This filter is necessary.
- Time: one constrained cut 2 to 10 s on 1.18 million nodes; pooling over 20.6 million pairs about 1 s each. 250 pairs take about 37 minutes per round; 60 pairs about 7 minutes. The density of all stacked pairs takes 45 s to read and sample.

## Variants tried: 7 runs, 6 finished

B1 default (300 pairs, firmest first, stopped by me after 25 min with no output: too slow); B2 6 pairs firmest first (margins 7000 to 60000, nothing); B3 weakest first, 60 pairs, 20 pairs needed (1 relation, no shift); B4 10 pairs needed (shifts of -28 from unrelated pairs); B5 only pairs one wrap apart (0 shifts above agree 0.6); B6 agree 0.5, off 0.35 (4 then 45 relations; 4 shifts); B7 250 pairs, 2 rounds, beta 3. Constants were chosen by looking at the log of the pooling, and only B6 and B7 were scored beyond the first line. Scores were identical in B2 to B5 as well, to 4 digits.

## Failures / caveats

- My baselines are lower than the brief's: z 9984 exact 0.8906 (brief 0.920), within one 0.9793 (0.989), 300-1000 0.9202 (0.925), next wrap 0.9576 (0.962), two or three 0.9126 (0.924); z 8320 exact 0.9368 (0.953), within one 0.9991 (0.999). The brief says a slightly different draw of scoring tiles; I did not find out more. The comparison below is against my own baseline, as the brief asks.
- "certified optimal" after the seam stage holds for the problem with the added relations only.
- The lasagna unit I use (1250 to 1400) is not the 1000 to 1100 of the brief; I take the median of pairs the solve counts as one, not the integral to the next sheet. I did not investigate the difference.
- Three slabs were not run (no clear gain, as the rules say).

## Overlap with other projects

Idea of using the lasagna density for step counts and a robust estimate with a spread is the one turncount and sheetwalk use (second opinion on every gap); I read none of their code. Here it is limited to the seams of a constrained minimum cut, which is method B of the brief and A's theory.

## Verdict

Clean negative: weak seams exist and the density agrees with the solve at nearly all of them, and where it disagrees it is too noisy (agreement at most 0.58) to move any scored point, so there is no gain at either height.
