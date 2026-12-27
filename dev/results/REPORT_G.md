# Method G, agreement: report

Branch `method-G`, started from `dev/baseline-0.5` (0567814). `bench/`, `dev/run.py` and `foliation/` are unchanged; the whole
method is one new file, `dev/method_g.py` (commands `recto`, `disturbed`, `agree`). It is a driver, not an option of the solver,
so with it unused nothing changes. Commit: see the last commit of the branch (the report is in it).

**Verdict: a clean negative result for the vote. At z 9984 the majority number of three different inputs gives exact 0.8905
against 0.8906 for the baseline (needed: +0.5 points), so I stopped before `--slabs 3`. Agreement of different inputs does
mark wrong pairs better than five disturbed solves at z 9984 (area under the curve 0.718 against 0.610), but at z 8320 the
two are nearly equal (0.632 against 0.621) and at neither height does any level of agreement keep pairs that are 99 % right.**

## Heights, slabs, set-up

Scroll 1 only, z 8320 and z 9984, first slab (`--slabs 1`) only. Nothing else was read. The references were used for scoring only;
offsets between runs come from the baseline's own patch centres, never from a reference. Peak memory is the peak of one
process; jobs ran one at a time. The solver was certified optimal in every run.

## Baseline against method, first slab, on papyrus

"Method" = the vote of the three other inputs (m7 only; recto first, m7 where it has nothing; no fibres) with the numbers of each
run aligned to the baseline by the most common offset per 512-voxel block (`vote of inputs, offsets by block`). This is the
vote variant that does not break on loose sheets (see "what failed").

| | z 9984 baseline | z 9984 method | z 8320 baseline | z 8320 method |
|---|---|---|---|---|
| exact | 0.8906 | 0.8908 | 0.9368 | 0.9361 |
| within one | 0.9793 | 0.9793 | 0.9991 | 0.9990 |
| scored | 0.743 | 0.743 | 0.803 | 0.803 |
| elsewhere: exact | 0.5670 | 0.5675 | 0.7120 | 0.7128 |
| elsewhere: within one | 0.9364 | 0.9365 | 0.9396 | 0.9397 |
| all segments: exact | 0.7991 | 0.8000 | 0.9126 | 0.9126 |
| all segments: within one | 0.9668 | 0.9671 | 0.9890 | 0.9890 |
| same wrap, 30 to 100 | 0.9731 | 0.9733 | 0.9909 | 0.9909 |
| same wrap, 100 to 300 | 0.9544 | 0.9546 | 0.9826 | 0.9826 |
| same wrap, 300 to 1000 | 0.9202 | 0.9204 | 0.9679 | 0.9679 |
| next wrap, below 100 | 0.9576 | 0.9581 | 0.9828 | 0.9826 |
| two or three wraps, below 150 | 0.9126 | 0.9130 | 0.9605 | 0.9603 |
| hand points, relative (right, steps) | 0.98, 50 | 0.98, 50 | 0.9756, 82 | 0.9756, 82 |
| hand points, same wrap | 1.0, 105 | 1.0, 105 | 1.0, 466 | 1.0, 466 |
| patches whose number the vote changed | | 2.95 % | | 3.21 % |

Gain at z 9984: +0.02 points exact (needed +0.5). At z 8320: -0.07 points (limit -0.3). No clear gain, so stop.

All votes tried, `exact` on papyrus (baseline 0.8906 / 0.9368), same wrap 300 to 1000 in brackets:

| vote | z 9984 | z 8320 |
|---|---|---|
| m7only, recto, nofibres; one offset for everything | 0.8905 (0.9201) | 0.7718 (0.9045) |
| the same; offsets by 512-voxel block | 0.8908 (0.9204) | 0.9361 (0.9679) |
| m7only and recto only (no run without fibres), one offset | 0.8906 (0.9202) | 0.9368 (0.9679) |
| the five disturbed solves; one offset | 0.8286 (0.9101) | 0.8185 (0.9593) |
| the five disturbed solves; offsets by block | 0.8155 (0.8461) | 0.9398 (0.9690) |

## The other inputs on their own (same lines, all on papyrus)

| run | z 9984 exact | within one | 300 to 1000 | z 8320 exact | within one | 300 to 1000 |
|---|---|---|---|---|---|---|
| baseline: m7, filled with recto, fibres | 0.8906 | 0.9793 | 0.9202 | 0.9368 | 0.9991 | 0.9679 |
| m7 only, fibres (no recto at all) | 0.8917 | 0.9793 | 0.9229 | 0.9354 | 0.9988 | 0.9676 |
| recto first, m7 where it has nothing, fibres | 0.8151 | 0.9902 | 0.8580 | 0.8037 | 0.9941 | 0.9091 |
| baseline inputs, no fibres | 0.8176 | 0.9704 | 0.8608 | 0.7758 | 0.9948 | 0.9052 |

Recto as first prediction scores 0.804 / 0.806 of the points (baseline 0.743 / 0.803), but numbers them worse. Fibres are worth
7 to 16 points of exact. m7 alone is as good as the baseline in both places (the filled-in recto patches change nothing measurable here).

## Does agreement say where the numbers are wrong?

Measured on the very pairs that `bench/papyrus.py` draws (same seed; the driver asserts that their number and share right equal
`papyrus.pairs`, which they do). For a pair, a run "agrees" if its difference of numbers between the two places equals the
baseline's; that needs no offset between runs. Score of a pair = number of agreeing runs (a run without a surface at one of the
places does not agree). Area under the curve: chance that a right pair gets a higher score than a wrong one. Pooled over the
five kinds of pairs (baseline right: 0.9362 at z 9984, 0.9736 at z 8320):

| score from | z 9984 area | best level: share kept, right | z 8320 area | best level: share kept, right |
|---|---|---|---|---|
| 3 inputs (m7 only, recto first, no fibres) | 0.718 | 0.782, 0.9674 | 0.632 | 0.801, 0.9819 |
| recto first, alone | 0.700 | 0.827, 0.9650 | 0.624 | 0.824, 0.9814 |
| 5 disturbed solves (every weight times exp(0.7 n)) | 0.610 | 0.946, 0.9498 | 0.621 | 0.970, 0.9800 |
| first 3 of the disturbed solves | 0.597 | 0.963, 0.9482 | 0.594 | 0.978, 0.9785 |
| m7 only, alone | 0.526 | | 0.508 | |
| no fibres, alone | 0.584 | | 0.538 | |
| 3 inputs + 5 disturbed | 0.725 | 0.770, 0.9678 | 0.672 | 0.785, 0.9836 |

Same wrap, 300 to 1000, 3 inputs: area 0.693 (z 9984, baseline right 0.9202, 0.751 kept at 0.9551) and 0.597 (z 8320, baseline 0.9679,
0.785 kept at 0.9755). Share of pairs kept at 99 % right: 0.000 at z 9984 for every score; at z 8320 the baseline itself is already
above 0.97 at the top, so `kept at 99 %` is also 0.000 there for all scores (the curves are in `G_agree_*.json`).

Reading: different inputs mark wrong pairs better than disturbed solves of one input at z 9984 (+0.11 area) but this is mostly
the recto-first run (0.700 alone), which is also the run that disagrees most because it numbers worse, so it is not clear that
"agreement" is more than "the worse run disagrees where the sheet is hard". At z 8320 the advantage is +0.01. Nothing reaches
99 %. The five disturbed solves keep about 95 to 97 % of the pairs for a gain of 1 to 1.5 points of accuracy; the inputs keep about
78 to 80 % for 3 to 3.5 points. The marks (how many of the three input runs give the baseline's number, per patch) were
written as `agreement000.npz` into each baseline work directory (not committed).

## Cost

| | z 9984 | z 8320 |
|---|---|---|
| baseline, patches to scores | 1052 s, 8.8 GB | 824 s, 7.5 GB |
| m7 only | 670 s, 8.8 GB | 517 s, 7.0 GB |
| recto first | 1171 s, 9.1 GB | 921 s, 7.7 GB |
| no fibres (reuses patches and relations) | 305 s, 2.9 GB | 139 s, 2.8 GB |
| 5 disturbed solves (about 295 s / 160 s each) | 2.9 GB | 2.8 GB |
| agreement, votes and scores | 606 s, 9.8 GB | 582 s, 9.6 GB |

The extra inputs triple the time (about 1500 s more of extraction and solving at z 9984, about 800 s more of disturbed solves).

## Variants, failures, honesty notes

- Variants tried: 5 votes (table above) and 2 forms of the agreement score (strict: a missing surface disagrees; neutral: it says
  nothing; the areas differ by at most 0.01, strict is in the tables). 3 other inputs plus 5 disturbed solves, 2 runs each of
  heights. Constants (exp(0.7 n), 512-voxel blocks) were fixed beforehand, not tuned.
- Failures: the first `agree` run crashed twice on patch centres a little outside the region (z below 0) when looking up numbers;
  fixed in the driver, no number came from a crashed run. A first attempt at the z 8320 chain reused the baseline's patches for the
  m7-only run, which would have been wrong; I killed it before that run and redid it from scratch (a BrokenPipe traceback from
  the killed workers is in the first part of one log). Leaked-semaphore warnings at exit are harmless.
- A vote with one offset for everything is not sound: the solver leaves unconnected sheets free to differ by constants between
  runs, so at z 8320 that vote moves 12 % of the patches and loses 16 points (0.7718). Offsets by block repair it (0.9361). The
  numbers of the disturbed vote at z 9984 (0.8155) are low in every form I tried; I did not look for the reason.
- My baseline is lower in `exact` than the brief's figures: 0.8906 against 0.920 at z 9984, 0.9368 against 0.953 at z 8320 (300 to
  1000: 0.9202 / 0.925 and 0.9679 / 0.976; next wrap 0.9576 / 0.962; two or three 0.9126 / 0.924). The pair figures are close,
  `exact` is not. A bootstrap over tiles of my own scores gives a spread of 0.0095 (standard deviation) around 0.893 at z 9984, and
  two segments with unclear offsets (flatboi 0.60 and w046-052 0.48 at z 9984) carry much of it, so a different draw of tiles can
  explain part of it; I did not find out the rest. Everything above is compared with my own baseline, as the brief says.
- Not done: `--slabs 3` (the gate failed), any change of the solver, a margin per patch in the sense of method A.

## Overlap with other projects

I read none of the repositories named in the brief. Disturbing every weight by exp(0.7 n) and re-solving five times is what the
brief describes for turncount and sheetwalk, and I implemented only that sentence, in my own code. Agreement between solves of
different inputs is the one thing method G adds.
