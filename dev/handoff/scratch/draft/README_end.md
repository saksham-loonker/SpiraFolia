
## Use

```bash
pip install .
```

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

Every tifxyz folder also holds `support.tif`: high where the prediction supports the surface, 0 where it was bridged. Useful options: `--fill` (largest hole to close), `--step` (grid spacing), `--min-area`, `--workers`, `--points` (VC3D point collections as part of the solve), `--fibres`, `--second`, `--hand`. The axis file in `bench/` is the published umbilicus of PHerc0139 (`20260102150214-umbilicus-20260826112529.json`), moved to the 9 µm scan with the published transform.

```python
from foliation import io, pipeline, mesh

v = io.Volume('prediction.zarr')
sheets = pipeline.sheets(v.read, v.shape)
grid, support, distortion = mesh.surface(sheets, 0)
```

**Speed** on 4 CPU cores. Scroll 1, one region of 768 slices of the whole cross-section: about 21 minutes to extract the patches, 22 to 43 minutes from patches to certified numbers with fibres (z 13824 and z 9984, peak 6.9 and 9.3 GB), and 34 minutes to write all 337 surface pieces of 148 turns at z 13824 (peak 12.4 GB). PHerc0139, 19 slabs: about 2.5 hours from prediction to written turns, peak about 4 GB without fibres.

## Limits

- **Not the best on every scroll.** On Scroll 1, sheetwalk's published surfaces are better than foliation's at both unseen heights (result 3). On PHerc0139, foliation's are ahead.
- **Accuracy depends on the region.** On Scroll 1, between 78% (z 9984) and 92% (z 8320) of the points of the hand-made segments get exactly the right number.
- **Numbers can slip in damaged stretches**, and everything beyond a slip is off by one. At most one off is 96 to 99.3% on Scroll 1 and 99.2% on PHerc0139.
- **Holes.** Bridged parts are interpolation; `support.tif` marks them. In 512³ windows, 54% of 5,244 sampled places where a traced sheet crosses a hole in the prediction were bridged by the right sheet within 3 voxels.
- **Not a full scroll yet.** 46 mm of PHerc0139 is the tallest region run so far.
- It can only connect what the prediction shows; it does not look at the CT itself.
- The confidence measure of method A (below) is on its branch, not in the program.

## Reproduce

```bash
pip install -e '.[test]' connected-components-3d edt && pytest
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

The 512³ windows:

```bash
python bench/bench.py traces data && python bench/bench.py window data PHerc0139_3 && python bench/bench.py run data PHerc0139_3
```

`bench/windows.json` lists all windows, `bench/results.csv` every window score. `bench/scores_0.5/` holds the score files of results 1 to 4.

## Related work, and what is new here

Integer wrap numbers from exact minimum cuts, and one tifxyz per wrap, are **not** new here. Others did this before or at the same time, and some of them more broadly:

- [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) (Matt Watts, November 2026) came first: exact integer windings by repeated minimum cuts on the published spiral tracks, one tifxyz per winding.
- [turncount](https://github.com/YKZidan/turncount) (YKZidan, December 2026) is the closest. It cuts the same kind of surface prediction into pieces and weighs sheet links and steps with the published winding density and with small loops. It solves windows by minimum cuts and joins them, and re-solves five times with disturbed evidence to mark sure answers. It writes one surface per turn and outputs constraints for the spiral fit. It also found the doubtful traces w041 to w046 of PHerc0139 on its own.
- [sheetwalk](https://github.com/musicowololo-source/sheetwalk) (musicowololo-source, December 2026): counts along rays with the winding density as a second opinion on every gap, minimum cuts, recounts with random weights as confidence, a field along the sheets, and published surfaces of 21 scrolls. On Scroll 1 its surfaces are better than foliation's at both unseen heights (result 3).
- [windvote](https://github.com/Polymindefinitivo/windvote) (Polymindefinitivo, December 2026): the phases of the lasagna maps and the fibres vote, and the whole scroll is solved as one exact problem. Its normals get their sign by spreading from places clearly away from the axis, which is close to the side rule that 0.5.0 introduces.
- Others that number or separate wraps: [vesuvius-wraps](https://github.com/axquiles/vesuvius-wraps) (axquiles), [scrollturns](https://github.com/NikhilGogu/scrollturns) (NikhilGogu), [layercount](https://github.com/arandomhooman/layercount) (arandomhooman), [VOLUTA](https://github.com/AndreasHad04/pherc139-unrolled) (AndreasHad), [HoloLock](https://github.com/HassamGani/hololock) (HassamGani), [HerculeX](https://github.com/adambetka2/HerculeX) (adam), [HerculeX](https://github.com/tomfrengi1/herculex) (tomfrengi1, integer winding levels on a graph of sheet nodes), [scrolls](https://github.com/tf-kelly/scrolls) (tf-kelly, winding numbers for overlapping patches and the joins that contradict them), [sheetlock](https://github.com/Lishishui/sheetlock) (Lishishui, December 2026, a coupled multi-sheet minimum cut for the same open problem), [winding-phase](https://github.com/millerandmuller/winding-phase) (millerandmuller, the lasagna cosine unwrapped as a phase), [vesuvius-scrolling](https://github.com/Jashann/vesuvius-scrolling) (Jashann and nnm2602), [ink-same-winding](https://github.com/kimdooo-a/ink-same-winding) (kimdooo-a), [OneSheet](https://github.com/praysimanjuntak/onesheet), [sheetvote](https://github.com/samvsnvsn/sheetvote), [spiral-fit-repair](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair), [winding-field](https://github.com/LimeGS/winding-field), [HercUnwrap](https://github.com/jimmylomro/hercUNet) and [cohomowind](https://github.com/ybkim95/cohomowind). The scroll team solves global windings on fibres (the fibre winding graph, and [fibre unwrapping in villa](https://github.com/ScrollPrize/villa/pull/3097)), and Chris Scheirer's ordering field cuts merged pieces of the prediction. [ScrollFiesta](https://github.com/Hob3rMallow/scrollfiesta_public) was the starting point of this project and has its own winding computation.

I read the code of lattice-unroll, turncount, sheetwalk and windvote after most of foliation was written, and copied none of it. What the evidence here supports, and no more:

- **On PHerc0139 its written surfaces score highest** of the three programs compared (result 1), under one rule and one reference for all, and cover more of the traced papyrus.
- **On Scroll 1, with no human input, it is ahead of the team's human-guided fit** on hand-placed points at both unseen heights, and on hand-made segments at z 13824. At z 15232 the fit is marginally ahead on the segments (result 2). Against the published surfaces of the other programs it is behind sheetwalk at both unseen heights (result 3).
- **Every patch of the prediction is a node**, not a coarser piece: 50 million patches in 2.4 million groups for 46 mm of PHerc0139, solved slab by slab as one problem, with no windows to join.
- **Size-aware debris handling** (a second solve weakens the stacking of small sheets in proportion to their size) and **fibre pieces as nodes** of the same exact problem.

The certificate (a failed minimum cut at the optimum) is standard for this class of problem. lattice-unroll, turncount and windvote also solve exactly. The second prediction of 0.5.0 adds nothing measurable (result 4) and is not claimed as an advance.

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

**turncount and sheetwalk.** turncount was run unmodified, from its own folder and environment, on the region of test 1. Its published surfaces were downloaded as well, and so were sheetwalk's. All three programs are scored by `bench/surfaces.py`, which reads each program's own convention for turn numbers. The convention reader is tested on a synthetic spiral (`tests/test_benchmarks.py`). No setting of foliation was changed after seeing these scores.

**Test 1 (0.3.0).** Slabs z 3584, 5376 and 6912 of PHerc0139 were used for development, and the other 16 were scored once, after the settings were frozen.

**Correction to version 0.2.0.** That version blamed the solver for one wrap too many between w046 and w047. The error was in my reference. The names say w047 follows w046, but the raw prediction shows more than one further band between the two traces (1.15 on average, against 0.1 to 0.4 between all other neighbours), and w042 and w046 mostly lie on the surfaces of w041 and w045. The reference leaves w041 to w046 out. I noticed this after seeing the results, so check it yourself: the traces and the prediction alone show it. turncount found the same independently.

**Windows.** Twelve were used for tuning. Of the 11 validation windows, four had never been scored by any method before the settings were final: mean F1 there is 0.867 for ScrollFiesta and 0.928 for foliation.

## Credits

Predictions, CT, traces, hand-made segments and points: [Vesuvius Challenge](https://scrollprize.org) open data. ScrollFiesta was the starting point and the first baseline. turncount and sheetwalk made their code and surfaces public, which made results 1 and 3 possible. For all related work, see the section above. The solver follows Murota (discrete convex analysis) and Bioucas-Dias and Valadão (phase unwrapping via max flows). MIT licence.
