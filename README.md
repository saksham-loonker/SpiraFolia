# SpiraFolia

**SpiraFolia** is the project behind **`foliation`**, a program that reconstructs and flattens individual turns of a rolled papyrus scroll from a 3D surface prediction. It assigns a wrap number to each patch and exports the resulting surface pieces in tifxyz format.

The minimum-cut solver certifies the optimum of the wrap-numbering objective. Geometric accuracy is measured separately against reference traces and hand-labelled points. The [results](#results) include comparisons with turncount and sheetwalk. See [related work](#related-work-and-what-is-new-here) for the methods behind each approach.

[Installation](#installation) · [Usage](#use) · [Surface downloads](#downloads) · [Results](#results) · [Reproduction](#reproduce) · [Limitations](#limits) · [Related work](#related-work-and-what-is-new-here)]

![Turn 94 of Scroll 1, unrolled](docs/paris4_turn94.jpg)

*Scroll 1 (PHercParis4), turn 94, z 13824 to 14592, from a height that was never used to choose any setting. It was rendered from the 2.4 µm CT, read at level 2 (9.6 µm), exactly as `foliation-scroll` wrote it. One pixel is about one voxel of 9.6 µm. The strip is about 13 cm long and 768 slices (7.4 mm) tall, with 10.4 cm² of surface; 22% of that area was bridged over holes in the prediction, and 97% is flattened to within 10% of true lengths. Black: no surface. Detail below, full resolution:*

![Detail of turn 94 with fibres](docs/paris4_turn94_detail.jpg)

*The crossing horizontal and vertical papyrus fibres are visible across the strip. No ink is claimed here.*

- **PHerc0139, head to head:** the written surfaces of four programs, scored against the scroll team's traces under one rule. foliation 0.5.0 gets 91.5% of the points it covers right and covers 74.8%. [pherc139-unrolled](https://github.com/AndreasHad04/pherc139-unrolled), scored on 27 December after the freeze, is slightly ahead: 91.9% and 77.6%. sheetwalk gets 88.8% and 67.7%; turncount, run here unmodified, 61.6% and 65.8% (result 1). [Download the 0.5.0 surfaces](outputs/foliation-0.5.0-PHerc0139-z3072-7936.zip): 120 turns in the test box spanning 46 mm of the scan's 196 mm height (pherc139-unrolled and spiral-fit-repair publish the whole height).
- **Ahead of the team's human-guided fit on the team's hand-placed winding points, at all four heights of Scroll 1:** "n wraps apart" steps right 95.1% against 84.2% at z 15232 and 100% against 95.0% at z 13824 (the two heights never used to choose settings), 91.2% against 80.1% and 96.4% against 88.1% at z 9984 and z 8320. On the hand-made segments it is ahead at z 13824 (88.7% against 83.0% exact), and the fit is marginally ahead at z 15232 (92.9% against 92.7%) (result 2). The fit's own notes list these point files among its inputs; foliation uses none. windvote and sheetwalk report the same kind of lead on these points (windvote: 97.4% against 94.2% on 5,960 pairs).
- **Real use:** the team's own reader loads the surfaces unchanged, and `foliation-pcl` turns them into winding constraints for the team's spiral fit that its ingest takes with 0 problems; 91.6% (PHerc0139) and 97.0% to 99.0% (Scroll 1, unseen heights) of neighbouring constraint pairs have the right wrap difference ([Real use](#real-use-the-outputs-go-straight-into-the-teams-own-tools)). In a pre-registered fit comparison, adding the constraints raised exact segment agreement from 57.62% to 63.25% on common covered points and reduced same-wrap agreement from 93.86% to 91.56%. [Fit comparison](docs/spiral_fit.md#4-pre-registered-cpu-fit-comparison).
- **Not ahead everywhere:** on Scroll 1, sheetwalk's published surfaces are better than foliation's at both unseen heights (97.9% against 95.1% of covered points right at z 15232). At the two development heights foliation is ahead of sheetwalk, and a point-by-point map there found no fix that helps both (result 7). foliation gets more of all points right than turncount, because it covers more (result 3).
- 4 CPU cores, 16 GB of memory, no GPU, no training. Input: zarr / OME-Zarr (local, `https://`, `s3://`), `.npy`, `.tif`. Output: tifxyz, optional OBJ.

## Downloads

The ZIP files and their matching README files use the program name and version, `foliation-0.5.0`. Each archive contains one tifxyz per piece of every turn, `turns.json`, the spiral-fit constraints made from the surfaces (`relative_windings.json`) and a README with the scores of that region:

| scroll and region | turns | pieces | surface | download |
|---|---|---|---|---|
| PHerc0139, z 3072 to 7936 (test 1, 46 mm) | 120 | 450 | 2,173 cm² | [67 MB](outputs/foliation-0.5.0-PHerc0139-z3072-7936.zip), [README](outputs/foliation-0.5.0-PHerc0139-z3072-7936.README.txt) |
| Scroll 1, z 15232 to 16000 (unseen) | 151 | 339 | 818 cm² | [23 MB](outputs/foliation-0.5.0-PHercParis4-z15232-16000.zip), [README](outputs/foliation-0.5.0-PHercParis4-z15232-16000.README.txt) |
| Scroll 1, z 13824 to 14592 (unseen; turn 94 above) | 148 | 337 | 952 cm² | [26 MB](outputs/foliation-0.5.0-PHercParis4-z13824-14592.zip), [README](outputs/foliation-0.5.0-PHercParis4-z13824-14592.README.txt) |
| Scroll 1, z 9984 to 10752 (development) | 138 | 352 | 950 cm² | [27 MB](outputs/foliation-0.5.0-PHercParis4-z9984-10752.zip), [README](outputs/foliation-0.5.0-PHercParis4-z9984-10752.README.txt) |
| Scroll 1, z 8320 to 9088 (development) | 144 | 370 | 893 cm² | [25 MB](outputs/foliation-0.5.0-PHercParis4-z8320-9088.zip), [README](outputs/foliation-0.5.0-PHercParis4-z8320-9088.README.txt) |

All 1,848 surfaces load in the team's vc_reader with the same points as the raw files, and the team's vc_object_ingest takes each set with its constraints with 0 problems (Real use). The Scroll 1 sets are the ones scored in result 3. The five rebuilt ZIPs passed the native villa reader, ingest and point-link checks. Four include confidence and weighted constraints. The z 13824 archive retains the original geometry and winding export, with the smaller pieces flagged in `turns.json`. [Validation counts](outputs/README.md#validation-with-villa).

<details>
<summary>Exact archive sizes and SHA-256 checksums</summary>

| Archive region | Bytes | SHA-256 |
|---|---:|---|
| PHerc0139-z3072-7936 | 67,253,494 | `fcc3aeb2b748e931d33a6c1b108b874ea838c47831181c029c85b71f428e5a0c` |
| PHercParis4-z13824-14592 | 26,487,434 | `0950820fa6c79577ac41b47b68480c7bda1e722e305c53254d607ece988bcc7d` |
| PHercParis4-z15232-16000 | 23,202,192 | `d1c435dd9c1fbb4aa635fbf7992b174687c9c9eb77f0895d2005134b026226b0` |
| PHercParis4-z8320-9088 | 25,170,559 | `54abd546c56c699512353e6ff26e310c9e636c704284eda062df3a7173776545` |
| PHercParis4-z9984-10752 | 26,834,767 | `8396792c23dde7ce6949837527be0969146c22e836a5f5357a594cfea2e55301` |

</details>

## Results

### 1. Head to head on PHerc0139: the written surfaces of four programs

Region of test 1: z 3072 to 7936, 4864 × 2816 × 3712 voxels at 9.36 ?m, covering 46 mm of the scan's 196 mm height. Reference: the scroll team's traces of w023 to w059, with w041 to w046 left out (see the correction under Protocol); 1 million points drawn from 8.3 million. The rule is the same for every program (`bench/surfaces.py`): a point counts as covered if a written surface passes within 3 voxels, and as right if the nearest surface has the right turn number. Each program gets the best single offset for each of the two groups of wraps, over the whole height.

| program | covered | right, of covered | at most one off | right, of all points |
|---|---|---|---|---|
| **foliation 0.5.0** ([download](outputs/foliation-0.5.0-PHerc0139-z3072-7936.zip)) | **74.8%** | **91.5%** | **99.3%** | **68.4%** |
| foliation 0.3.0, the earlier run of test 1 | 74.8% | 91.4% | 99.3% | 68.4% |
| [pherc139-unrolled](https://github.com/AndreasHad04/pherc139-unrolled) 1.1 (commit `0462848`), its published turns, scored after the freeze | **77.6%** | **91.9%** | 99.3% | **71.3%** |
| [sheetwalk](https://github.com/musicowololo-source/sheetwalk) 1.1.0, its published PHerc0139 surfaces | 67.7% | 88.8% | 99.1% | 60.1% |
| [turncount](https://github.com/YKZidan/turncount), unmodified, run here on this region | 65.8% | 61.6% | 98.9% | 40.5% |
| turncount, its published PHerc0139 surfaces | 65.2% | 59.1% | 98.7% | 38.6% |

- The 0.5.0 surfaces were written with the frozen version from its regression solve of this region: 450 pieces of 120 turns, 2,173 cm² of surface, in 68 minutes at a peak of 7.7 GB. They score 91.45% against 91.40% for the 0.3.0 surfaces. The numbering of 0.5.0 scores 90.43% exact and 99.13% at most one off against all 8.3 million traced points, against 90.4% and 99.2% for 0.3.0. [`outputs/foliation-0.5.0-PHerc0139-z3072-7936.zip`](outputs/foliation-0.5.0-PHerc0139-z3072-7936.zip) (67 MB) holds the surfaces, `turns.json`, the spiral-fit constraints made from them and a README ([shown here](outputs/foliation-0.5.0-PHerc0139-z3072-7936.README.txt)).
- turncount was installed in its own environment at commit `2d9e18d` and run with `turncount run PHerc0139 --z0 3072 --z1 7936`: 19 minutes on 4 cores while other jobs ran. It wrote its surfaces. Its last step, the constraints for the spiral fit, ended with the message "array of sample points is empty". Its published surfaces (slices 1200 to 8400) score within 2.5 points of the run.
- turncount's errors are almost all ±1 and depend on height. In the lower group of wraps, one offset fits the bottom 11 slabs and another the top 8. With one offset per slab and group it gets 68.4%. Its own tables measure other things (pairs of turns, and only the answers it marks as sure), so this says nothing about those tables.
- pherc139-unrolled was scored on 27 December, after foliation was frozen, so nothing in foliation was chosen with it. Its turns are on the same scan (volume 20250728140407) and were read with its own winding number, which starts a quarter turn from foliation's (`locate.py`; checked by a test in `tests/test_benchmarks.py` that fails with any other start). It is ahead by 0.4 points of covered points right and 2.9 points of all points right, level at most one off. It chose between eight solver settings with the team's hand-traced fibres, not with these traces (its README.md:112-114). It numbers the whole scroll in one solve and does not claim a proof of optimality; foliation solves this 46 mm region and certifies its numbering.
- sheetwalk works on another scan of PHerc0139. Its surfaces were moved to this scan with the matrix that sheetwalk publishes for it.
- Where foliation and sheetwalk both have a surface (233,000 points), they give the same number at 95.5% of the points. At 6.3% they agree with each other and both contradict the trace. Of those points, turncount sides with them at 56% and with the trace at 30%. Part of what counts as error here may be in the reference.

![Cross-section of PHerc0139 with the trace points of three programs](docs/section_0139.png)

*Slice z 5504 ± 128, the middle slab of test 1, chosen by position. Trace points on each program's surfaces. Grey: right turn number; orange: one off; red: more; pale: no surface within 3 voxels.*

### 2. Scroll 1 (PHercParis4) at heights never used to choose settings

The whole cross-section at 9.6 µm. For each height, the region and the scoring rule were written down before anything was run there, and each version was scored once. References: hand-made segments (one offset per segment, `bench/winding.py`); the team's hand-placed winding points; and pairs of points on the segments where the papyrus is clearly visible (`bench/papyrus.py`). "Team's fit" is generation 19 of the team's human-guided whole-scroll fit, scored the same way. **The fit had these points among its inputs:** its published notes ([FIT_NOTES.md](https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/segments/20260926044226-spiral-output-generation-19/mesh/spiral-fit/FIT_NOTES.md), lines 15 to 17 and 98 to 99) list `relative_windings.json` and `abs_winding.json` of the spiral dataset, and its checkpoint's manifest `same_windings.json`; `bench/winding.py` reads the same files from the published revision 20261019084150. That revision is dated after the fit, so I cannot confirm that the files are byte for byte the ones it read. foliation uses none of them. The comparison therefore favours the fit on these points; sheetwalk says the same of its comparison (its README.md:283-284). Whether the hand-made segments are among the fit's verified patches was not checked.

**Scoring correction.** The archived 0.5.0 JSON files weight both segment averages by the solver’s point counts. The current scorer weights each method by its own scored points. Recomputing the fit from the archived segment counts leaves the two held-out exact scores unchanged at the precision shown. The fit is evaluated only where both methods have coverage. The solver uses all its covered points.

**z 13824 to 14592** (768 × 5568 × 5504 voxels, 25 segments, 1.87 million points):

| | foliation 0.5.0 | 0.5.0 with second prediction | foliation 0.4.0 | team's fit |
|---|---|---|---|---|
| hand-made segments, exact | **88.7%** | 88.6% | 88.3% | 83.0% |
| hand-made segments, at most one off | **99.3%** | **99.3%** | 98.8% | 99.1% |
| on clear papyrus, exact | **92.6%** | **92.6%** | 92.1% | 85.9% |
| hand-placed points, "n wraps apart" (100 steps) | **100%** | **100%** | **100%** | 95.0% |
| hand-placed points, "same wrap" (218 steps) | **100%** | **100%** | **100%** | 84.9% |
| pairs on one wrap, 300 to 1000 voxels apart | **97.0%** | 96.9% | 93.6% | 83.8% |
| pairs on neighbouring wraps | **96.1%** | **96.1%** | 94.5% | 84.0% |
| run time from extracted patches, peak memory | 22 min, 6.9 GB | 50 min, 7.2 GB | 23 min, 12.6 GB | |

**z 15232 to 16000** (768 × 6080 × 6272 voxels, 22 segments, 1.81 million points), chosen after all method tests by a rule written down first: of the heights at least 256 slices from every height used before, the one with the most hand-placed steps. The headline fixed in advance was the hand-made segments and the hand-placed points, against the fit.

| | foliation 0.5.0 | foliation 0.4.0 | team's fit |
|---|---|---|---|
| hand-made segments, exact | 92.7% | 92.7% | **92.9%** |
| hand-made segments, at most one off | 99.7% | 99.7% | **99.9%** |
| on clear papyrus, exact | **94.3%** | **94.3%** | 93.1% |
| hand-placed points, "n wraps apart" (329 steps) | **95.1%** | **95.1%** | 84.2% |
| pairs on one wrap, 300 to 1000 voxels apart | **97.4%** | **97.4%** | 94.0% |
| pairs on neighbouring wraps | **96.7%** | **96.7%** | 92.5% |
| run time with patch extraction, peak memory | 47 min, 8.6 GB | 44 min, 9.6 GB | |

- On the headline segments the fit is marginally ahead, by 0.16 points exact. foliation is ahead on the hand-placed points, on clear papyrus and on every kind of pair.
- 0.5.0 and 0.4.0 agree here to four digits (92.715% and 92.712%): the side rule of 0.5.0 changes nothing at this height.
- One segment (`20230929220926`) is wrong for about half of its points at both unseen heights: 54.8% here and 54.6% at z 13824, against 91.7% and 81.9% for the fit. The two largest segments go the other way, 97.2% and 93.6% against 92.2% and 89.0%.

The first unseen test was z 13824, and its first run was the "with second prediction" column. The second prediction was dropped afterwards because it added nothing (result 4). Only that one switch differs between the two 0.5.0 columns.

At the development heights, where settings were chosen, the change from 0.4.0 to 0.5.0 is large at one height and nil at the other:

| | z 9984, 0.5.0 | z 9984, 0.4.0 | z 9984, fit | z 8320, 0.5.0 | z 8320, 0.4.0 | z 8320, fit |
|---|---|---|---|---|---|---|
| hand-made segments, exact | **78.0%** | 61.0% | 64.0% | **92.1%** | **92.1%** | 83.3% |
| at most one off | **96.1%** | 87.9% | 93.4% | **98.7%** | **98.7%** | 98.4% |
| on clear papyrus, exact | **89.0%** | 69.4% | 69.4% | **96.6%** | | 84.7% |
| hand-placed points, "n wraps apart" | **91.2%** (160) | 80.0% (160) | 80.1% (171) | **96.4%** (338) | **96.4%** (338) | 88.1% (354) |
| hand-placed points, "same wrap" | **99.0%** (1486) | 98.6% (1486) | 89.5% (1536) | **100%** (1088) | **100%** (1088) | 96.2% (1097) |

At z 8320, 0.4.0 and 0.5.0 give the same numbers on the segments and the points, to every printed digit. Numbers in brackets are steps.

The only change in the numbering from 0.4.0 to 0.5.0 is how the sides of a patch are decided (see How it works). In 0.4.0 the outward side was passed from patch to patch with more weight than the axis had, so one false contact at a sharp fold could turn a whole processing block inside out: in the first slab of z 9984, 4.4% of the patches faced the wrong way, against 0.08% at z 8320.

### Real use: the outputs go straight into the team's own tools

Both checks were run here with the team's own code from [villa](https://github.com/ScrollPrize/villa), built from source; `dev/realuse.sh` repeats them.

**Surfaces.** foliation writes tifxyz as [villa's format description](https://github.com/ScrollPrize/villa/blob/main/lasagna/tifxyz_format.md) asks: float32 `x.tif`, `y.tif`, `z.tif`, invalid points at −1, and `meta.json` with `format`, `scale` as the reciprocal of the 20-voxel step, `uuid`, `type` and `bbox`. The team's C++ reader `vc_reader` read all 1,848 surfaces of the downloads (the 0.5.0 set of PHerc0139 test 1 and Scroll 1 at four heights) back point for point, with the same valid points as the raw files and none different. I did not open them in the VC3D window itself, which needs a desktop.

**Windings as constraints for the team's spiral fit.** `foliation-pcl` turns the written surfaces into the point-collection files (`vc_pointcollections_json_version` 1) that the [spiral fit](https://github.com/ScrollPrize/villa/tree/main/spiral-fitting) ingests, the same kind as the team's hand-made `relative_windings.json`. Every 64 slices it casts 32 rays per turn from the axis and puts a point where each surface crosses a ray, with the surface's winding as `wind_a`. A ray is cut where its winding steps backwards, or by more than one, so that no collection claims a step that the surfaces contradict. The team's `vc_object_ingest`, the first step of the fit's README, ingested the surfaces and the collections with 0 problems, and the store's own detector (`vc_object_links --link-pcl-surfaces`) linked almost every point to a surface:

| | surfaces | collections | points | points linked to a surface |
|---|---|---|---|---|
| PHerc0139 test 1 | 450 | 11,664 | 165,433 | 165,253 |
| Scroll 1 z 8320 | 370 | 4,997 | 39,878 | 39,795 |
| Scroll 1 z 9984 | 352 | 4,409 | 36,441 | 36,320 |
| Scroll 1 z 13824 | 337 | 4,377 | 41,683 | 41,628 |
| Scroll 1 z 15232 | 339 | 3,886 | 38,609 | 38,544 |

How right are these constraints? `bench/pcl.py` checks every pair of neighbouring points of a collection where both lie on the same hand-made segment of Scroll 1 (a segment point within 8 voxels, and within 3 along its normal), or near the same group of traces of PHerc0139 (a trace point within 8 voxels). The pair is right if the reference puts the same number of wraps between them:

| | pairs | checked against the reference | right | at most one off |
|---|---|---|---|---|
| PHerc0139 test 1 | 153,769 | 54,280 | 91.6% | 99.35% |
| Scroll 1 z 8320 (development) | 34,881 | 4,616 | 97.2% | 99.98% |
| Scroll 1 z 9984 (development) | 32,032 | 3,356 | 93.1% | 99.8% |
| Scroll 1 z 13824 (unseen) | 37,306 | 4,686 | 97.0% | 99.96% |
| Scroll 1 z 15232 (unseen) | 34,723 | 6,104 | 99.0% | 99.97% |

- The cut at steps of more than one was chosen from these checks. Steps over a missing sheet were right only 49 to 74% of the time (69.8% and 73.8% at the development heights), and steps of one 93 to 99%. I saw this first at z 15232 and then confirmed it at the development heights. `--max-step` sets the limit.
- A unit test on a synthetic spiral found one fault in the first export: a ray lying exactly on the cut met each sheet twice. Such points are now merged. The scores above are from after the fix; it changed none of them by more than 0.02 points.
- The first export also wrote same-winding collections, one point on each piece of a turn written in several pieces. They are left out now, because they were wrong: the 6 pairs that could be checked were all one off, and of the 8 turns of PHerc0139 with a point of more than one piece on the traces, 5 have pieces on different traced wraps. The surface scores of results 1 and 3 already count these pieces as they are.
- **Effect on the spiral fit.** In the pre-registered CPU comparison on Scroll 1 z 8704 to 9088, adding the constraints raised unspliced segment agreement on common coverage from 57.62% to 63.25%, and from 51.34% to 57.11% on common points over 3 voxels from verified patches. Relative steps rose from 69.71% to 75.00% (208 steps). Same-wrap steps fell from 93.86% to 91.56% (391 steps), and each fit's segment coverage fell from 97.29% to 96.10%. The spliced comparison showed the same pattern. One seed, 6,000 steps per arm. The unspliced score reproduced byte for byte. [Protocol, full scores and related comparisons](docs/spiral_fit.md#4-pre-registered-cpu-fit-comparison).

### 3. Scroll 1 against the published surfaces of turncount and sheetwalk

turncount and sheetwalk both published surfaces of the whole of Scroll 1. The rule is that of result 1, applied to the points of the hand-made segments on clear papyrus, with one offset per segment. *Covered* is the share of those points with a surface within 3 voxels.

| height | program | covered | right, of covered | at most one off | right, of all points | pairs: same wrap, 300 to 1000 | next wrap | two or three wraps |
|---|---|---|---|---|---|---|---|---|
| z 15232 (unseen) | foliation 0.5.0 | 79.0% | 95.1% | 99.8% | 75.1% | 98.1% | 97.6% | 93.9% |
| z 15232 (unseen) | sheetwalk 1.1.0 | 79.6% | **97.9%** | 99.9% | **77.9%** | 99.0% | 98.7% | 99.1% |
| z 15232 (unseen) | turncount | 73.0% | 94.3% | 99.9% | 68.8% | 99.1% | 99.0% | 98.9% |
| z 13824 (unseen) | foliation 0.5.0 | 77.8% | 93.6% | 99.8% | 72.8% | 97.6% | 96.3% | 93.5% |
| z 13824 (unseen) | sheetwalk 1.1.0 | 77.3% | **96.5%** | 100.0% | **74.6%** | 98.1% | 97.7% | 96.3% |
| z 13824 (unseen) | turncount | 71.9% | 93.9% | 100.0% | 67.5% | 97.8% | 97.6% | 96.2% |
| z 9984 (development) | foliation 0.5.0 | 73.2% | **90.3%** | 99.2% | 66.1% | 95.0% | 97.4% | 93.4% |
| z 9984 (development) | sheetwalk 1.1.0 | 74.4% | 89.4% | 99.7% | **66.5%** | 94.2% | 97.3% | 92.9% |
| z 9984 (development) | turncount | 59.7% | 72.4% | 97.7% | 43.2% | 69.2% | 97.6% | 87.0% |
| z 8320 (development) | foliation 0.5.0 | 80.6% | **97.4%** | 99.6% | **78.5%** | 97.9% | 99.4% | 99.0% |
| z 8320 (development) | sheetwalk 1.1.0 | 80.8% | 96.3% | 99.6% | 77.8% | 98.5% | 98.9% | 98.5% |
| z 8320 (development) | turncount | 72.4% | 88.4% | 99.6% | 64.0% | 97.8% | 98.2% | 97.2% |

- **At both heights never used for foliation's settings, sheetwalk's surfaces are better than foliation's.** sheetwalk has 2.8 to 2.9 points more of the covered points right, and 1.8 to 2.8 points more of all points. foliation is weakest on pairs two or three wraps apart.
- At the development heights foliation is about 1 point ahead on the covered points and level on all points. Its settings were chosen there, so those rows favour it.
- turncount covers less than the other two at every height, and at z 9984 it is clearly behind. At the unseen heights its pairs are as good as sheetwalk's.
- I do not know whether sheetwalk or turncount used these references for their own development. Both were scored from their published files without changes.

![Cross-section of Scroll 1 at z 14208 with the points of three programs](docs/section_p4_13824.png)

*Scroll 1, slice z 14208 ± 128, the middle of the unseen region of result 2. Points of the hand-made segments on clear papyrus, on each program's surfaces, one offset per segment. Grey: right turn number; orange: one off; red: more; pale: no surface within 3 voxels. The percentages are for this slab only.*

### 4. What the second surface prediction adds: nothing measurable

0.5.0 can add a second prediction (`--second`, here the published 2.4 µm recto prediction at level 2) where the first one has nothing within 8 voxels. Same code, same settings, switched on and off, three slabs at each height:

| hand-made segments, exact / at most one off | on | off |
|---|---|---|
| z 13824 (unseen) | 88.60 / 99.26 | 88.70 / 99.29 |
| z 9984 | 77.77 / 96.04 | 78.03 / 96.13 |
| z 8320 | 92.02 / 98.69 | 92.12 / 98.71 |
| on clear papyrus, exact (z 13824 / 9984 / 8320) | 92.6 / 89.1 / 96.6 | 92.6 / 89.0 / 96.6 |
| run time at z 13824 | 50 min | 22 min |

The differences are 0.1 to 0.3 points, mostly in favour of leaving it off. The option stays, off by default. Method test G (below) found the same on the first slab: 89.17% on clear papyrus at z 9984 with the first prediction alone, against 89.06% with both.

### 5. More images

![Turns of PHerc0139 unrolled](docs/turns.jpg)

*PHerc0139, z 3072 to 7936 (0.3.0): turns 25 to 60, one after another, rendered from the CT. The strip is 2.56 m long and 46 mm tall and was written without any manual step. The U-shaped tear that comes back turn after turn from 42 to 56 is one tear through neighbouring wraps.*

![Ten turns of Scroll 1 with the published ink prediction](docs/paris4_ink.jpg)

*Scroll 1, z 8320 to 9088 (0.4.0): turns 28 to 37 as `foliation-scroll` wrote them. Grey is the scan; black is the scroll team's published 3D ink prediction (`ink3d-20260428123845-v3-78k-fullsup`), strongest value within 8 voxels of the surface. The ink detection is theirs, and the figure proposes no reading and claims no new text.*

### 6. Confidence and the smaller pieces of a turn (chosen at the development heights, tested once at z 15232)

**Smaller pieces.** Each turn is written as its largest piece (`wNNN_0`) and sometimes smaller ones. The largest pieces hold 73.9% and 76.2% of the area at z 8320 and 9984. Re-scored with the largest piece of each turn alone, right of covered points goes from 97.38% to 97.45% (z 8320) and from 90.31% to 90.49% (z 9984), but right of all points falls from 78.53% to 77.47% and from 66.10% to 65.71%. The points on smaller pieces are right at 92.5% and 68.1%, against 97.4% and 90.5% on the largest pieces (`bench/pieces.py`). Dropping them would lose more right points than wrong ones, so they stay, marked `unverified` in `turns.json`. No rule that drops or renumbers them was found that helps both heights.

**Confidence.** `foliation-confidence` turns the exact slip margin of method A into a number for every piece and every vertex without changing any wrap number. It solves the region again, checks that the labels are identical to the written ones, and runs one minimum cut per piece and per part of a piece (the patches of a piece on one sheet, at least 150 ridge points). It writes `confidence.tif` per piece, `confidence` and `margin` per piece in `turns.json`, and point weights in `relative_windings.json`. At the two development heights it took 52 minutes and 2 hours, at a peak of 5.4 and 6.4 GB.

| test against the hand-made segments | z 8320 | z 9984 | z 15232 (unseen, once) |
|---|---|---|---|
| raw margin, area under the curve per vertex / per piece | 0.485 / 0.482 | 0.464 / 0.421 | not scored |
| margin per ridge point (density), per vertex / per piece | **0.732 / 0.729** | **0.666 / 0.684** | **0.859 / 0.861** |
| points right in the lowest tenth by density / all points | 92.7% / 97.4% | 79.0% / 90.3% | 78.1% / 95.1% |

The raw margin did not tell right points from wrong ones at either height. It grows with the size of a piece, and the large pieces are not the more accurate ones. Dividing by size was first seen at z 9984 (0.72 per piece by area). It was then written down as the one candidate, with the rule that it is kept only if it beats 0.5 at both heights, before z 8320 was run. It passed, so the density is the published confidence. It is a proved margin of the energy, not a probability of being right, and it is not monotone: its clearest use is to flag the weakest tenth. Earlier, method A found that the margin separates right from wrong neighbouring pairs better than five disturbed solves (below). That holds for pairs; for whole pieces and vertices only the density does. After the downloads were given the density, a test at z 15232 was written down first and then run once. That height was never used to choose anything. The density held there, with an area under the curve of 0.859 per vertex and 0.861 per piece. The z 13824 rebuild stopped before the pre-registered confidence score. The first slab had 6,958,636 patches, compared with 6,958,585 in the archived extraction that passed the published label check. The original label arrays are unavailable here, so label identity could not be established. Re-exporting the published surfaces reproduced all 4,377 collections, 41,683 points and their wrap numbers exactly. PHerc0139 is not tested, because `bench/pieces.py` reads only the Scroll 1 references. At z 15232 the smaller pieces were right more often than the largest (97.6% against 95.1% of their points), the opposite of the development heights. They stay marked unverified, as the rule was set at the development heights.

### 7. Where sheetwalk is right and foliation wrong (development heights only)

sheetwalk is ahead of foliation at both unseen heights of Scroll 1 (result 3). To look for the reason without touching those heights, the two programs were compared point by point at z 8320 and z 9984 ([dev/log_projD.md](dev/log_projD.md), scripts in `dev/projD/`, figures in `dev/figs_projD/`).

- **At the development heights sheetwalk is not ahead.** foliation gets 97.38% and 90.31% of covered points right, sheetwalk 96.29% and 89.41%. Its lead at the unseen heights is not reproduced where settings may be chosen, so this map may not show what decides those heights.
- Clear-papyrus points where foliation is wrong and sheetwalk right: 2,218 (z 8320) and 3,510 (z 9984). The reverse: 2,035 and 4,123. Both wrong: 5,446 and 10,943, and 74% and 94% of those get the same number from both programs. Either the input misleads both in the same way there or the reference is wrong; this was not decided.
- foliation's own errors are rarely whole pieces. They are slips of one turn over part of a large piece, close to cells bridged with support below 0.5. sheetwalk's error rate at the same places is about as high. On pairs two or three wraps apart, foliation alone is wrong at 55 of 11,359 and 204 of 8,416 pairs; 44 and 137 of those have an end within 40 voxels of a bridged cell.
- [jury](https://github.com/RaduGoga/jury) finds that the published counts of Scroll 1 fail in different places. Here, between foliation and sheetwalk on the hand-made segments, the larger share of the errors is shared. These are different references and different programs, so the two findings do not contradict each other. jury's published corrections for sheetwalk did not raise sheetwalk's score on these segments (96.23% against 96.29%, 88.45% against 89.41%). That check used a re-implementation of jury's code, not jury's code itself, so it is no verdict on jury.
- **One fix tried and rejected:** drop the written cells whose turn number does not rise along the ray from the axis. Right of covered: 97.38% to 97.49% at z 8320, but 90.31% to 90.07% at z 9984. Covered: 80.65% to 78.56% and 73.19% to 64.49%. It does not help both heights, so it is not used. The z 9984 run was repeated by the lead with the same result. A one-turn slip over part of a piece agrees with its neighbours along the ray, so ray order cannot see it.

## Earlier tests (versions 0.2 to 0.4)

These were run with earlier versions and are kept because nothing in them has been replaced.

### PHerc0139 trace numbers, by height

With 0.3.0, test 1 above: 90.4% of 8.3 million traced points exact and 99.2% at most one off, with one offset per group of wraps for the whole height. 16 of the 19 slabs were never looked at before the settings were frozen; they score the same as all 19. By height (256 slices each, bottom to top): 76, 80, 84, 92, 93, 94, 95, 95, 95, 96, 95, 94, 94, 92, 86, 90, 89, 90, 82%. The same relations solved by least squares and rounding give 44.8%, and following the strongest contacts gives 13.9% (simple implementations of mine, not anyone's tool). 50.9 million patches, 2.4 million groups, 14.9 million relations. Version 0.5.0 gives 90.43% and 99.13%, the same by slab.

### Windows of 512³ voxels against ScrollFiesta

The scroll team's traces say which pieces belong together. The comparison is the untangler (`sheet_decouple`) of [ScrollFiesta](https://github.com/Hob3rMallow/scrollfiesta_public) at commit `2eff022`, unmodified, on the same prediction. No setting was chosen on these 11 windows.

| window | F1 ScrollFiesta | F1 foliation | wrongly joined ScrollFiesta | wrongly joined foliation | intact sheet ScrollFiesta | intact sheet foliation |
|---|---|---|---|---|---|---|
| PHerc0139_3 | 0.903 | **0.946** | 39% | **31%** | 90k | **113k** |
| PHerc0139_4 | 0.960 | **0.962** | 22% | **14%** | 186k | **192k** |
| PHerc0139_5 | 0.945 | **0.971** | 30% | 30% | **103k** | 97k |
| PHerc0139_6 | 0.706 | **0.937** | 35% | **22%** | 162k | **189k** |
| PHerc0814_3 | 0.901 | **0.927** | **11%** | 14% | 249k | **252k** |
| PHerc0814_4 | 0.806 | **0.867** | 26% | **10%** | 178k | **249k** |
| PHerc0814_5 | 0.923 | **0.929** | 8% | **7%** | 267k | **271k** |
| PHerc0814_6 | **0.895** | 0.877 | 20% | **3%** | 120k | **136k** |
| PHerc0500P2_3 | 0.948 | **0.969** | 27% | **24%** | 120k | **129k** |
| PHerc0500P2_4 | 0.865 | **0.986** | 24% | **18%** | 114k | **150k** |
| PHerc1447_4 | 0.971 | **0.993** | 0% | 0% | 304k | **317k** |
| **mean** | 0.893 | **0.942** | 22.0% | **15.7%** | 172k | **190k** |

*F1*: over pairs of traced points, is "same sheet or not" answered correctly? *Wrongly joined*: share of the traced area lying in a component that joins two sheets which the traces show stacked on each other. *Intact sheet*: expected area (voxel²) of correct, unmerged sheet around a random traced point. ScrollFiesta is scored on its voxels, foliation on its final mesh.

![PHerc0139](docs/compare_PHerc0139_3.jpg)

<details><summary>PHerc0814, PHerc0500P2, PHerc1447 and flattened sheets</summary>

![PHerc0814](docs/compare_PHerc0814_3.jpg)
![PHerc0500P2](docs/compare_PHerc0500P2_3.jpg)
![PHerc1447](docs/compare_PHerc1447_4.jpg)
![Flattened sheets of four scrolls](docs/flattened.jpg)

</details>

### Do the outer surfaces of Scroll 1 lie on papyrus? (0.3.0, z 8320)

Ink sits in one thin layer of each sheet, so a surface that stays in that layer meets most ink at its own depth, and one that cuts across sheets meets the same amount at every depth. The ink is the team's published 3D prediction, used for both surfaces.

| ink contrast over depth, at places where both surfaces exist | wraps 30-44 (control) | 60-74 | 75-89 | 90-104 | 105-119 |
|---|---|---|---|---|---|
| foliation | 0.54 | **0.19** | **0.31** | **0.33** | **0.36** |
| team's fit | 0.48 | 0.08 | 0.04 | 0.08 | 0.07 |

Contrast is (max - min) / mean over ±115 µm. The 95% interval of the difference is above zero in every column, and the team's second ink model gives the same picture. Measures, bands and the rule for success were written down before any ink beyond wrap 60 was measured. No legible letters appeared in the outer wraps, on either surface. The result is about position, not about text or wrap numbers.

### Fibres as extra evidence (0.4.0)

`--fibres` adds the team's published fibre predictions to the solve: each horizontal fibre is cut into pieces that become nodes. On the 0.4.0 held-out height (z 9984) they raised 57.2% to 61.0% exact and 78.2% to 87.9% within one. At z 8320 the rise was 78.8% to 92.1%. On PHerc0139 they connect almost everything into one sheet (99.8% of the traced points in the largest sheet), but do not make the numbers more accurate (90.4% without, 89.9% with). The method test G found that without fibres the first slab of z 9984 drops from 89.1% to 81.8% and z 8320 from 93.7% to 77.6%. The fibre model comes from the scroll team, and I cannot rule out that it was trained on traces from the same scrolls.

## How it works

1. **Patches.** Ridges of the smoothed prediction give sub-voxel surface points with normals. Points that touch inside an 8-voxel cell form a patch.
2. **Sides** (changed in 0.5.0). Every patch needs to know which side faces outward. Where the normal points clearly towards or away from the axis (|cos| > 0.5), the axis decides. Elsewhere the side is passed on from neighbouring patches, with the axis as a weaker prior.
3. **Relations.** Touching coplanar patches want the *same* number. Patches facing each other along the normal want numbers *at least one apart*. Patches on two sides of a hole whose tangent planes agree want the same number, more weakly. Fibre pieces add relations along each fibre.
4. **Layer numbers.** The sum of these wishes is a convex function of integer differences (L♮-convex). For such functions, a labelling that no "shift one subset by one" step can improve is a global optimum, and the best such step is a minimum cut. The solver goes from coarse blocks to fine, carries the flow of each cut over to the next, and stops when a cut finds no improvement. That failed cut is the certificate.
5. **Debris.** A second solve counts the relations of small fragments in proportion to their size, so a flake between two wraps cannot break a large sheet.
6. **Sheets.** The numbers are extended to a smooth field and each sheet is an integer level set of it. Over a hole, the wraps on both sides pin the field, so the missing piece appears at the depth they imply.
7. **Flattening.** As-rigid-as-possible, started from the scroll's z direction so that long strips stay straight.

With the axis given, the numbers become winding numbers: following a sheet once around raises its number by one. The direction of winding is found from the inner wraps; if they do not settle it, the program asks for `--hand`.

**Tall regions.** Patches, relations and surfaces are computed in slabs of 256 slices and kept on disk; only the grouped relations of all slabs are in memory for the one joint solve. There are no per-slab results to stitch.

## Installation

Clone `SpiraFolia` and install the `foliation` package from the repository root. Use `foliation` for Python imports and the `foliation` commands listed under [Use](#use) in your terminal.

Use Python 3.10 or later. These commands create an isolated environment on Linux or macOS. On Windows, activate it with `.venv\Scripts\Activate.ps1` in PowerShell.

```bash
git clone https://github.com/saksham-loonker/SpiraFolia.git
cd SpiraFolia
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m pip check
foliation --help
```

## Use

| Command | Purpose |
| --- | --- |
| `foliation` | Extract sheets from a small region without a scroll axis. |
| `foliation-scroll` | Process a larger region in slabs and resume from a work directory. |
| `foliation-render` | Sample a CT volume along a reconstructed surface. |
| `foliation-pcl` | Export winding constraints for spiral fitting. |

Run the examples from the repository root. Coordinates and sizes follow z, y, x order. Use a separate work directory for each dataset and set of parameters.

A tall piece of a scroll, one surface per turn (the run of test 1). It keeps about 1 GB per slab in `work` and continues there if interrupted:

```bash
foliation-scroll https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr --origin 3072 2048 1280 --size 4864 2816 3712 --umbilicus bench/PHerc0139_axis_9um.json --work work --out turns
```

`turns/wNNN_R` is piece R of turn N, largest first. `turns/turns.json` lists area, height range, bridged share and flattening distortion. Numbers count from the innermost turn of the region, not from the scroll's own first wrap.

Scroll 1 at the unseen height of result 2, with fibres. The axis is `umbilicus.json` from the public folder of the Scroll 1 references:

```bash
foliation-scroll https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/surfaces/20260411134726-surface-20260413222639-surface-m7-L2-th0.2.zarr --origin 13824 1600 1664 --size 768 5568 5504 --umbilicus umbilicus.json --work work13824 --out turns13824 --fibres https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/fibers/20260411134726-fibers-20260915212757-L1/PHercParis4-20260411134726-las-sd1-7ff0ce6c.lasagna.json
```

`--second URL --second-level 2` adds a second prediction where the first has nothing (result 4: no measurable gain). For fibres from another scan, `--fibres-to` takes a 3 × 4 matrix (z y x) from fibre voxels to voxels of the surface prediction. For PHerc0139, add this to the command of test 1:

```bash
--fibres https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/fibers/20260102150214-fibers-20260915212757-L1/PHerc0139-20260102150214-las-sd1-59ad8624.lasagna.json --fibres-to 2.05708 -0.0118754 0.0232907 624.036 -0.0113721 -2.0544 0.0788071 6689.24 0.0223259 -0.0777231 -2.05523 6677.5
```

A small region without an axis:

```bash
foliation https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr --origin 4864 3840 1792 --size 512 512 512 --out out
```

Render a surface from the CT (the image at the top of this page):

```bash
foliation-render turns13824/w094_0 https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/volumes/20260411134726-2.400um-0.2m-78keV-masked.zarr turn94.png --level 2
```

Constraints for the team's spiral fit from the written surfaces (see Real use); `--hand -1` for PHerc0139:

```bash
foliation-pcl turns13824 pcl13824 --umbilicus umbilicus.json --hand 1
```

`pcl13824/relative_windings.json` goes to the fit's ingest like the team's hand-made file: `vc_object_ingest --db store.vcobj --author NAME --derive-uuids NAMESPACE --volume-uuid VOLUME --scale-factor 1 --surface turns13824 --point-collections pcl13824/relative_windings.json`.

Every tifxyz folder also holds `support.tif`: high where the prediction supports the surface, 0 where it was bridged. Useful options: `--fill` (largest hole to close), `--step` (grid spacing), `--min-area`, `--workers`, `--points` (VC3D point collections as part of the solve), `--fibres`, `--second`, `--hand`. The axis file in `bench/` is the published umbilicus of PHerc0139 (`20260102150214-umbilicus-20260826112529.json`), moved to the 9 µm scan with the published transform.

```python
from foliation import io, pipeline, mesh

v = io.Volume('prediction.zarr')
sheets = pipeline.sheets(v.read, v.shape)
grid, support, distortion = mesh.surface(sheets, 0)
```

**Speed** on 4 CPU cores. Scroll 1, one region of 768 slices of the whole cross-section: about 21 minutes to extract the patches, 22 to 43 minutes from patches to certified numbers with fibres (z 13824 and z 9984, peak 6.9 and 9.3 GB), and 34 minutes to write all 337 surface pieces of 148 turns at z 13824 (peak 12.4 GB). PHerc0139, 19 slabs: about 2.5 hours from prediction to written turns with 0.3.0, peak about 4 GB without fibres. With 0.5.0, 24 minutes from extracted patches to certified numbers, and 68 minutes to recompute the relations and write all 450 pieces, peak 7.7 GB.

## Limits

- **Not the best on every scroll.** On Scroll 1, sheetwalk's published surfaces are better than foliation's at both unseen heights (result 3). On PHerc0139, pherc139-unrolled's are slightly ahead (result 1); foliation's are ahead of sheetwalk's and turncount's there.
- **Accuracy depends on the region.** On Scroll 1, between 78% (z 9984) and 92% (z 8320) of the points of the hand-made segments get exactly the right number.
- **Numbers can slip in damaged stretches**, and everything beyond a slip is off by one. At most one off is 96 to 99.3% on Scroll 1 and 99.2% on PHerc0139.
- **Holes.** Bridged parts are interpolation; `support.tif` marks them. In 512³ windows, 54% of 5,244 sampled places where a traced sheet crosses a hole in the prediction were bridged by the right sheet within 3 voxels.
- The whole-scroll PHerc0139 solve is unfinished. The tallest released region spans 46 mm of the scan's 196 mm height. The released 19-slab pipeline peaked at 7.7 GB, including work outside the joint solve. The archived Project A log gives the solver-only growth across three sizes and extrapolates memory and disk to the approximately 82-slab whole scroll; those are archived growth figures and extrapolations, distinct from independently measured runs. Independently measured compact peak resident memory was 2.88 GB at z 8320 and 3.05 GB at z 9984, below the frozen 3.96 GB and 4.61 GB at the same heights; those measured figures were never used to choose any setting. The compact solver remains unmerged: its label-identity checks were not independently verified before the freeze (the PHerc0139 19-slab extraction stopped at slab 11 of 19), so no numbering changed and version 0.5.0 stands. Do not claim the whole-scroll PHerc0139 solve finished. [Archived memory log](https://github.com/saksham-loonker/SpiraFolia/blob/projA/dev/log_projA.md).
- It can only connect what the prediction shows; it does not look at the CT itself.
- **Smaller pieces of a turn are unverified.** On the hand-made segments at z 8320 and 9984 they are right at 92.5% and 68.1% of their points, against 97.4% and 90.5% for the largest piece of each turn; `turns.json` marks them `unverified`.
- **The confidence (`foliation-confidence`) is a proved margin of the energy, not a probability of being right.** The raw margin did not tell right points from wrong ones at the development heights; its density per ridge point does: area under the curve 0.67 to 0.73 at the development heights and 0.86 at z 15232, a height never used to choose anything (result 6).

## Reproduce

```bash
python -m pip install -e '.[test]'
python -m pytest -q
```

Scores of the solve, test 1 and Scroll 1 (references are downloaded into `data`):

```bash
python bench/bench.py traces data && python bench/winding.py PHerc0139 data work
```

```bash
python bench/winding.py PHercParis4 data work13824 && python bench/papyrus.py data work13824
```

Written surfaces of any of the three programs, as in results 1 and 3 (`NAME=TOOL:FOLDER[@MATRIX]`, TOOL is `foliation`, `turncount` or `sheetwalk`, MATRIX a 3 × 4 JSON matrix for surfaces on another scan):

```bash
python bench/surfaces.py PHercParis4 data work13824 foliation=foliation:turns13824 sheetwalk=sheetwalk:SHEETWALK_FOLDER turncount=turncount:TURNCOUNT_FOLDER --json scores.json
```

Constraints for the spiral fit against the hand-made segments, and the check with the team's own tools (Real use):

```bash
python bench/pcl.py PHercParis4 data work13824 pcl13824 --json pcl_scores.json
```

```bash
bash dev/realuse.sh turns13824 pcl13824 PHercParis4-surface-prediction villa_work
```

The 512³ windows:

```bash
python bench/bench.py traces data && python bench/bench.py window data PHerc0139_3 && python bench/bench.py run data PHerc0139_3
```

`bench/windows.json` lists all windows, `bench/results.csv` every window score. `bench/scores_0.5/` holds the score files of results 1 to 4 and of the spiral-fit constraints (`pcl_*.json`).

## Related work, and what is new here

Most of what foliation does is **not** new. Integer wrap numbers from exact minimum cuts, one tifxyz per wrap, constraints for the spiral fit and outputs that load in the team's tools have all been published by others, several before foliation and several more broadly. The table credits each project with its real overlap. It was read on 27 December 2026, after 0.5.0 was frozen (only lattice-unroll, turncount, sheetwalk and windvote had been read before, after most of foliation was written; none of their code was copied). Numbers in the last column are the authors' own, with the file and line where they state them; none was re-measured here except where said. Commit dates are from each repository's `git log`.

| project (first commit) | what it does | overlap with foliation | their headline, as stated |
|---|---|---|---|
| [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) (Matt Watts, 2026-11-11) | each published spiral track is one integer; crossing, near-miss and order votes; a convex cost solved exactly by repeated minimum cuts; one tifxyz per winding | exact minimum-cut numbering and per-winding tifxyz, before foliation; works on bands from tracks, not on the prediction | PHerc0343 held out: one surface on 65 / 71 of about 101 sheets at z 9700 / 10800, against 51 / 56 for the published chain (README.md:49) |
| [HerculeX](https://github.com/adambetka2/HerculeX) (adambetka2, 2026-11-16) | "m7" mode: 8-voxel surfels grouped into patches, ray votes, minimum cuts in 768-slice slabs, stitched; "level" mode: a weighted L1 problem solved by network simplex, which "finds the exact optimum and certifies it" (README.md:79) | 8-voxel surface elements, a certified exact optimum (level mode), tifxyz pieces, ink; it stitches slabs, foliation solves them as one problem | 69,290 cm² over eight scrolls (README.md:99); it says nothing yet measures whether each piece is on the right wrap (README.md:103) |
| [turncount](https://github.com/YKZidan/turncount) (YKZidan, 2026-12-25) | the same kind of surface prediction cut into 20-voxel cells glued into pieces; sheet links and steps weighed with the winding density; minimum cuts in windows, then joined; five disturbed re-solves mark sure pairs | closest in input and output: per-turn surfaces, spiral-fit constraints that load in `vc_object_ingest`, a confidence; it stops its cuts when a round gains less than 0.3% (docs/method.md:58), so it does not certify the optimum | spiral fit on slices 15200 to 15600 of Scroll 1 on a CPU, 2,000 steps: neighbouring turns 92.5 / 90.8% with its lines against 85.5 / 82.7% plain (README.md:24, 27); scored here in results 1 and 3 |
| [sheetwalk](https://github.com/musicowololo-source/sheetwalk) (musicowololo-source, 2026-12-23) | rays along the normals with the winding density as a second opinion on every gap, minimum cuts in slabs then all at once, four re-solves with random weights as confidence, surfaces of 21 scrolls, ink | per-winding surfaces with per-point confidence, spiral-fit files and a reduced CPU fit, the team's tools; better than foliation on Scroll 1 (result 3) | Scroll 1: 93.5% of 3,317 hand-counted pairs (README.md:22); states that the published fit had the starred marks among its inputs (README.md:283-284) |
| [windvote](https://github.com/Polymindefinitivo/windvote) (Polymindefinitivo, 2026-12-26) | the phase of the lasagna cos map gives the fraction of a turn; patches and fibre tracks vote for integer differences; the whole scroll is one exact minimum-cut problem, then smoothed | exact whole-scroll solve (foliation has not solved a whole scroll, see Limits), fibres as evidence, normals signed from the axis (close to 0.5.0's side rule), spiral-fit constraints, ink | Scroll 1 hand-placed pairs: 97.4% same count against 94.2% for the generation 19 spiral on 5,960 pairs (REPORT.md:218-224), the same kind of comparison as result 2; the whole of PHerc0332 at 77 µm (1,050 slices) in 77 min on two CPU cores and 8 GB (REPORT.md:267-277) |
| [pherc139-unrolled](https://github.com/AndreasHad04/pherc139-unrolled) (VOLUTA, AndreasHad04, 2026-12-23) | the team's winding model on the whole PHerc0139 scan, one global solve over 64.7 million points, 118 flattened turns over 17.9 cm with ink and doubt marks; the solver code is announced for January (README.md:52-53) | per-turn surfaces of PHerc0139 over its whole height, against foliation's 46 mm; one joint solve | 15% of the papyrus on none of the turns, "a first automatic pass" (README.md:3); scored here on result 1's benchmark: 91.9% of covered points right and 77.6% covered, against 91.5% and 74.8% for foliation |
| [spiral-fit-repair](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair) (TAUIL-Abd-Elilah, 2026-12-24) | repairs a spiral-fit checkpoint: lost windings found, one numbering from crossings, tracks and fibres, flat segments per winding | per-winding surfaces of whole scrolls, constraints for the fit | PHerc0139, lines across 17 windings: 95.5% right against 4.6% for the fit and 92.5% for sheetwalk (README.md:61) |
| [vesuvius-wraps](https://github.com/axquiles/vesuvius-wraps) (axquiles, 2026-12-25) | 32-voxel cell patches, relations from touching and normal rays, outward side from depth and bend rather than the axis, least absolute violations, rounded and polished | wrap numbers, per-wrap tifxyz, spiral-fit inputs tested in the fit | as the only spacing input of a 10,000-step fit: 69.3% against 49.9% for the team's `winding_inference` (README.md:111-112) |
| [jury](https://github.com/RaduGoga/jury) (RaduGoga, 2026-12-26) | fuses four published counts of Scroll 1 (sheetwalk, turncount, VOLUTA, scrollturns) into one integer field with fewest violations, with a lower bound | per-turn surfaces; agreement of independent counts as evidence; foliation is not one of its four | held-out slabs, counted rows 87.9% against 85.3% for the best single count (README.md:25) |
| [onesheet](https://github.com/praysimanjuntak/onesheet) (praysimanjuntak, 2026-12-15) | patches grown from surface tracks, counted with lattice-unroll, linked, patches on two sheets dropped, as inputs of a fit without checked patches | automatic inputs for the fit | Scroll 1 human points on the right sheet 65.7 / 79.7 / 78.0% against 55.5 / 73.9 / 74.8% with checked patches (README.md:42-45) |
| [windcon](https://github.com/praysimanjuntak/windcon) (praysimanjuntak, 2026-10-29) | automatic same-winding paths and relative-winding pairs for `fit_spiral.py`, many A/B fits | relative-winding constraints, tested in the fit; reports that its paths hurt when surface tracks are on | PHerc0332 whole-scroll fit without annotation 57.0% within a quarter winding, equal to the annotated fit (experiments/annotation_free/README.md:36-38) |
| [curlwind](https://github.com/Lishishui/curlwind) (Lishishui, 2026-12-25) | a loop-closure ray generator for the fit's `winding_inference` store | inputs for the fit, loads in `vc_object_store` | 30,000-step fit without patches on a Scroll 1 slab: the dense density baseline beats the team's neural store and curlwind on mean error, 0.837 against 1.322 and 1.541 (README.md:38-41, 53) |
| [winding-ruler](https://github.com/pscamillo/winding-ruler) (pscamillo, 2026-07-18) | measures what winding evidence does to the fit | a warning for result "Real use": automatic constraints can make the fit worse | human annotations add 3 to 5 points where patches thin out; three automatic generators all made the fit worse (README.md:12-17) |
| [scrollread](https://github.com/phantom755/scrollread) (phantom755, 2026-12-25) | two ink detectors on 21 planes along the normals of other programs' windings, mostly sheetwalk's | no numbering of its own; the ink step foliation leaves out | Scroll 1 labelled segments: average precision 0.935 on sheetwalk's windings against 0.949 on hand-made surfaces, with labels the detectors were trained on (README.md:94, 108-111) |

Others that number or separate wraps, not read in detail: [scrollturns](https://github.com/NikhilGogu/scrollturns), [layercount](https://github.com/arandomhooman/layercount), [HoloLock](https://github.com/HassamGani/hololock), [herculex](https://github.com/tomfrengi1/herculex) (tomfrengi1), [scrolls](https://github.com/tf-kelly/scrolls), [sheetlock](https://github.com/Lishishui/sheetlock), [winding-phase](https://github.com/millerandmuller/winding-phase), [vesuvius-scrolling](https://github.com/Jashann/vesuvius-scrolling), [ink-same-winding](https://github.com/kimdooo-a/ink-same-winding), [sheetvote](https://github.com/samvsnvsn/sheetvote), [winding-field](https://github.com/LimeGS/winding-field), [HercUnwrap](https://github.com/jimmylomro/hercUNet) and [cohomowind](https://github.com/ybkim95/cohomowind). The scroll team solves global windings on fibres ([fibre unwrapping in villa](https://github.com/ScrollPrize/villa/pull/3097)), and Chris Scheirer's ordering field cuts merged pieces of the prediction. [ScrollFiesta](https://github.com/Hob3rMallow/scrollfiesta_public) was the starting point of this project. The repeated sheet at w045 / w046 of PHerc0139 (left out of the reference here) was reported first in [villa #1547](https://github.com/ScrollPrize/villa/issues/1547), [#3060](https://github.com/ScrollPrize/villa/issues/3060) and [#3076](https://github.com/ScrollPrize/villa/issues/3076), as pherc139-unrolled and vesuvius-wraps credit.

**What is not new.** The certificate (a failed minimum cut at the optimum) is standard for this class of problem: lattice-unroll, windvote, sheetwalk and HerculeX's level mode solve exactly, and HerculeX also certifies. One joint solve per region: windvote, sheetwalk and pherc139-unrolled do it too, windvote for a whole scroll. Signing normals from the axis: windvote, turncount and HerculeX. Per-turn tifxyz, spiral-fit constraints, loading in the team's tools and a confidence per point or pair: turncount, sheetwalk and others above. A comparison with the generation 19 fit on hand-placed points: windvote and sheetwalk report one too.

**What the evidence here supports, and no more.**

- **On PHerc0139, foliation's written surfaces are second of four** scored under one rule and one reference (result 1): pherc139-unrolled, scored after the freeze, is ahead by 0.4 points of covered points right and 2.9 points of all points right; sheetwalk and turncount are behind. foliation's set is 46 mm of the scroll's 196 mm; pherc139-unrolled, turncount, spiral-fit-repair and sheetwalk publish far taller sets. spiral-fit-repair's and jury's PHerc0139 surfaces were not scored here.
- **On Scroll 1, with no human input, it is ahead of the team's fit on hand-placed points** at all four heights (result 2), although the fit's published notes list those point files among its inputs and foliation uses none of them. Against the published surfaces of the other programs it is behind sheetwalk at both unseen heights (result 3).
- **Not found in what was read:** every 8-voxel patch of the prediction as an unknown of one exact solve (50 million patches in 2.4 million groups for 46 mm of PHerc0139; HerculeX groups its 8-voxel surfels into patches before solving, turncount uses 20-voxel cells, vesuvius-wraps 32-voxel cells); the size-aware second solve that weakens the stacking of small sheets; fibre pieces as integer nodes of the same problem (windvote lets fibres vote between patches); and **the exact slip margin as a confidence**: one minimum cut in the residual graph gives the least extra energy of moving a piece, or part of one, by one wrap, proved from L♮-convexity and checked by brute force (`foliation/margin.py`, `tests/test_margin.py`). The others' confidences come from disturbed re-solves.

## Methods tried for this version, and dropped

After the first unseen test, eight further methods were tried, each on its own branch, with the same baseline and the same unchanged benchmarks. They were tried at the development heights z 8320 and 9984 only, with no access to unseen-height scores, on one slab first. The bar was +0.5 points exact on clear papyrus at z 9984 with no loss at z 8320. None passed, so 0.5.0 contains none of them. Seven were built and measured by separate agents (A to G); I re-ran the shared baseline myself and got the same numbers (89.06% / 97.93% at z 9984).

| | method | exact on clear papyrus, first slab, z 9984 / z 8320 (baseline 89.06 / 93.68) | what was learned |
|---|---|---|---|
| A | Slip margin: the exact cost of changing the wrap difference of two places, by one minimum cut in the residual graph of the final solve (proof and brute-force test on the branch) | 89.06 / 93.68 (changes no number) | Separates right from wrong pairs better than five disturbed solves: area under the curve 0.79 / 0.83 against 0.68 / 0.67. It keeps 26% / 89% of pairs at 99% right, where the disturbed solves keep none. It costs 1.8 s of one core per pair. Branch `method-A`. |
| B | Weakest seams between large sheets, checked against the winding density | 89.06 / 93.68 | Weak seams exist, but the density agrees with the solve at 88 of 101 of them, and where it does not it is too noisy (agreement at most 0.58). |
| C | Recto prediction at level 1 (4.8 µm) | not built | Level 1 splits what level 2 shows as one band at only 0.1 to 1.1% of places. |
| D | Bridges walked across gaps along the lasagna normals | 89.08 / 93.68; heavier: 83.72 / 83.65 | The walked bridges are 94 to 98% right, but the solve already agrees with 97% of them. |
| E | Detached layers (strips between two wraps get their own number) | 90.13 / 93.68 on one slab; 89.05 = baseline on three slabs | The one-slab gain was one segment, within the 3-point spread of the scoring draw, and vanished with three slabs. A looser rule lost 5 and 11 points. |
| F | Side of a patch from a coarse field of the lasagna normals | 89.06 / 93.68 | The 0.5.0 side rule leaves only 11 of 31,438 unclear patches on the segments on the wrong side. |
| G | Majority vote of three inputs (first prediction, recto, no fibres) | 89.08 / 93.61 | Agreement of inputs marks wrong pairs (area 0.72 against 0.61 for disturbed solves at z 9984) but reaches 99% right nowhere. |
| H | Winding density as a price on empty numbers between stacked patches (three forms, mine) | 83.29 to 84.19 / not run | Worse by 4.9 to 5.8 points in every form. |

The scoring tiles of `dev/run.py` are a random draw. Five other draws of the same solved slab at z 9984 give 86.67 to 90.27%, so single-slab differences below about 3 points are not meaningful on their own.

## Protocol

**Version 0.5.0.** The side rule was found and set at the development heights z 8320 and 9984. Then the code was frozen and z 13824 run once, with the second prediction switched on. The second prediction was then switched off at all three heights (result 4); nothing else changed. The eight methods above were tried at the development heights only. Afterwards z 15232 was chosen and written down, with its scoring rule, before anything was run there: of the heights at least 256 slices from every height used so far, it has the most hand-placed relative steps. Both versions were scored once there. Afterwards the frozen version's surfaces at z 15232 were written and scored once against the published surfaces of turncount and sheetwalk (result 3).

**After the freeze: outputs only.** No setting of the solve or of the surfaces changed. The 0.5.0 surfaces of PHerc0139 test 1 were written and scored once (result 1). The constraint export `foliation-pcl` and its check `bench/pcl.py` were added afterwards. Two of their rules came from the checks themselves, as described under Real use: the cut at steps of more than one wrap, and dropping the same-winding collections. Every number of the first export is in the protocol log, as well as the final ones.

**turncount and sheetwalk.** turncount was run unmodified, from its own folder and environment, on the region of test 1. Its published surfaces were downloaded as well, and so were sheetwalk's. All three programs are scored by `bench/surfaces.py`, which reads each program's own convention for turn numbers. The convention reader is tested on a synthetic spiral (`tests/test_benchmarks.py`). No setting of foliation was changed after seeing these scores.

**Test 1 (0.3.0).** Slabs z 3584, 5376 and 6912 of PHerc0139 were used for development, and the other 16 were scored once, after the settings were frozen.

**Correction to version 0.2.0.** That version blamed the solver for one wrap too many between w046 and w047. The error was in my reference. The names say w047 follows w046, but the raw prediction shows more than one further band between the two traces (1.15 on average, against 0.1 to 0.4 between all other neighbours), and w042 and w046 mostly lie on the surfaces of w041 and w045. The reference leaves w041 to w046 out. I noticed this after seeing the results, so check it yourself: the traces and the prediction alone show it. Others reported it earlier ([villa #1547](https://github.com/ScrollPrize/villa/issues/1547), [#3060](https://github.com/ScrollPrize/villa/issues/3060), [#3076](https://github.com/ScrollPrize/villa/issues/3076), as credited by pherc139-unrolled and vesuvius-wraps), and turncount found the same independently.

**Windows.** Twelve were used for tuning. Of the 11 validation windows, four had never been scored by any method before the settings were final: mean F1 there is 0.867 for ScrollFiesta and 0.928 for foliation.

## Development disclosure

AI tools assisted with writing and revising portions of the code, including experimental implementations and tests.

## Credits

Predictions, CT, traces, hand-made segments and points: [Vesuvius Challenge](https://scrollprize.org) open data. ScrollFiesta was the starting point and the first baseline. turncount and sheetwalk made their code and surfaces public, which made results 1 and 3 possible. For all related work, see the section above. The solver follows Murota (discrete convex analysis) and Bioucas-Dias and Valadão (phase unwrapping via max flows). MIT licence.

## Continuation status

All five rebuilt ZIPs passed the villa tool checks. The z 13824 score remains unrun after the extraction mismatch. The full Windows first-party suite passed with 111 tests and one skip after the Project B merge. Version 0.5.0 stands.
