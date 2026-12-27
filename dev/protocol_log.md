# Protocol log

Every result, in the order it was obtained, as written at the time. `$S` stands for the scratch folder of the machine that ran it (4 cores, 15 GB, no GPU).

```
FIBRE EVIDENCE. Started Fri Dec 25 14:47:28 UTC 2026. Development data: Scroll 1 region z 8320..9088 (already development) and PHerc0139 slabs z 3584, 5376, 6912.
Held out for one final score if anything helps: another height of Scroll 1 with hand segments, never run; PHerc0139 other 16 slabs were scored before and are only a secondary check.
Input: fibres 20260411134726-fibers-20260915212757-L1 (presence, nx, ny; 19.2 um).
Go/no-go question 1: at places where the solver slips on hand-made segments, how often does a fibre cross the slip, and does it say the right thing?
RESULT 1 (Fri Dec 25 14:56:35 UTC 2026), Scroll 1 slab z 8320: horizontal fibres, points 19.2 mm apart on one fibre and one hand segment: fibre right .824, solver .517; where they disagree fibre .789, solver .160. Vertical fibres worse than the solver below 2 mm, better beyond. GO.
Plan: fibre pieces as extra nodes in the solve; weights chosen on this slab alone, checked on slabs z 8576, 8832, then frozen, then one held-out height of Scroll 1.
CHOICE Fri Dec 25 15:18:16 UTC 2026 on slab z 8320 only: horizontal fibres, weight 3, chain 10, piece 32, gap 4 (exact .7247 -> .9208; plateau .915-.922 around it). Next: same setting on slabs 8576 and 8832, never used for choosing.
RESULT 2 Fri Dec 25 15:22:13 UTC 2026: slabs not used for choosing: 8576 .8045 -> .9310, 8832 .7568 -> .9319 (exact, one offset per segment, patches as points).
HELD-OUT TEST, written Fri Dec 25 15:33:58 UTC 2026 before anything was run or viewed there.
 Scroll 1, z 9984..10752 (768 slices, whole cross-section, box from the extent of the team's fit in this height, rounded out to 128). Height = most hand-placed points of any window at least 256 slices away from z 8320..9088.
 Settings: package code as of now. HIGH 150 LOW 50 GAP 4 PIECE 32 WEIGHT 3 ALONG 30 DEPTH .5; solver a=1 b=.05 settle=8000 as always. Fibres 20260915212757.
 Runs: (1) without fibres, (2) with fibres. Scoring: bench/winding.py unchanged: hand-made segments (every one reaching the region with >=500 half nodes), hand-placed points, and the team's fit scored the same way. Reported whatever comes out, first result.
 Caveat to report: the fibre model was trained by the scroll team, possibly also on traces from this scroll; its training data are not listed.
RESULT 3 Fri Dec 25 15:44:27 UTC 2026, joint solve, 3 slabs, public benchmark: hand segments .788/.991 -> .921/.987 (fit .833/.984); points unchanged .964/1.000; against the fit, one offset for all: .235/.425 -> .192/.345 (worse). Looking at why.
ANALYSIS Fri Dec 25 15:54:31 UTC 2026: with fibres wraps 12..43 agree with the fit .82-1.00 under ONE offset (before: slips at 28..44). At wrap 45 solver = fit + 1. Raw sheets between w43 and w46: 3 instead of 2 in half of the rays at angle -.5 (fit misses one), 2 at angles 0..+.2 (there the solver leaves an empty number). Not decided who is right for the whole turn.
One more development try BEFORE the held-out region is scored: price b of empty numbers .05 -> .15, .3 with fibres, on slab 8320. Kept only if hand segments do not get worse and hand-placed steps get better.
RESULT Fri Dec 25 15:58:20 UTC 2026: b .15/.3 make hand segments worse (.921 -> .786/.851). Not kept, b stays .05.
SECOND TEST, written Fri Dec 25 16:09:01 UTC 2026 before running: PHerc0139, all 19 slabs, same frozen settings as the held-out test, fibres 20260102150214-fibers-20260915212757-L1 of ANOTHER scan, moved with the published transform (checked only: horizontal fibres peak at depth 0..1 in all quadrants of slab z 3584). Scoring: bench/winding.py unchanged. Before: 16 unseen slabs .904/.992. No setting was ever chosen on this scroll with fibres.
scoring of the held-out region started Fri Dec 25 17:22:34 UTC 2026
HELD-OUT RESULT (first): {"fit": [[0.011786396919754803, 0.013102398446182969], [0.012013524086752558, 0.018381435026182252]], "largest": [[0.009713861520900292, 0.22633886357775296], [0.03899823558932402, 0.11515320214975483]], "seg": [{"exact": 0.256706360100071, "within_one": 0.3539457759038932}, {"exact": 0.25352518780570765, "within_one": 0.3828240867834161}, {"exact": 0.6397114140163834, "within_one": 0.9335748659053477}, 1158378], "pts": [[0.7625, 0.9818304172274562], [0.8125, 0.9858681022880216], [0.0, 0.8951822916666666]], "steps": [160, 1486]}
CAUSE, found Fri Dec 25 17:30:13 UTC 2026: the automatic direction of winding came out -1 (margin 0.4%), Scroll 1 is +1 (region z 8320: +1, margin 0.9%; the fit's hand points 0.0 right in the held-out region = sign flipped). Both runs, with and without fibres, are therefore wrong from the start. The first held-out result stands as reported: FAILED for both.
PLAN: fix the direction test (small box around the axis, optionally with fibres), check it at many heights of both scrolls where the answer is known (+1 Scroll 1, -1 PHerc0139), then repeat the held-out region with no other change, and report both the failure and the repeat.
DIRECTION CHECK Fri Dec 25 17:42:32 UTC 2026, box of 640 voxels around the axis, one slab, known answer: Scroll 1 z 3072 6656 8320 9984 12288 14336 all +1 (patches margin 3.2 7.5 17.2 3.1 2.4 8.7 %, with fibres 5.2 12.6 39.9 5.3 7.8 19.0 %), PHerc0139 z 3584 5376 7424 all -1 (10.3 29.4 15.3 %), PHerc0139 z 1536 WRONG with margin 0.2 %. New rule: three slabs summed, below 2 % the program stops and asks for --hand.
REPEAT started Fri Dec 25 17:46:32 UTC 2026: direction not given, found by the new check
SECOND TEST RESULT (first) PHerc0139: {"exact": 0.8993527166786587, "within_one": 0.9912249790963805, "exact_by_slab": [0.746, 0.779, 0.828, 0.918, 0.927, 0.936, 0.951, 0.955, 0.952, 0.964, 0.958, 0.945, 0.941, 0.912, 0.847, 0.879, 0.871, 0.887, 0.814], "largest_sheet": 0.9980756312089208, "largest_sheet_right": 0.9002943028441421}
REPEAT RESULT Fri Dec 25 19:09:53 UTC 2026, direction +1 found by the new check:
without fit A 0.1663 0.2838 largest 0.008 0.538 SEGMENTS {'exact': 0.5722493003147504, 'within_one': 0.781629140056182} team {'exact': 0.6397114140163834, 'within_one': 0.9335748659053477} POINTS {'relative_windings': (0.7625, 160, 0.8011695906432749), 'same_windings': (0.9818304172274562, 1486, 0.8951822916666666)}
with fit A 0.1409 0.2981 largest 0.135 0.51 SEGMENTS {'exact': 0.6097431063089941, 'within_one': 0.8788866846573399} team {'exact': 0.6397114140163834, 'within_one': 0.9335748659053477} POINTS {'relative_windings': (0.8, 160, 0.8011695906432749), 'same_windings': (0.9858681022880216, 1486, 0.8951822916666666)}

OUTER WRAPS, started Sat Dec 26 03:54:00 UTC 2026. Both Scroll 1 heights scored so far (z 8320, z 9984) are development from here on. A third height, never run, is kept for one final score.
REFERENCE CHECK Sat Dec 26 04:09:55 UTC 2026: hand segments tested against raw predictions only (profile along the mesh normal). Rule set before seeing any score on it: a tile counts as 'on papyrus' if the recto prediction (not used by the solver) has contrast (best within 2 voxels minus lowest within 14) above 0.4. All methods are scored on the same tiles; scores on ALL tiles are always given next to it.
Density term (lasagna grad_mag) on all stacked pairs, weights .3 and 1, slab z 9984: stopped after ~60 min unfinished (12 min without it); dropped. Density alone (Poisson): hand segments 23.8/59.3 %.
INPUT TEST, slab z 9984 single: m7 72.8/81.5 (on papyrus), recto 83.5/94.8; slab z 8320: m7 (joint) 96.0/99.9, recto single 78.6/99.6 -> neither wins everywhere
fill (m7 + recto where m7 has nothing) z 9984: 73.2/85.2. Exact share on one slab is too noisy (one slip flips a segment). Added local measure: pairs of points on one trace, both on papyrus, share with the right difference, by distance.
Pairs measure (300-1000 vox, points): z 9984 single slab: fill .855, recto .795, m7 joint .760, fit .657; z 8320: m7 single .975, fill .932, fit .862. Next: fill only where m7 has nothing within 8 voxels (reason: a missing wrap is one pitch >=14 away).
fill8: z 9984 pairs .951/.915, next wrap .942; z 8320 .982/.935. Loss at z 8320 comes from detached strips that recto sees between wraps; next: weaker relations for filled patches (same rule for both heights).
CAUSE of the outer failures at z 9984, found Sat Dec 26 08:11:53 UTC 2026: _orient passed the outward side from patch to patch with a weight (up to 1) above the prior from the axis (.9), so one false contact at a sharp fold turned whole processing blocks inside out (cos(normal, outwards) < -.5: 4.4 % of patches at z 9984 slab 0, .08 % at z 8320, .01-.2 % on PHerc0139). Fix: where |cos| > .5 the axis decides, neighbours only elsewhere.

FINAL HELD-OUT TEST 2, written Sat Dec 26 08:26:03 UTC 2026 before any run there. Region: Scroll 1 z 13824..14592 (rule: all 25 hand segments present, most reference points; chosen from segment coverage alone). Only an inner box of 640 voxels at z 14336 was ever read before (direction check). Frozen: orientation CLEAR .5; recto filled in where m7 has nothing within 8 voxels; stacking weight of filled patches x .2; everything else as 0.4.0.
Runs: (1) version 0.4.0 as published, with fibres; (2) the new version. Scores: (a) bench/winding.py unchanged, all segments; (b) the same on tiles that lie on papyrus (recto contrast > .4, 90 random tiles per segment, seed 0), team's fit scored on the same tiles; (c) hand points. First result is reported whatever it is.
Slab z 9984 with fix: on papyrus 92.0/98.9, off 56.1/93.4 (fit on papyrus 69.4/95.5).
Box of the final test, from the outline of the raw prediction: origin (13824,1600,1664), size (768,5568,5504).
z 9984 joint, package, bench unchanged: 77.8/96.0 (fit 63.8/93.3), points .906/.992 (fit .801/.895); on papyrus 89.1/98.7 (fit 69.4/95.5, v0.4.0 69.4/88.2). DEVELOPMENT height.
FINAL TEST, first result, new version, Sat Dec 26 11:50:10 UTC 2026:
{'points': 1868836, 'solver': {'exact': 0.8860028381302586, 'within_one': 0.9925980663899882}, 'fit': {'exact': 0.8293695546227483, 'within_one': 0.9905459423457751}}
{"near_prediction": 0.5233124975875794, "points": 1372318, "exact": 0.17454700732629025, "within_one": 0.35325704392130686, "exact_by_slab": [0.177, 0.18, 0.167], "largest_sheet": 0.16158645445151926, "largest_sheet_right": 0.7713440481988564}
FINAL TEST 2 complete (Sat Dec 26 12:10 UTC 2026), z 13824..14592, first and only scoring of each:
 all segments (bench/winding.py unchanged), exact / within one: 0.4.0 88.28/98.82; new 88.60/99.26; fit 82.94/99.05 (on new's points), 83.03/99.08 (on 0.4.0's points).
 on papyrus: 0.4.0 92.1/99.2, new 92.6/99.8, fit 85.9/99.3; elsewhere 68.0/97.0, 68.1/97.2, 59.3/94.5.
 pairs 30-100/100-300/300-1000/next/2-3: 0.4.0 97.8/95.7/93.6/94.5/92.2; new 98.3/97.5/96.9/96.1/93.1; fit 86.4/84.7/83.8/84.0/79.6.
 => the new version's gain over 0.4.0 is small here (+.3/+.4 points); the large one (z 9984) is at a development height. Both beat the fit in exact.
Surfaces of others, PHerc0139 test 1 region (bench/surfaces.py): ours 91.4/99.3 covered 74.8; turncount's PUBLISHED surfaces 59.1/98.7 covered 65.2 (66.4 with one offset per slab and group).
PUBLISHED SURFACES OF OTHERS on Scroll 1, same tiles (bench/surfaces.py), on papyrus: exact/within one/covered | pairs 30-100/100-300/300-1000/next/2-3
 z 13824: turncount 93.9/100/71.9 | 99.0/98.6/97.8/97.6/96.2; sheetwalk 96.5/100/77.3 | 98.8/98.5/98.1/97.7/96.3; ours(new, patches) 92.6/99.8/81.4 | 98.3/97.5/96.9/96.1/93.1
 z  9984: turncount 72.4/97.7/59.7 | 98.4/85.1/69.2/97.6/87.0; sheetwalk 89.4/99.7/74.4 | 97.5/96.1/94.2/97.3/92.9; ours(new, patches) 89.1/98.7/74.6 | 96.9/94.8/92.9/94.9/91.0
PHerc0139 test 1 region, published surfaces of sheetwalk (other scan, published transform): 88.8/99.1 covered 67.7 (ours 91.4/99.3/74.8).
 cross check on 232,736 trace points where ours and sheetwalk both have a surface: agree 95.5 %, both as the trace 89.25, both off by the same 6.25, only ours right 2.4, only sheetwalk 1.8. Of the former 6.25 % turncount sides with the two in 56 %, with the trace in 30 %.
turncount RUN BY ME, unmodified commit 2d9e18d, z 3072..7936 (its windows end at 8272), 18 min 53 s wall on 4 cores while other jobs ran; surfaces written; its last step (constraints) ended with "array of sample points is empty". Same benchmark: 61.6/98.9 covered 65.8 (its published surfaces 59.1/98.7/65.2; ours 91.4/99.3/74.8; sheetwalk published 88.8/99.1/67.7). One offset per slab and group: 68.4.
z 8320 (development), new version (orientation fix + recto filling), 3 slabs, certified, 26m26s, 9.2 GB:
 all segments 92.02/98.69 (fit 83.26/98.35); hand points relative 96.4 % (338), same 100 % (1088); fit 88.1/96.2.
 on papyrus 96.6/99.6 scored 82.6 (fit 84.7/98.9); elsewhere 69.2/93.6 scored 39.4; pairs 99.2/98.4/97.3/98.7/97.5 (fit 88.5/88.5/87.0/86.4/80.4).
 vs fit one offset 17.8/32.0; largest sheet 14.9 %, right 99.3 %.
Method C (agent): stopped at its gate, level 1 recto splits a level-2 band at 0.1-1.1 % of places; not built.
RECTO OFF at z 13824 (new code, no second prediction, patches of 0.4.0's extraction), certified, 21m45s, 6.9 GB:
 all segments 88.70/99.29 (recto on 88.60/99.26; 0.4.0 88.28/98.82); on papyrus 92.6/99.8 scored 81.3 (on: 92.6/99.8/81.4); elsewhere 68.0/97.3.
 pairs 98.3/97.5/97.0/96.1/93.2 (on: 98.3/97.5/96.9/96.1/93.1). => recto filling adds nothing measurable at z 13824; the gain over 0.4.0 there is the orientation fix.
Method F (agent, branch method-F a256133): no gain. First slab, baseline/method: z 9984 on papyrus 0.8906/0.8906, 300-1000 0.9202/0.9202; z 8320 identical in every line. Baseline already right about the side (11 wrong of 31,438 unclear patches on segments at z 9984, 0 at z 8320). 14 variants of the side count tried. Not built further.
Agents' first-slab baselines are identical to each other: z 9984 0.8906/0.9793 on papyrus, z 8320 0.9368/0.9991 (BRIEF said 0.920 / 0.953 from an earlier draw; cause not established).
Method D (agent, branch method-D 1d3c0bc): clean negative. First slab default: z 9984 0.8906 -> 0.8908 exact on papyrus, z 8320 0.9368 -> 0.9368; heavier weights 0.8372 / 0.8365 (worse). Filtered walked bridges 94-98 % right at 24-120 voxels but the baseline already agrees with 97 % of them. 5 full-solve variants.
Method H (mine, branch method-H): density as second opinion on stacked gaps, first slab z 9984: mode e (empty number between density-confirmed neighbours costs 0.3 more) 0.8329 exact on papyrus vs 0.8906 off (my own baseline run reproduces the agents' 0.8906/0.9793 exactly). Worse. Variants s, m running.
Method H, first slab z 9984, exact/within one on papyrus | pairs: off 0.8906/0.9793 | .9731 .9544 .9201 .9575 .9128 ; e 0.8329/0.9715 | .9736 .9499 .9025 .9594 .8706 ; s 0.8343/0.9783 | .9734 .9544 .9190 .9572 .9118 ; m 0.8419/0.9916 | .9737 .9550 .9212 .9601 .9207. All below the gate (exact falls 4.9-5.8 points in every variant). Stopped; 3 variants solved (es stopped unfinished). Overlap: turncount and sheetwalk use the same density on gaps.
RECTO OFF at z 9984 (development), new code without second, 3 slabs, certified, 64m25s incl. extraction, 9.3 GB:
 all segments 78.03/96.13 (recto on 77.77/96.04; 0.4.0 61.0/87.9); hand points relative .912 (160) same .99 (1486) (on: .906/.992).
 on papyrus 89.0/98.7 scored 74.2 (on 89.1/98.7/74.6); elsewhere 53.7/91.7 (on 53.2/91.6); pairs 97.0/95.0/93.2/95.0/90.8 (on 96.9/94.8/92.9/94.9/91.0).
 => recto filling adds nothing measurable at z 9984 either. The 0.4.0 -> 0.5.0 gain there is the orientation fix (CLEAR=0.5).
NEW UNSEEN HEIGHT for phase 3, written Sat Dec 26 15:25:02 UTC 2026 before anything was run or scored there:
 Scroll 1 z 15232..16000. Rule: among heights at least 256 slices from every height used so far (8320, 9984, 13824 and their 768-slice regions), the one with the most hand-placed relative-winding steps (381); 22 hand segments, 9.6 million segment points. Chosen from reference counts only (work/hsel.py).
 Box: from the outline of the raw prediction, as for z 13824, computed before the run.
 Scoring rule: bench/winding.py and bench/papyrus.py unchanged; headline = all hand segments exact / within one and hand points, version vs the team's fit; also 0.4.0 if time allows. Scored once, after the version is frozen at the end of phase 3.
 Box of z 15232 (same rule as z 13824): [[15232, 1664, 1088], [768, 6080, 6272]]
Method G (agent, branch method-G c0a1cb5): clean negative. Vote of three inputs (offsets by 512-voxel block): z 9984 0.8908 vs 0.8906, z 8320 0.9361 vs 0.9368. Agreement AUC for wrong pairs: 0.718 (inputs) vs 0.610 (5 disturbed) at z 9984, 0.632 vs 0.621 at z 8320; nothing reaches 99 % right. Side results, first slab: m7 only + fibres 0.8917 / 0.9354 (baseline with recto 0.8906 / 0.9368) -> recto filling changes nothing measurable (agrees with my 3-slab ablations); no fibres 0.8176 / 0.7758 -> fibres worth 7-16 points; recto as first prediction 0.8151 / 0.8037.
Method B (agent, branch method-B 924c1a3): clean negative. z 9984 and z 8320 first slab: every printed score identical to the baseline (0.8906 / 0.9368). Weak seams exist; density agrees with the solve at 88 of 101 of them and is too noisy elsewhere (pooled agreement at most 0.58). 7 variants.
Method A (agent, branch method-A 464bdc1): changes no number (scores identical by construction). Exact pair margin by one minimum cut in the final residual graph, brute-force tested. Predicts wrong pairs: AUC 0.792 (z 9984, 10,000 pairs) and 0.826 (z 8320, 5,000) vs five disturbed solves 0.675 / 0.665; keeps 25.6 % / 88.5 % of pairs at 99 % right (disturbed solves 0 / 0). Sheet margin weak (0.648 / 0.644). Cost 1.8 s of one core per pair vs 11 / 6 min for five disturbed solves of all pairs. Tile draws: five other draws of the z 9984 tiles give exact 0.8667-0.9027 on the same solve (explains the brief's 0.920).
RECTO OFF at z 8320 (development), 3 slabs, certified, 46m26s incl. extraction, 7.7 GB:
 all segments 92.12/98.71 (recto on 92.02/98.69); hand points .964 (338) / 1.0 (1088) (same as on); on papyrus 96.6/99.6 scored 82.5 (on 96.6/99.6/82.6); pairs 99.1/98.4/97.3/98.8/97.5 (on 99.2/98.4/97.3/98.7/97.5).
 => recto filling: no measurable effect at any of the three heights. Phase 3 rule: not kept in the default (stays an option).
WRITTEN SURFACES, frozen candidate (no recto) at z 13824: 337 pieces, 148 turns, 0.095 m2, 34 min, peak 12.35 GB (after the float32 fix; the first attempt with recto patches was killed at 14 GB).
 Same tiles, same rule (bench/surfaces.py), on papyrus exact/within one/covered/right of all | pairs:
 foliation 93.6/99.8/77.8/72.8 | 98.8/98.2/97.6/96.3/93.5 ; sheetwalk 96.5/100/77.3/74.6 | 98.8/98.5/98.1/97.7/96.3 ; turncount 93.9/100/71.9/67.5 | 99.0/98.6/97.8/97.6/96.2
 => on Scroll 1 at z 13824 sheetwalk is ahead of foliation; turncount equal in exact with less coverage.
Method E (agent, branch method-E 21bea46): clean negative. One slab strict +1.07 at z 9984 (one segment, within the 3-point spread of tile draws), 0 at z 8320; at three slabs z 9984 every number identical to the baseline (0.8905/0.9869). Loose variant -5.3 / -11.4. 7 variants.
PHASE 2 SUMMARY: 8 methods tried (A-G by agents, H by me), none passes the rule (helps z 9984 without hurting z 8320): A changes no number (confidence only), B identical, C stopped at its gate, D +0.02/0, E vanishes at 3 slabs, F identical, G identical, H -5 to -6. Variants: A 1, B 7, C (gate), D 5, E 7, F 14, G (several), H 3.
PHASE 3 DECISION (about 17:09 UTC 26 Dec, by file times): FROZEN = dev/baseline-0.5 code with the second prediction off (no --second), i.e. 0.4.0 + orientation from the axis. Recto filling stays an opt-in option. Nothing from the swarm is kept.
z 15232 queued (queue9.sh written 17:11 UTC by file time): frozen code (sha in results/frozen_code.sha) then 0.4.0 (v040), each scored once with winding.py + papyrus.py.
PHerc0139 REGRESSION, frozen code (test 1, 19 slabs, no fibres, same patches as 0.3.0): 90.43 % exact, 99.13 % within one (0.3.0: 90.4 / 99.2); by slab 76 80 84 92 93 94 95 95 95 96 95 94 94 92 86 90 89 90 82 (same as 0.3.0 rounded); largest sheet 69.3 %; certified, solve 23m32s, 7.7 GB. => the side rule does not hurt PHerc0139.
UNSEEN z 15232, FROZEN version, scored once (run 47m08s incl. extraction, peak 8.6 GB, certified optimal):
 headline, all 22 hand segments (1.81 M points) exact / within one: solver 92.71 / 99.67 ; team's fit 92.87 / 99.91  (fit ahead by 0.16 / 0.24)
 hand points "n wraps apart": solver 95.1 % (329 steps) ; fit 84.2 % (342) ; "same wrap": no steps at this height.
 on clear papyrus (80 % of points): solver 94.3 / 99.8 scored 82.6 ; fit 93.1 / 100.0
 pairs (same 30-100 / 100-300 / 300-1000 / next / 2-3): solver 99.2 97.5 97.4 96.7 93.4 ; fit 94.1 93.7 94.0 92.5 91.3
 per segment: fit far ahead on 20230929220926 (54.8 vs 91.7, 111k points); solver ahead on the two large jordi segments (97.2 vs 92.2, 93.6 vs 89.0).
UNSEEN z 15232, 0.4.0 (v040), scored once (44m11s incl. extraction, 9.6 GB, certified): segments 92.712 / 99.666 (0.5.0: 92.715 / 99.667); on papyrus 94.3/99.8; pairs and hand points identical to 0.5.0. => at z 15232 the side rule changes nothing measurable; the 0.4.0 -> 0.5.0 gain is at z 9984 (+17 points), z 13824 (+0.4) and nil elsewhere.
PHASE 3 COUNT: 8 methods tried after the first unseen test (A-H), plus the second prediction (recto) switched off after it. None kept.
PHASE 3.1 CHECK, my own re-run of the best agent result (method E strict, smax 8000 far 1.2 share 0.5, branch method-E code) on top of the FROZEN version, z 9984, three slabs, same patches/relations/fibres as off9984: segments 78.025 / 96.128 (frozen 78.031 / 96.130); on papyrus 89.0/98.7 (same); pairs 97.0/95.0/93.2/95.0/90.8 (same); hand points same. 174 strips found. Peak 13.6 GB, 23 min from relations. => confirms the agent: no gain. Not kept.
WRITTEN SURFACES of the frozen version at z 9984 (relations recomputed, identical counts; write 35 min): on papyrus 90.3 / 99.2 / covered 73.2 / right of all 66.1 | pairs 98.4 96.7 95.0 97.4 93.4 (sheetwalk 89.4/99.7/74.4, turncount 72.4/97.7/59.7).
WRITTEN SURFACES of the frozen version at z 8320: on papyrus 97.4 / 99.6 / covered 80.6 / right of all 78.5 | pairs 99.5 98.9 97.9 99.4 99.0 (sheetwalk 96.3/99.6/80.8/77.8 | 99.5 99.3 98.5 98.9 98.5; turncount 88.4/99.6/72.4/64.0).
 => Scroll 1, written surfaces: sheetwalk ahead at z 13824 (96.5 vs 93.6 right; 74.6 vs 72.8 of all); foliation slightly ahead at z 9984 (90.3 vs 89.4; of all 66.1 vs 66.5) and z 8320 (97.4 vs 96.3; 78.5 vs 77.8). turncount behind at all three on right-of-all.
WRITTEN SURFACES at z 15232 (unseen; frozen version, relations recomputed, write 37 min), all three programs, bench/surfaces.py, on papyrus right / within one / covered / right of all | pairs:
 foliation 95.1/99.8/79.0/75.1 | 99.6 98.3 98.1 97.6 93.9 ; sheetwalk 97.9/99.9/79.6/77.9 | 99.5 99.2 99.0 98.7 99.1 ; turncount 94.3/99.9/73.0/68.8 | 99.7 99.4 99.1 99.0 98.9
 => at both unseen heights sheetwalk's surfaces are ahead of foliation's (right +2.9/+2.8, right of all +1.8/+2.8); foliation ahead of turncount on right of all (covers more), turncount ahead on pairs.

== 2026-12-27 06:22 UTC: real use (no change to the method; outputs only) ==
tifxyz: all 1099 written surfaces of Scroll 1 z 13824, z 15232 and PHerc0139 test 1 (0.3.0 set) read with the team's vc_reader (villa, built here): points and validity identical to the raw tif files, 0 of 1099 different. meta.json fields uuid, scale [0.05,0.05], bbox, format tifxyz, type seg, as lasagna/tifxyz_format.md asks.
point collections (new foliation/pcl.py, rays every 64 voxels of height, 32 per turn, from the written surfaces), checked by new bench/pcl.py: neighbouring pair right if hand-made segment points (within 8 vox, 3 along normal) on the same segment differ by the same number of windings.
 first export (cut only at wrong-direction steps): pairs checked / right / within one; by step 1 | 2 | 3
  z 15232 (looked at first): 6438 / 97.10 / 99.97; step1 6104 99.0, step2 279 60.6, step3 36 58.3
  z 9984: 3811 / 90.00 / 99.63; step1 3353 93.1, step2 392 69.9, step3 49 57.1
  z 8320: 4945 / 95.55 / 99.94; step1 4615 97.2, step2 290 73.4, step3 27 66.7
  z 13824: 4948 / 94.54 / 99.94; step1 4686 97.0, step2 228 49.6, step3 25 56.0
 rule chosen from the development heights (seen first at z 15232): cut also at steps > 1 (--max-step 1, default). Scores:
  z 8320 34881 pairs, 4615 checked, 97.18 right; z 9984 32032 / 3353 / 93.11; z 13824 37306 / 4686 / 96.97; z 15232 34723 / 6104 / 99.05
 same_windings (one point per piece of a turn): 188 pairs at z 15232, 1 checkable: not scored.
ingest with the team's vc_object_ingest (villa vc_object_store, built here, OpenCV core via a stub CMake config):
  z 15232: 339 surfaces, 3973 + 85 collections ingested, 0 problems; vc_object_links --link-pcl-surfaces: 38879 edges for 38969 points
  z 13824: 337 surfaces, 4422 + 71 collections, 0 problems; 41905 edges for 41988 points
 fit_spiral.py itself not run (needs the team's full inputs: lasagna predictions, fibres, tracks; Python 3.14, torch; built for CUDA).
== 2026-12-27 06:28 UTC: exporter fix found by a new unit test (synthetic spiral): a ray on the cut met each sheet twice (end of one piece, start of the next, same winding). Such hits within 10 voxels are now merged (met_twice). Re-run, final:
  max-step 1 (default): pairs / checked / right / within one
   z 8320 34881 / 4616 / 97.18 / 99.98   (met twice 157, cut at wrong steps 599, at gaps 7773)
   z 9984 32032 / 3356 / 93.12 / 99.76   (169, 805, 6572)
   z 13824 37306 / 4686 / 96.97 / 99.96  (207, 633, 6277)
   z 15232 34723 / 6104 / 99.05 / 99.97  (229, 478, 5388)
  max-step 99: z 8320 4946 checked 95.57 (step 2: 290, 73.8); z 9984 3814 90.01 (391, 69.8); z 13824 4948 94.54 (227, 49.3); z 15232 6438 97.10 (279, 60.6)
  ingest of the final exports: z 15232 339 surfaces + 3886 + 85 collections, 0 problems, 38792 links for 38882 points; z 13824 337 + 4377 + 71, 0 problems, 41860 links for 41943 points
== 2026-12-27 07:19 UTC: PHerc0139 test 1 surface set written with the frozen 0.5.0 (outputs only) ==
 tallwrite.py on tallnew (layers of the 0.5.0 regression solve; relations recomputed): 450 surfaces, 120 turns, 69 MB, 68 min 7 s, peak 7.7 GB
 bench/surfaces.py PHerc0139: right 91.453 / within one 99.277 / covered 74.820 / right of all 68.425 (0.3.0 set: 91.402 / 99.274 / 74.847 / 68.412)
 vc_reader: 1126 surfaces (this set + Scroll 1 z 13824 + z 15232) read back, 0 different
 foliation-pcl on it (hand -1): 11664 collections, 165433 points; bench/pcl.py PHerc0139 (trace point within 8 vox, same group): 153769 pairs, 54280 checked, 91.64 right, 99.35 within one
 same-winding collections: 5 checkable pairs on PHerc0139, 0 right (all one off); 1 on Scroll 1 z 15232, 0 right. Direct look: of 8 turns with a point of more than one piece on a trace, 5 have pieces on different traced wraps (turns 25, 26, 30, 35, 60). same_windings.json removed from foliation-pcl. relative_windings.json unchanged (byte-identical).
 re-ingest, relative windings only: z 15232 339 surfaces + 3886 collections, 0 problems, 38544 links / 38609 points; z 13824 337 + 4377, 0 problems, 41628 / 41683; PHerc0139 450 + 11664, 0 problems, 165253 / 165433
== 2026-12-27 07:55 UTC: Scroll 1 surface sets as downloads (outputs only; the frozen 0.5.0 sets of result 3, no rewrite) ==
 out13824 is the off13824 (recto off) write of 17:02 Dec 26; the recto-on attempt was killed (137). out8320/out9984 from off8320/off9984, out15232 from frz15232.
 vc_reader: z 8320 + z 9984, 722 surfaces, 0 different. ingest relative windings: z 8320 370 + 4997, 0 problems, 39795 / 39878 links; z 9984 352 + 4409, 0 problems, 36320 / 36441
 zips: z8320 24.9 MB 370 pieces 893 cm2; z9984 26.5 MB 352 / 950; z13824 26.6 MB 337 / 952; z15232 23.0 MB 339 / 818
```

## Round 2 (from 2026-12-27 11:00 UTC)

- Step 1: clean install from GitHub as the README says (fresh folder, fresh venv, Python 3.13.18): `pip install .` and `pip check` clean, the four commands answer `--help`, `pip install -e '.[test]'` and `pytest -q`: 105 passed in 64 s. Only fault found: `bench/bench.py --help` raised KeyError; it now prints its usage. Python 3.10 to 3.12 were not tested.
- Step 7, largest piece alone (2026-12-27 11:13 to 11:37 UTC, development heights only, bench/surfaces.py and the new bench/pieces.py, 40 s and 1.3 GB a height). Folders of symlinks to the wNNN_0 pieces of the frozen 0.5.0 sets; wNNN_0 is the largest piece of every turn (144 of 144 and 138 of 138), holding 73.9% and 76.2% of the area.
  - On papyrus, right / within one / covered / right of all, all pieces then largest only: z 8320 97.377 / 99.599 / 80.648 / 78.532, then 97.446 / 99.593 / 79.497 / 77.467; z 9984 90.309 / 99.155 / 73.192 / 66.098, then 90.485 / 99.148 / 72.617 / 65.707. Pairs (same wrap 30-100 / 100-300 / 300-1000, next wrap, two or three): z 8320 99.52 98.93 97.89 99.36 99.00 then 99.53 98.94 97.89 99.36 99.00; z 9984 98.40 96.66 94.97 97.42 93.45 then 98.51 96.91 95.19 97.61 94.22.
  - Within the all-pieces scoring (one offset per segment from all covered points), points on smaller pieces: z 8320 1,813 of 431,861 (1.4% of the weight), right 92.5% against 97.4% on the largest pieces; z 9984 2,898 of 334,831 (0.8%), right 68.1% against 90.5%.
  - Rule "drop the smaller pieces": right of covered +0.07 and +0.18 points, right of all -1.07 and -0.39. It does not help both heights on right of all, so it is not adopted; the smaller pieces are marked unverified in turns.json instead (no surface or number changes).
- Project C (agent, branch projC, verified by the lead): related work of 14 repositories in docs/related_work.md (citations spot-checked against the files: turncount docs/method.md:58, HerculeX README.md:79, windvote REPORT.md:218-229 and 267-277, sheetwalk README.md:283-284 and docs/spiral_fit.md:27-39, vesuvius-wraps README.md:111-112, curlwind README.md:38-41, jury README.md:25, scrollread README.md:94 and 108-111, onesheet README.md:42-45, spiral-fit-repair README.md:61; all as quoted). The generation 19 FIT_NOTES.md was fetched again by the lead: lines 15-17 list abs_winding.json and relative_windings.json of spiral dataset revision 20261019084150 among the fit's inputs, lines 98-99 same_windings.json in its checkpoint manifest.
- Project C, ink: the team's 3D ink prediction (ink3d-20260428123845-v3-78k-fullsup, level 2 = the frame of the surfaces) rendered on 19 largest pieces at z 13824 and 15232 without a GPU (bench/ink_render.py). Letter-like Greek capitals on turns 20, 30, 40 (z 13824) and 30 (z 15232); unsure on 50 to 125; nothing legible on the outer turns 136, 138, 140 or on turn 94. Not new text (model trained on this scroll). The lead re-rendered turn 30 at z 13824: byte-identical JPEG, 52 s, 1.2 GB peak, and agrees with the description of turns 30 and 136 by eye.
- Step 7, confidence at z 9984 (2026-12-27 13:48 UTC; foliation.confidence on p4/off9984, 6.4 GB peak, 2 h 3 min: solve 31 min, labels identical to the written ones, 352 piece cuts 19 min, 1,697 part cuts 72 min). Piece margins: median 39,258 contact weights, 0 for 5 pieces; part margins (one sheet of a piece, >= 150 ridge points): median 7.2. Against the hand-made segments (bench/pieces.py, 334,831 covered points, right 90.31%): AUC of right against confidence 0.464 per vertex and 0.421 per piece; right by confidence decile per piece 94.0 96.8 96.8 98.6 98.2 95.1 87.2 97.7 94.4 94.4%. **The raw margin does not tell right from wrong points here.** It grows with the size of the piece, and the large pieces are not the more accurate ones at this height. Checked after seeing this (so not a pre-declared test): margin divided by piece area gives per-piece AUC 0.724 at z 9984.
- Pre-declared before any confidence run at z 8320 (2026-12-27 14:05 UTC): the candidate is the density, margin divided by the ridge points of the set the cut moves (the part where the vertex lies on a part, else the piece). It is kept as the published confidence only if its AUC exceeds 0.5 per vertex and per piece at both z 8320 and z 9984; otherwise the raw margin is published with the note that it did not predict accuracy. The raw margin is reported at both heights either way. No other variant will be tried.
