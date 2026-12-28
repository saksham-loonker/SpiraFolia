# foliation

Turns a surface prediction of a rolled scroll (for example `surface-m7`) into one connected, flattened surface per turn, written as tifxyz. Every small patch of the prediction gets an integer wrap number, and all numbers of a region are solved together, by minimum cuts, to a certified global optimum. False joins, holes and sheet switches are not searched for one by one: a join between two wraps contradicts the stacking around it, and the cheapest consistent numbering cuts it.

foliation is one of several programs that number wraps with minimum cuts, and it was not the first; see [Related work](#related-work-and-what-is-new-here). This page leads with comparisons on the same data under the same scoring rule, including the ones where other programs do better.

![Turn 94 of Scroll 1, unrolled](docs/paris4_turn94.jpg)

*Scroll 1 (PHercParis4), turn 94, z 13824 to 14592, from a height that was never used to choose any setting. It was rendered from the 2.4 µm CT, read at level 2 (9.6 µm), exactly as `foliation-scroll` wrote it. One pixel is about one voxel of 9.6 µm. The strip is about 13 cm long and 768 slices (7.4 mm) tall, with 10.4 cm² of surface; 22% of that area was bridged over holes in the prediction, and 97% is flattened to within 10% of true lengths. Black: no surface. Detail below, full resolution:*

![Detail of turn 94 with fibres](docs/paris4_turn94_detail.jpg)

*The crossing horizontal and vertical papyrus fibres are visible across the strip. No ink is claimed here.*

- **PHerc0139:** in the comparison of written surfaces against the scroll team's traces, foliation is right on 91.4% of the covered points and covers 74.8%. sheetwalk gets 88.8% and 67.7%, turncount (run here, unmodified) 61.6% and 65.8% (result 1).
- **Scroll 1, two heights never used to choose settings:** ahead of the team's human-guided fit on hand-made segments at z 13824 (88.7% against 83.0% exact). At z 15232 the fit is marginally ahead on them (92.9% against 92.7%), and foliation is ahead on hand-placed points (95.1% against 84.2%) (result 2).
- **Scroll 1 against published surfaces:** at both unseen heights sheetwalk's surfaces are better than foliation's (97.9% against 95.1% of the covered points right at z 15232). foliation gets more of all points right than turncount, because it covers more (result 3).
- 4 CPU cores, 16 GB of memory, no GPU, no training. Input: zarr / OME-Zarr (local, `https://`, `s3://`), `.npy`, `.tif`. Output: tifxyz, optional OBJ.

## Results

### 1. Head to head on PHerc0139: the written surfaces of three programs

Region of test 1: z 3072 to 7936, 4864 × 2816 × 3712 voxels at 9.36 µm, the whole cross-section. Reference: the scroll team's traces of w023 to w059, with w041 to w046 left out (see the correction under Protocol); 1 million points drawn from 8.3 million. The rule is the same for every program (`bench/surfaces.py`): a point counts as covered if a written surface passes within 3 voxels, and as right if the nearest surface has the right turn number. Each program gets the best single offset for each of the two groups of wraps, over the whole height.

| program | covered | right, of covered | at most one off | right, of all points |
|---|---|---|---|---|
| **foliation** (0.3.0 run of test 1) | **74.8%** | **91.4%** | **99.3%** | **68.4%** |
| [sheetwalk](https://github.com/musicowololo-source/sheetwalk) 1.1.0, its published PHerc0139 surfaces | 67.7% | 88.8% | 99.1% | 60.1% |
| [turncount](https://github.com/YKZidan/turncount), unmodified, run here on this region | 65.8% | 61.6% | 98.9% | 40.5% |
| turncount, its published PHerc0139 surfaces | 65.2% | 59.1% | 98.7% | 38.6% |

- The foliation surfaces are those of the 0.3.0 run of test 1. They were not written again with this version. The numbering of 0.5.0 on the same region scores the same as 0.3.0 against all 8.3 million traced points: 90.43% exact and 99.13% at most one off, against 90.4% and 99.2%.
- turncount was installed in its own environment at commit `2d9e18d` and run with `turncount run PHerc0139 --z0 3072 --z1 7936`: 19 minutes on 4 cores while other jobs ran. It wrote its surfaces. Its last step, the constraints for the spiral fit, ended with the message "array of sample points is empty". Its published surfaces (slices 1200 to 8400) score within 2.5 points of the run.
- turncount's errors are almost all ±1 and depend on height. In the lower group of wraps, one offset fits the bottom 11 slabs and another the top 8. With one offset per slab and group it gets 68.4%. Its own tables measure other things (pairs of turns, and only the answers it marks as sure), so this says nothing about those tables.
- sheetwalk works on another scan of PHerc0139. Its surfaces were moved to this scan with the matrix that sheetwalk publishes for it.
- Where foliation and sheetwalk both have a surface (233,000 points), they give the same number at 95.5% of the points. At 6.3% they agree with each other and both contradict the trace. Of those points, turncount sides with them at 56% and with the trace at 30%. Part of what counts as error here may be in the reference.

![Cross-section of PHerc0139 with the trace points of three programs](docs/section_0139.png)

*Slice z 5504 ± 128, the middle slab of test 1, chosen by position. Trace points on each program's surfaces. Grey: right turn number; orange: one off; red: more; pale: no surface within 3 voxels.*

### 2. Scroll 1 (PHercParis4) at heights never used to choose settings

The whole cross-section at 9.6 µm. For each height, the region and the scoring rule were written down before anything was run there, and each version was scored once. References: hand-made segments (one offset per segment, `bench/winding.py`); the team's hand-placed winding points; and pairs of points on the segments where the papyrus is clearly visible (`bench/papyrus.py`). "Team's fit" is generation 19 of the team's human-guided whole-scroll fit, scored the same way.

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
