# foliation

Turns a surface prediction (for example `surface-m7`) into separate, connected, flattened sheets, written as tifxyz.

It addresses the connectivity step of virtual unwrapping. A prediction is a set of bands with false joins between wraps, holes and torn regions, and something has to decide which pieces are the same sheet. foliation decides this once for the whole region: every small surface patch gets an **integer layer number**, and all numbers are solved together to a certified global optimum.

- **A whole scroll cross-section in one solve.** Given the scroll axis, every wrap gets its winding number and the scroll unrolls into long flat strips.
- CPU only, no training, one set of parameters for all four scrolls below.
- Output sheets do not cross each other: no crossing between two sheets among 17.4 million mesh edges on three real windows (4 edges fold into their own sheet).
- Input: zarr / OME-Zarr (local, `https://`, `s3://`), `.npy`, `.tif`. Output: tifxyz, optional OBJ.

![39 turns of PHerc0139](docs/unrolled.jpg)

*PHerc0139, z 5376 to 5632: five strips that follow one another through 39 turns, 2.39 m of papyrus, rendered from the CT. One row per turn, labelled like the scroll team's wraps. The longest strip (w019 to w033) is a single connected surface of 13.6 turns and 692 mm. The input is the prediction and the published scroll axis. Traces are not an input; they were used on this slab to choose one weight. How far the numbering can be trusted differs by strip, see below. The same solve in cross-section, one colour per winding, next to the team's traces:*

![Cross-section with winding numbers](docs/section.jpg)

*The stray lines in the empty corner at the bottom right are in the prediction itself.*

## A whole cross-section

PHerc0139 has 37 neighbouring wraps, w023 to w059, that the scroll team traced through full turns. That allows a strict test: solve a slab of 256 × 2816 × 3712 voxels, most of the scroll's cross-section, as one region and compare the winding number at every traced point.

| slab (z) | role | traced points within 3 voxels of the mesh | exact winding | at most one off | exact within each connected sheet |
|---|---|---|---|---|---|
| 5376 to 5632 | one weight was set here | 80.5% | **90.6%** | 99.9% | 91.2% |
| 3584 to 3840 | validation | 73.3% | **68.3%** | 95.5% | 72.4% |
| 6912 to 7168 | validation | 72.4% | **51.7%** | 97.3% | 85.3% |

- *Exact winding* allows one common offset per slab, so a single wrap too many or too few makes everything beyond it wrong. That happens at z 6912: the solver puts one wrap too many between w046 and w047. With the wraps on either side of that stretch scored separately it would be 87.6%.
- *Within each connected sheet* gives every sheet its own offset: can the turns of one strip be trusted relative to each other? I added this column after seeing the other results.
- Errors come in patches, mostly in the damaged stretch from w034 to w049. At z 3584 the two strips through w040 to w051 are only about half right.
- The reference follows the numbers in the team's trace names. Between w040 and w047 the traced surfaces themselves disagree with those numbers (w042 mostly lies on the sheet of w041, w046 on that of w045). Counting the bands of the prediction between w046 and w047 supports the names. This choice matters: against the winding of the traced surfaces as they lie, exact winding is 52.4%, 56.5% and 39.7% for the three slabs, in the order of the table. `bench/winding.py` reports both versions.
- For the five strips in the picture, from the inside out, the share with the right winding relative to their own strip is 97.9% (w019 to w033), 88.6%, 68.4%, 98.4% and 98.6%. The two weak ones run through w033 to w049.
- After its first score z 3584 was also used to try other weights. None was better, so nothing changed. z 6912 was scored once.
- For comparison, ScrollFiesta's untangler at z 3584: in small blocks it separates wraps as intended, but over the whole slab 85% of its voxels end up in one component that joins different windings. A few remaining false joins are enough for that. It does not assign windings, and its later assembly step was not tested here.

Each slab takes 15 to 18 minutes from prediction to mesh on 4 CPU cores and stays below 10 GB of memory. Flattening the strips comes on top.

## Windows of 512³ voxels against hand traces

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

## How it works

1. **Patches.** Ridges of the smoothed prediction give sub-voxel surface points with normals. Points that touch inside an 8-voxel cell form a patch.
2. **Relations.** Touching coplanar patches want the *same* number. Patches facing each other along the normal want numbers *at least one apart*. Patches on two sides of a hole whose tangent planes agree want the same number, more weakly.
3. **Layer numbers.** The sum of these wishes is a convex function of integer differences. For such functions, a labelling that no "shift one subset by one" step can improve is a global optimum, and the best such step is a minimum cut. The solver goes from coarse blocks to the full problem, carries the flow of each cut over to the next, and stops when a cut finds no improvement. That failed cut is the certificate.
4. **Debris.** A second solve counts the relations of small fragments in proportion to their size, so a flake between two wraps cannot break a large sheet.
5. **Sheets.** The numbers are extended to a smooth field and each sheet is an integer level set of it. Over a hole, the wraps on both sides pin the field, so the missing piece appears at the depth they imply.
6. **Flattening.** As-rigid-as-possible, started from the scroll's z direction so that long strips stay straight.

False joins are not searched for one by one. A join between two wraps contradicts the stacking around it, and the cheapest consistent answer cuts it.

With the scroll axis given (`--umbilicus`), the numbers become winding numbers: following a sheet once around raises its number by one. The direction of winding is found from the data. With `--strip`, pieces whose winding numbers match along the surface form one sheet, which is what turns a cross-section into long strips.

## Use

```bash
pip install .
```

```bash
foliation https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr --origin 4864 3840 1792 --size 512 512 512 --out out
```

```bash
foliation-render out/z04864_y03840_x01792_0000 https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr sheet.png
```

`out/sheets.json` lists each sheet with area, winding range, bridged share and flattening distortion. Each tifxyz folder also holds `support.tif`: high where the prediction supports the surface, 0 where it was bridged. Options: `--fill` (largest hole to close), `--step` (grid spacing), `--min-area`, `--tile` (memory), `--workers`, `--obj`, `--umbilicus`, `--strip`.

The strips of a whole cross-section. The axis file in `bench/` is the Vesuvius Challenge's published umbilicus of PHerc0139 (`20260102150214-umbilicus-20260826112529.json`), moved to the 9 µm scan with their published transform:

```bash
foliation https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr --origin 5376 2048 1280 --size 256 2816 3712 --umbilicus bench/PHerc0139_axis_9um.json --strip --workers 4 --out strips
```

```python
from foliation import io, pipeline, mesh
v = io.Volume('prediction.zarr')
sheets = pipeline.sheets(v.read, v.shape)
grid, support, distortion = mesh.surface(sheets, 0)
```

Large regions are read in tiles, but relations from all tiles are solved together, so there are no seams to stitch.

**Speed** (4 cores, 512³ window, nothing else running): 44, 46 and 47 s from prediction to flattened surfaces on three validation windows. ScrollFiesta's untangler alone takes 19 to 42 s; its meshing step then needed 21 and 29 s per 128³ cube on average in two scrolls (8 cubes each), which extrapolates to 6 to 8 minutes per window with perfect use of 4 cores.

## Limits

- **16% of the traced area is still wrongly joined.** In the cases I looked at, two bands fuse into one in the prediction. Any method must cut somewhere there, this one takes the cheapest place, and the hand traces themselves sometimes hop between bands.
- **Not better everywhere.** F1 is lower on PHerc0814_6 (the sheet is split more), more area is wrongly joined on PHerc0814_3, and intact area is lower on PHerc0139_5.
- **Holes.** Where a traced sheet crosses a hole in the prediction, 54% of 5,244 sampled places were bridged by the right sheet within 3 voxels (20% to 77% by window; six of the 11 windows have such holes). Treat bridged parts as interpolation, `support.tif` marks them.
- **Compared at untangling level.** ScrollFiesta's later assembly did not produce a finished mesh in my runs: `grid_weld` ended with an error and I stopped `sheet_assemble` after about 18 minutes. No claim is made about it.
- **Winding numbers can slip.** One wrap too many or too few in a damaged stretch shifts everything beyond it, as at z 6912 above. Relative numbers within a strip are more reliable than absolute ones.
- **One scroll.** Winding numbers were scored on PHerc0139 only, because only there are enough consecutive wraps traced.
- **Size.** The largest region run so far is 256 × 2816 × 3712 voxels. The final solve holds the whole region's graph in memory. No full scroll has been attempted; slabs are not yet joined along z.
- It can only connect what the prediction shows. It does not look at the CT.

## Reproduce

```bash
pip install -e '.[test]' connected-components-3d edt && pytest
```

```bash
python bench/bench.py traces data && python bench/bench.py window data PHerc0139_3 && python bench/bench.py run data PHerc0139_3
```

```bash
python bench/winding.py data 3584 --out slab
```

`bench/windows.json` lists all windows, `bench/results.csv` every score, including the raw prediction and the 12 tuning windows.

**Protocol.** Windows were ranked by traced area and spaced apart. Twelve were used for tuning. Of the 11 validation windows, seven had been scored once with an earlier version before the settings were final; the changes after that were chosen on tuning windows only. The other four (PHerc0139_5, PHerc0139_6, PHerc0814_5, PHerc0814_6) had never been scored by any method: mean F1 there is 0.867 for ScrollFiesta and 0.928 for foliation. Traces were filtered for agreement with the prediction before scoring, without looking at either method, and two windows where under 15% of the traces survived were dropped beforehand. ScrollFiesta was scored at the matching tolerance that suits it best.

## Credits

Predictions, CT and traces: [Vesuvius Challenge](https://scrollprize.org) open data. ScrollFiesta was the starting point and the baseline. Graph-based winding solves (lattice-unroll) and winding fields with integer isosurfaces (winding-field, HercUnwrap) have been explored in the community before; what foliation adds is the exact integer solve on patch relations with size-aware debris handling. The solver follows Murota (discrete convex analysis) and Bioucas-Dias and Valadão (phase unwrapping via max flows). MIT licence.
