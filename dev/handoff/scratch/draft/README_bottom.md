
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
