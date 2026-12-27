# foliation

Turns a surface prediction of a rolled scroll (for example `surface-m7`) into separate, connected, flattened sheets, written as tifxyz. With the scroll axis it numbers the wraps and unrolls the scroll turn by turn.

A prediction is a set of bands with false joins between wraps, holes and torn regions. Something has to decide which pieces are the same sheet. foliation decides this once for the whole region: every small surface patch gets an **integer layer number**, and all numbers are solved together to a certified global optimum.

![Turns of PHerc0139 unrolled](docs/turns.jpg)

*PHerc0139, z 3072 to 7936: turns 25 to 60, one after another, rendered from the CT. The strip is 2.56 m long and 46 mm tall and was written without any manual step. The U-shaped tear that comes back turn after turn from 42 to 56 is one tear through neighbouring wraps. White: no surface; the slanted gaps are only the line where one turn ends and the next begins. Traces were not an input.*

- **46 mm of PHerc0139 in one solve**, whole cross-section, 120 turns. 90.4% of 8.3 million hand-traced points get exactly the right wrap number and 99.2% are at most one off, with two offsets for the entire height.
- **Tested on Scroll 1 without any adjustment.** On hand-made segments it comes close to the scroll team's human-guided fit without using human input. In the outer half its surfaces stay on the papyrus where the fit often does not, measured with the team's own ink prediction. It also has clear errors there, see below.
- **Optional: papyrus fibres as extra evidence** in the same solve. On a held-out height of Scroll 1 they raise 57.2% to 61.0% exact and 78.2% to 87.9% within one. The team's human-guided fit is still ahead there (test 4).
- 4 CPU cores, 16 GB of memory, no GPU, no training, one set of parameters for all five scrolls below.
- Input: zarr / OME-Zarr (local, `https://`, `s3://`), `.npy`, `.tif`. Output: tifxyz, optional OBJ.

![Ten turns of Scroll 1 with the published ink prediction](docs/paris4_ink.jpg)

*Scroll 1 (PHercParis4), z 8320 to 9088: ten consecutive turns, 28 to 37, exactly as `foliation-scroll` wrote them. Grey is the scan. Black is the scroll team's published 3D ink prediction (`ink3d-20260428123845-v3-78k-fullsup`), strongest value within 8 voxels (77 µm) of the surface. The ink detection is theirs, and the figure proposes no reading and claims no new text. It shows that surfaces made without human input follow the written layer closely enough for rows of letters to stay whole.*

## Test 1: a tall piece of PHerc0139

Region: z 3072 to 7936, 4864 × 2816 × 3712 voxels at 9.36 µm. The input is the published surface prediction and the published axis. The reference is the scroll team's traces of w023 to w059, one full turn each. Wraps w041 to w046 are left out because the traces contradict their own names there (reason below). Each of the two remaining groups gets **one** offset for all heights and all wraps, so one wrap too many anywhere makes everything beyond it wrong.

| | exact wrap number | at most one off |
|---|---|---|
| 16 slabs never looked at before the settings were frozen | **90.4%** | **99.2%** |
| all 19 slabs | 90.4% | 99.2% |
| *same relations, least squares and rounding* | 44.8% | |
| *same relations, following the strongest contacts* | 13.9% | |

The last two rows are simple implementations of mine, not anyone's published tool. They show what the exact integer solve adds: if patches that touch are simply joined, 98.9% of the surface becomes one component.

- **By height** (256 slices each, bottom to top): 76, 80, 84, 92, 93, 94, 95, 95, 95, 96, 95, 94, 94, 92, 86, 90, 89, 90, 82%. Weakest wraps: w033 (74%) and w034 (81%).
- **Written surfaces**, the tifxyz files themselves: 74.8% of the traced points have a surface within 3 voxels (the prediction itself reaches 77.2%), and of these 91.4% carry the right number and 99.3% are at most one off. In total 0.22 m² in 120 turns, 11% of it bridged over holes. In 84 turns one connected piece holds more than 95% of the area. 98% of the area is flattened to within 10% of true lengths.
- 50.9 million patches, 2.4 million groups, 14.9 million relations. The optimum is certified for the grouped problem, in which patches that touch firmly inside a 96-voxel cell move together.

## Test 2: Scroll 1 (PHercParis4), first contact

Region: z 8320 to 9088, 768 × 4928 × 5760 voxels at 9.6 µm, the whole cross-section. The scroll had not been used for anything before. Region, settings and scoring were written down first.

![Scroll 1 cross-section](docs/paris4_section.jpg)

**Against the team's whole-scroll fit** (generation 19, a GPU fit guided by human input), with one offset for 125 wraps: **23.5% exact, 42.5% within one.** That was the score fixed in advance, and it is low for two reasons:

- From about wrap 50 outwards the fit often does not follow the papyrus. In wraps 35 to 49 it lies within 3 voxels of the predicted surface 81 to 93% of the time, further out only about half of the time, not far above the 41% that random placement would give. The close-up below shows the difference on the scan.
- Further in, the solver itself slips by one wrap between wraps 25 and 45 (orange in the picture).

![Close-up of the outer wraps](docs/paris4_detail.jpg)

*Around wrap 100, 2.5 mm wide.*

So two references made by hand were used as well, each applied to the solver and to the fit in the same way. The second was added after seeing the score above, with its rules written down before its result.

| reference | foliation, no human input | team's fit, human-guided |
|---|---|---|
| hand-placed points, "n wraps apart" (about 340 steps) | **96.4%** | 88.1% |
| hand-placed points, "same wrap" (about 1,090 steps) | **100%** | 96.2% |
| 21 hand-made segments, 1.3 million points, exact | 78.8% | **83.3%** |
| 21 hand-made segments, at most one off | **99.1%** | 98.4% |

The points were inputs of the fit, not of foliation. The segments reach out to about wrap 58; there is no reference for the wrap numbers of the outer half that I would trust. Most of the twelve wrong steps are one empty wrap number between two neighbouring sheets.

**Do the outer surfaces lie on papyrus?** Ink can answer this without trusting either method: it sits in one thin layer of each sheet. A surface that stays in that layer meets most ink at its own depth and less in front of it and behind it. A surface that cuts across sheets meets the same amount at every depth. The ink is the team's published 3D prediction, the same for both.

![Ink by depth](docs/paris4_ink_depth.png)

| ink contrast over depth, at places where both surfaces exist | wraps 30-44 (control) | 60-74 | 75-89 | 90-104 | 105-119 |
|---|---|---|---|---|---|
| foliation | 0.54 | **0.19** | **0.31** | **0.33** | **0.36** |
| team's fit | 0.48 | 0.08 | 0.04 | 0.08 | 0.07 |

*Contrast is (max - min) / mean over ±115 µm. The 95% interval of the difference is above zero in every column, and the team's second ink model gives the same picture. The chart shows all places, the table only shared ones.*

- Measures, bands and the rule for success (ahead on contrast and on the size of connected ink in at least three of the four outer bands) were written down before any ink beyond wrap 60 was measured or viewed. Both came out ahead in all four. Matched places and the second ink model were added afterwards as checks.
- The lead in size is small in places: the median connected ink area within 3 voxels of the surface is 0.38, 0.31, 0.52 and 0.36 mm² against 0.37, 0.26, 0.48 and 0.28 mm² for the fit. Within 8 voxels the fit is ahead in all four bands, but there both score about the same or higher when moved 6 voxels off the surface, so that variant says nothing about position.
- **No legible letters appeared in the outer wraps**, on either surface, in the eight 10 mm windows chosen by the rule. The result is about position, not about text.
- It says nothing about wrap numbers. The fit is one smooth model of the whole scroll, and following each sheet closely is not its only purpose. I also cannot rule out that the ink and surface models share training data.

**Adding points by hand.** `--points` takes VC3D point collections and makes them part of the solve. With the team's points added, five segments inside wrap 45 rose from 49 to 76% to 77 to 89% exact, but the two around wraps 46 to 58 fell from 84 and 91% to 49%, so the total was slightly worse (73.7%). A slip that is fixed in one place can move to where there are no points. Check the neighbourhood after adding some.

## Test 3: windows of 512³ voxels against hand traces

The scroll team's published traces say which pieces belong together. Each window is 512³ voxels at about 9 µm. No setting was chosen on these 11 windows. The comparison is the untangler (`sheet_decouple`) of [ScrollFiesta](https://github.com/Hob3rMallow/scrollfiesta_public) at commit `2eff022`, unmodified, on the same prediction.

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

- *F1*: over pairs of traced points, is "same sheet or not" answered correctly?
- *Wrongly joined*: share of the traced area lying in a component that joins two sheets which the traces show stacked on each other.
- *Intact sheet*: expected area (voxel²) of correct, unmerged sheet around a random traced point.
- ScrollFiesta is scored on its voxels, foliation on its final mesh.

One mid-height slice per scroll, from its first validation window. Red marks components that join stacked sheets.

![PHerc0139](docs/compare_PHerc0139_3.jpg)
![PHerc0814](docs/compare_PHerc0814_3.jpg)

<details><summary>PHerc0500P2 and PHerc1447</summary>

![PHerc0500P2](docs/compare_PHerc0500P2_3.jpg)
![PHerc1447](docs/compare_PHerc1447_4.jpg)

</details>

The two largest sheets of each of these windows, flattened and rendered from the CT:

![Flattened sheets of four scrolls](docs/flattened.jpg)

## Test 4: fibres as extra evidence (new in 0.4.0, optional)

Most slips happen in torn stretches where the surface prediction has nothing: on the hand-made segments of test 2, half of them are wider than 30 voxels. A papyrus fibre often carries on through such a tear. The scroll team publishes fibre predictions, and `--fibres` adds them to the solve. On the first slab of test 2, two points 19 mm apart on one horizontal fibre keep the right wrap 82% of the time, against 52% for the solver without fibres.

| region | | without fibres | with fibres | team's fit, human-guided |
|---|---|---|---|---|
| **Scroll 1, z 9984 to 10752, held out** | hand-made segments, exact | 57.2% | 61.0% | **64.0%** |
| | at most one off | 78.2% | 87.9% | **93.4%** |
| | hand-placed points, "n wraps apart" / "same wrap" | 76.3% / 98.2% | 80.0% / **98.6%** | **80.1%** / 89.5% |
| Scroll 1, z 8320 to 9088, development | hand-made segments, exact | 78.8% | **92.1%** | 83.3% |
| | at most one off | **99.1%** | 98.7% | 98.4% |
| | against the team's fit, one offset for 125 wraps | **23.5%** | 19.2% | |
| PHerc0139, all 19 slabs of test 1 | traces, exact | **90.4%** | 89.9% | |
| | traces, at most one off | 99.2% | 99.1% | |
| | largest connected sheet, share of traced points | 69% | **99.8%** | |

- **The held-out row is the one to trust.** The weights were chosen on one slab of the development region. The large gain there does not carry over in full: on the held-out region 17 of 21 segments improve, 3 get worse, and the team's fit stays ahead.
- **The first held-out run failed.** Both runs, with and without fibres, came out at about 25% exact. The automatic check of the winding direction had picked the wrong one, by a margin of 0.4%. That was a weakness of 0.3.0, not of the fibres. The check now uses only the inner wraps of three slabs, and the program stops and asks for `--hand` if the margin is below 2%. At ten heights of two scrolls it was right nine times; the miss had a margin of 0.2% and would now stop. The table shows the repeat, with nothing else changed. The directions in tests 1 and 2 were right.
- On PHerc0139 the fibres connect almost everything into one sheet, but do not make the numbers more accurate. They come from another scan there, moved with the published transform.
- In the first slab of the development region, wraps 16 to 43 now agree 99 to 100% with the team's fit under one offset. At about wrap 45 the two differ by one. The raw prediction shows a sheet the fit misses on one side of the turn, and an empty number of the solver on the other. I could not settle which is right.
- The fibre model comes from the scroll team, and I cannot rule out that it was trained on traces from the same scrolls.

## How it works

1. **Patches.** Ridges of the smoothed prediction give sub-voxel surface points with normals. Points that touch inside an 8-voxel cell form a patch.
2. **Relations.** Touching coplanar patches want the *same* number. Patches facing each other along the normal want numbers *at least one apart*. Patches on two sides of a hole whose tangent planes agree want the same number, more weakly.
3. **Layer numbers.** The sum of these wishes is a convex function of integer differences. For such functions, a labelling that no "shift one subset by one" step can improve is a global optimum, and the best such step is a minimum cut. The solver goes from coarse blocks to fine, carries the flow of each cut over to the next, and stops when a cut finds no improvement. That failed cut is the certificate.
4. **Debris.** A second solve counts the relations of small fragments in proportion to their size, so a flake between two wraps cannot break a large sheet.
5. **Sheets.** The numbers are extended to a smooth field and each sheet is an integer level set of it. Over a hole, the wraps on both sides pin the field, so the missing piece appears at the depth they imply.
6. **Flattening.** As-rigid-as-possible, started from the scroll's z direction so that long strips stay straight.

False joins are not searched for one by one. A join between two wraps contradicts the stacking around it, and the cheapest consistent answer cuts it.

With the axis given, the numbers become winding numbers: following a sheet once around raises its number by one. The direction of winding is found from the inner wraps; if they do not settle it, the program asks for `--hand`.

**Fibres.** Horizontal fibres lie on the predicted surface, vertical ones 4 to 5 voxels behind it, so only the horizontal ones are used. Each fibre is traced through the prediction, cut into pieces of 32 points, and every piece becomes a node of the solve, tied to the patches it lies on and to the next piece. A patch assigned to the wrong fibre is outvoted, and the optimum stays certified.

**Tall regions.** Patches, relations and surfaces are computed in slabs of 256 slices and kept on disk; only the grouped relations of all slabs are in memory for the one joint solve. There are no per-slab results to stitch.

## Use

```bash
pip install .
```

A tall piece of a scroll, one surface per turn. This is the run of test 1. It keeps about 1 GB per slab in `work` and continues there if interrupted:

```bash
foliation-scroll https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr --origin 3072 2048 1280 --size 4864 2816 3712 --umbilicus bench/PHerc0139_axis_9um.json --work work --out turns
```

`turns/wNNN_R` is piece R of turn N, largest first. `turns/turns.json` lists area, height range, bridged share and flattening distortion. Numbers count from the innermost turn of the region, not from the scroll's own first wrap.

With fibres, from the same scan (Scroll 1):

```bash
foliation-scroll https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/surfaces/20260411134726-surface-20260413222639-surface-m7-L2-th0.2.zarr --origin 9984 1216 1792 --size 768 5248 5888 --umbilicus umbilicus.json --work work5 --out turns5 --fibres https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/fibers/20260411134726-fibers-20260915212757-L1/PHercParis4-20260411134726-las-sd1-7ff0ce6c.lasagna.json
```

For fibres from another scan, `--fibres-to` takes a 3 × 4 matrix (z y x) from fibre voxels to voxels of the surface prediction. For PHerc0139, add this to the command of test 1:

```bash
--fibres https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/fibers/20260102150214-fibers-20260915212757-L1/PHerc0139-20260102150214-las-sd1-59ad8624.lasagna.json --fibres-to 2.05708 -0.0118754 0.0232907 624.036 -0.0113721 -2.0544 0.0788071 6689.24 0.0223259 -0.0777231 -2.05523 6677.5
```

A small region without an axis:

```bash
foliation https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr --origin 4864 3840 1792 --size 512 512 512 --out out
```

Render a surface from the CT:

```bash
foliation-render out/z04864_y03840_x01792_0000 https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr sheet.png
```

The ink figure above, turn by turn (the scan's z axis points down in the output, rotate by 180° to read upright):

```bash
foliation-render turns4/w035_0 https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/ink-3d/20260411134726-ink3d-20260428123845-v3-78k-fullsup.zarr ink.png --level 2 --layers -8 8 --max
```

Every tifxyz folder also holds `support.tif`: high where the prediction supports the surface, 0 where it was bridged. Useful options: `--fill` (largest hole to close), `--step` (grid spacing), `--min-area`, `--workers`, `--points`, `--fibres`, `--hand`. The axis file in `bench/` is the published umbilicus of PHerc0139 (`20260102150214-umbilicus-20260826112529.json`), moved to the 9 µm scan with the published transform.

```python
from foliation import io, pipeline, mesh

v = io.Volume('prediction.zarr')
sheets = pipeline.sheets(v.read, v.shape)
grid, support, distortion = mesh.surface(sheets, 0)
```

**Speed** on 4 CPU cores. A 512³ window takes 38 to 47 s from prediction to flattened surfaces. For the tall region: about 110 s per slab for patches, 50 s for relations and 1.5 to 3 minutes for surfaces, 8 to 11 minutes for the joint solve of all 19 slabs, and 26 minutes to flatten and write all turns, so about 2.5 hours in total. The stages were timed separately, some with other jobs running. Fibres add 60 to 100 s per slab. The joint solve depends on the damage: 7 minutes with fibres for the three slabs of test 2, about 45 for the held-out region (with a second solve running), 23 for all of PHerc0139. Peak memory was about 4 GB for the tall region without fibres, and 11 GB for the wider cross-section of Scroll 1, plus 1 to 3 GB per worker when writing. ScrollFiesta's untangler alone takes 19 to 42 s per window; its meshing step then needed 21 and 29 s per 128³ cube on average in two scrolls (8 cubes each), which extrapolates to 6 to 8 minutes per window with perfect use of 4 cores.

## Limits

- **Accuracy depends on the region.** 78.8% exact on one height of Scroll 1, 57.2% on another (61.0% with fibres).
- **Numbers can slip in damaged stretches**, and everything beyond a slip is off by one. On PHerc0139 this affects about 10% of the traced points. On Scroll 1, sheets are broken into many more pieces (the largest holds 4% of the reference points, against 69% on PHerc0139) and slips are more common. Do not take absolute numbers on Scroll 1 at face value.
- **16% of the traced area in the windows is still wrongly joined.** In the cases I looked at, two bands fuse into one in the prediction. Any method must cut somewhere there, this one takes the cheapest place.
- **Not better everywhere.** F1 is lower on PHerc0814_6 (the sheet is split more), more area is wrongly joined on PHerc0814_3, and intact area is lower on PHerc0139_5.
- **Holes.** Where a traced sheet crosses a hole in the prediction, 54% of 5,244 sampled places were bridged by the right sheet within 3 voxels (windows of test 3). Treat bridged parts as interpolation, `support.tif` marks them.
- **Compared at untangling level.** ScrollFiesta's later assembly did not produce a finished mesh in my runs: `grid_weld` ended with an error and I stopped `sheet_assemble` after about 18 minutes. No claim is made about it.
- **Not a full scroll yet.** 46 mm is the tallest region run so far.
- It can only connect what the prediction shows. It does not look at the CT.

## Reproduce

```bash
pip install -e '.[test]' connected-components-3d edt && pytest
```

Test 1, after the `foliation-scroll` command above (`--alternatives` adds the two simple methods):

```bash
python bench/bench.py traces data && python bench/winding.py PHerc0139 data work --out turns
```

Test 2, which downloads 2.6 GB of references. The axis is `umbilicus.json` from the same public folder as the points:

```bash
foliation-scroll https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/surfaces/20260411134726-surface-20260413222639-surface-m7-L2-th0.2.zarr --origin 8320 1216 1792 --size 768 4928 5760 --umbilicus umbilicus.json --work work4 --out turns4
```

```bash
python bench/winding.py PHercParis4 data work4
```

The ink test (another 5.4 GB on disk, about 9 minutes):

```bash
python bench/ink.py data turns4
```

Test 3:

```bash
python bench/bench.py traces data && python bench/bench.py window data PHerc0139_3 && python bench/bench.py run data PHerc0139_3
```

`bench/windows.json` lists all windows, `bench/results.csv` every window score, including the raw prediction and the 12 tuning windows. `bench/winding_*.json` and `bench/ink_PHercParis4.json` hold the scores of tests 1, 2 and 4, including the failed first run.

Test 4 is scored like test 2, with the work directory of the run with fibres.

**Protocol, tests 1 and 2.** Slabs z 3584, 5376 and 6912 of PHerc0139 were used for development. The other 16 were scored once, after the settings were frozen. Scroll 1 was run once with the same settings. Afterwards I tried gap-dependent costs on the three development slabs; they did not help and nothing changed. The export of surfaces was fixed after the first scoring; it does not touch the numbering.

**Protocol, test 4.** Fibre settings were chosen on slab z 8320 of Scroll 1 and checked on z 8576 and 8832 (80.5 to 93.1% and 75.7 to 93.2%, each slab solved alone). A higher price for empty wrap numbers was tried there and dropped. Then everything was frozen. The held-out height is the one with the most hand-placed points at least 256 slices away; it was picked and written down before anything was run there. PHerc0139 was run once with the same settings. After the failed first run only the direction check changed.

**Correction to version 0.2.0.** That version reported 51.7% for z 6912 and blamed the solver for one wrap too many between w046 and w047. The error was in my reference. The names say w047 follows w046, but the raw prediction shows more than one further band between the two traces (1.15 on average, against 0.1 to 0.4 between all other neighbours), and w042 and w046 mostly lie on the surfaces of w041 and w045. The reference now unwraps each trace once for its full height and leaves w041 to w046 out. I noticed this after seeing the results, so check it yourself: the traces and the prediction alone show it.

**Protocol, test 3.** Windows were ranked by traced area and spaced apart. Twelve were used for tuning. Of the 11 validation windows, seven had been scored once with an earlier version before the settings were final; the changes after that were chosen on tuning windows only. The other four (PHerc0139_5, PHerc0139_6, PHerc0814_5, PHerc0814_6) had never been scored by any method: mean F1 there is 0.867 for ScrollFiesta and 0.928 for foliation. Traces were filtered for agreement with the prediction before scoring, without looking at either method, and two windows where under 15% of the traces survived were dropped beforehand. ScrollFiesta was scored at the matching tolerance that suits it best.

## Credits

Predictions, CT and traces: [Vesuvius Challenge](https://scrollprize.org) open data. ScrollFiesta was the starting point and the baseline. Graph-based winding solves (lattice-unroll) and winding fields with integer isosurfaces (winding-field, HercUnwrap) have been explored in the community before; what foliation adds is the exact integer solve on patch relations with size-aware debris handling. The solver follows Murota (discrete convex analysis) and Bioucas-Dias and Valadão (phase unwrapping via max flows). MIT licence.
