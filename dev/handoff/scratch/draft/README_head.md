# foliation

Turns a surface prediction of a rolled scroll (for example `surface-m7`) into one connected, flattened surface per turn, written as tifxyz. Every small patch of the prediction gets an integer wrap number, and all numbers of a region are solved together, by minimum cuts, to a certified global optimum. False joins, holes and sheet switches are not searched for one by one: a join between two wraps contradicts the stacking around it, and the cheapest consistent numbering cuts it.

foliation is one of several programs that number wraps with minimum cuts. It was not the first; see [Related work](#related-work-and-what-is-new-here). This page leads with comparisons on the same data and the same scoring rule.

## Results

### 1. Head to head on PHerc0139: the written surfaces of three programs

Region of test 1: z 3072 to 7936, 4864 × 2816 × 3712 voxels at 9.36 µm, the whole cross-section. Reference: the scroll team's traces of w023 to w059 (w041 to w046 left out, see the correction at the end), 1 million points drawn from 8.3 million. Rule for every program alike (`bench/surfaces.py`): a point counts as covered if a written surface passes within 3 voxels, and as right if the nearest surface has the right turn number. Each program gets the best single offset for each of the two groups of wraps, over the whole height.

| program | covered | right, of covered | at most one off | right, of all points |
|---|---|---|---|---|
| **foliation** (0.3.0 run of test 1) | **74.8%** | **91.4%** | **99.3%** | **68.4%** |
| [sheetwalk](https://github.com/musicowololo-source/sheetwalk) 1.1.0, its published PHerc0139 surfaces | 67.7% | 88.8% | 99.1% | 60.1% |
| [turncount](https://github.com/YKZidan/turncount), unmodified, run by me on this region | 65.8% | 61.6% | 98.9% | 40.5% |
| turncount, its published PHerc0139 surfaces | 65.2% | 59.1% | 98.7% | 38.6% |

- turncount was installed in its own environment at commit `2d9e18d` and run with `turncount run PHerc0139 --z0 3072 --z1 7936`: 19 minutes on 4 cores while other jobs ran. It wrote its surfaces; its last step, the constraints for the spiral fit, ended with the message "array of sample points is empty". Its published surfaces (slices 1200 to 8400) score the same within 2.5 points.
- turncount's errors are almost all ±1 and depend on height: in the lower group of wraps, one offset fits the bottom 11 slabs and another the top 8. With one offset per slab and group it gets 68.4%. Its own tables measure other things (pairs of turns, and its sure answers only), so this is not a statement about those tables.
- sheetwalk works on another scan of PHerc0139. Its surfaces were moved to this scan with the matrix that sheetwalk publishes for it.
- Where foliation and sheetwalk both have a surface (233,000 points), they agree on the number at 95.5% of the points. At 6.3% they agree with each other and both contradict the trace. Of those, turncount sides with them in 56% and with the trace in 30%. Part of what counts as error here may be in the reference.

![Cross-section of PHerc0139 with the trace points of three programs](docs/section_0139.png)

*Slice z 5504 ± 128, the middle slab of test 1, chosen by position. Trace points on each program's surfaces. Grey: right turn number; orange: one off; red: more; pale: no surface within 3 voxels.*

### 2. Scroll 1 (PHercParis4), an unseen height

z 13824 to 14592, 768 × 5568 × 5504 voxels at 9.6 µm, the whole cross-section. The height, the region and the scoring rule were written down and the version frozen before anything was run there; each version was scored once. References: 25 hand-made segments (1.87 million points, one offset per segment, `bench/winding.py`), the team's hand-placed winding points, and pairs of points on the segments where the papyrus is clearly visible (`bench/papyrus.py`). The team's fit is generation 19 of its human-guided whole-scroll fit.

| | foliation 0.5.0 | foliation 0.4.0 | team's fit |
|---|---|---|---|
| hand-made segments, exact | **88.6%** | 88.3% | 82.9% |
| hand-made segments, at most one off | **99.3%** | 98.8% | 99.1% |
| on clear papyrus, exact | **92.6%** | 92.1% | 85.9% |
| hand-placed points, "n wraps apart" (100 steps) | **100%** | **100%** | 95.0% |
| hand-placed points, "same wrap" (218 steps) | **100%** | **100%** | 84.9% |
| pairs on one wrap, 300 to 1000 voxels apart | **96.9%** | 93.6% | 83.8% |
| pairs on neighbouring wraps | **96.1%** | 94.5% | 84.0% |

- 0.5.0: 50 minutes, 7.2 GB, certified optimal. 0.4.0: 23 minutes for the solve, 12.6 GB.
- The fit is ahead on 3 of 25 segments. Two of those follow no papyrus for long stretches and both methods score below 46% there.
- Against the fit itself, with one offset for all wraps, only 17.5% agree. The fit and the papyrus part from about wrap 50 outwards (test 2 below).

The development heights, where settings were chosen (z 9984 was held out for 0.4.0 and used for development since):

| | z 9984, 0.5.0 | z 9984, 0.4.0 | z 9984, fit | z 8320, 0.5.0 | z 8320, 0.4.0 | z 8320, fit |
|---|---|---|---|---|---|---|
| hand-made segments, exact | **77.8%** | 61.0% | 63.8% | **92.0%** | **92.4%** | 83.3% |
| at most one off | **96.0%** | 87.9% | 93.3% | 98.7% | 98.6% | 98.4% |
| on clear papyrus, exact | **89.1%** | 69.4% | 69.4% | **96.6%** | **96.6%** | 84.7% |

### 3. Scroll 1 against the published surfaces of turncount and sheetwalk

Same tiles of clear papyrus, same rule as in result 1, one offset per segment. turncount and sheetwalk both published surfaces of the whole of Scroll 1.

{TABLE_P4}

### 4. What the second surface prediction adds

{RECTO}

### 5. Images

{IMAGES}
