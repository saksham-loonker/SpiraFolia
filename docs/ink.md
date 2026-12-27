# Project C: the team's published ink prediction on foliation's Scroll 1 surfaces

## Can it be done without a GPU?

Yes. Nothing is detected here: the team's 3D ink prediction is already published and only has to be sampled.

- Volume: `PHercParis4/representations/predictions/ink-3d/20260411134726-ink3d-20260428123845-v3-78k-fullsup.zarr` in the open-data bucket (the model also used for the 0.3.0 ink test, `bench/ink.py`). uint8, 256-voxel chunks. Level 0 is 2.4 µm; **level 2 (9.6 µm, shape 18946 × 8174 × 8174) is the frame of foliation's surfaces**, so no transform is needed. (`bench/ink.py` used level 3, 19.2 µm.) A second model, `ink3d-20260926084000-student-v12A`, has the same frame at its level 1; it was not rendered here.
- `bench/ink_render.py OUT DEST w030_0 ...` renders one flattened picture per surface: one pixel per 9.6 µm voxel, the strongest value within ±8 voxels along the normal, dark = ink, black = no surface.
- Cost on 2 threads: turn 30 in 46 s (peak 1.9 GB); twelve turns at z 13824 in 1,120 s (peak 2.5 GB); five turns at z 15232 in 322 s (peak 1.9 GB). JPEGs: 17 MB for all 19 pictures.

## What was rendered

The unseen-height surfaces written by the frozen 0.5.0 (`p4/out13824`, `p4/out15232`), largest piece (`_0`) of each turn: turns 20, 30, 40, 50, 60, 70, 80, 94, 110, 125, 136, 138, 140 at z 13824 and turns 30, 60, 94, 136, 138, 140 at z 15232. The turns were picked to span the radius and include the outer ones. Nothing was chosen or changed from these pictures.

## Is anything legible?

I am not a papyrologist, and these observations are by eye. No text is transcribed and no reading is proposed.

| turns | what is in the picture |
|---|---|
| 20, 30, 40 (z 13824), 30 (z 15232) | **Yes: clearly letter-like shapes**, Greek capitals several millimetres tall (about 200 to 300 voxels), with strokes, bows and crossbars, standing on a common line and not mirrored. On turn 30 at z 13824 a shape like K and rounded shapes like lunate sigma or omicron are plain; turn 40 has a run of letter forms along one line across its left part. |
| 50, 60, 70 (z 13824), 60 (z 15232) | Mostly speckle and fibre-shaped noise. A few letter-like shapes in places (for example the upper right of turn 70). Unsure. |
| 80, 94, 110, 125 (z 13824), 94 (z 15232) | Noise following the fibre pattern. Isolated shapes that could be parts of letters (turn 110, middle). Unsure. |
| **Outer turns 136, 138, 140 (both heights)** | **No legible letters.** Blotches and lines along the fibres. |

So the answer for the outer wraps is negative, as in the earlier test at z 8320 (README, "Do the outer surfaces of Scroll 1 lie on papyrus?"). The turn 94 strip shown in the README has no legible letters in the ink prediction either (z 13824).

Turn 30, z 13824 (part):

![Turn 30, z 13824](ink/z13824_turn030_part.jpg)

Turn 40, z 13824 (left part):

![Turn 40, z 13824](ink/z13824_turn040_part.jpg)

Turn 20, z 13824:

![Turn 20, z 13824](ink/z13824_turn020.jpg)

Turn 30, z 15232 (right part):

![Turn 30, z 15232](ink/z15232_turn030_part.jpg)

An outer turn for comparison, turn 136, z 13824:

![Turn 136, z 13824](ink/z13824_turn136.jpg)

Turn 138, z 15232:

![Turn 138, z 15232](ink/z15232_turn138.jpg)

## What this does and does not show

- It shows that on inner turns, at heights never used to choose a setting, foliation's surfaces stay in the written layer well enough, over centimetres, for the published prediction to show letter shapes.
- It is **not new text**. The prediction is the team's, its model was trained on this scroll (turncount says so of the same file, its README.md:63), and the Scroll 1 text is already published.
- It says nothing about wrap numbers: letters can continue across a turn that is numbered wrongly.
- There is no control rendering (the same pictures from the team's fit or from shifted surfaces), and no score of letters. Whether the outer turns lack letters because of the surfaces, the prediction or the papyrus cannot be told from these pictures.

## scrollread, for comparison

[scrollread](https://github.com/phantom755/scrollread) (commit f167a1d, 25 December) does the detection itself.

| | scrollread | this test |
|---|---|---|
| ink | Argus V3 at the surface and Rectina m6 35 µm further in, run on 21 planes of the CT along the normals (README.md:271-278); needs a GPU (or about a minute per cm² on a CPU, README.md:62-63) | the team's published 3D prediction, sampled |
| surfaces | sheetwalk's windings (README.md:52) | foliation 0.5.0 |
| extent | all of Scroll 1, 1.99 m², 53 min on an RTX 4090 D (README.md:129) | 19 pieces, two 768-slice regions, no GPU |
| what it reports | "Six lines of Greek on one winding", winding 25, published text at a place both of its networks were trained on (README.md:46-48); average precision 0.935 on 8 labelled segments against 0.949 on hand-made surfaces, labels that the networks learned from (README.md:94, 108-111) | letter shapes on turns 20 to 40; none legible on turns 136 to 140 |

The winding numbers of the two programs are counted differently, so "winding 25" there need not be turn 25 here. sheetwalk itself shows the end of the text of Scroll 1 on its windings 17 to 9 with the same team prediction (its README.md:110-118). Both find text on low-numbered (inner) windings, as here.

## Cheap next steps (not done)

- Put the turn 30 or 40 picture into the README as evidence that unseen-height surfaces carry text, with the wording of "What this does and does not show".
- Render the same places on the team's generation 19 fit as a control.
