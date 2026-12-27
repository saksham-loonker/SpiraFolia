# Related work: 14 repositories, read on 2026-12-27

What was read: the README of each repository, and for some of them parts of the documentation (and keyword searches of the code). No code of theirs was run. All numbers below are the authors' own, quoted from the file and line given; none was re-measured here. Commit times are UTC from `git log` of a full clone (`--filter=blob:none`, so history is not shallow); they are commit dates, which the author can set, not proof of publication dates.

| repository | first commit | last commit at reading | commit |
|---|---|---|---|
| winding-ruler | 2026-07-18 15:16 | 2026-08-01 13:43 | 2d34dcb |
| windcon | 2026-10-29 14:01 | 2026-12-23 16:27 | f8f2041 |
| lattice-unroll | 2026-11-11 02:18 | 2026-11-11 17:14 | 4394516 |
| HerculeX | 2026-11-16 22:59 | 2026-12-22 14:00 | c1fe85f |
| onesheet | 2026-12-15 11:03 | 2026-12-27 10:31 | 0147132 |
| sheetwalk | 2026-12-23 22:43 | 2026-12-27 09:05 | 4cabdea |
| pherc139-unrolled | 2026-12-23 14:18 | 2026-12-26 21:14 | 0462848 |
| spiral-fit-repair | 2026-12-24 04:46 | 2026-12-27 11:03 | c6d6185 |
| curlwind | 2026-12-25 10:24 | 2026-12-27 09:24 | cc280fc |
| turncount | 2026-12-25 11:41 | 2026-12-25 11:57 | 2d9e18d |
| vesuvius-wraps | 2026-12-25 19:30 | 2026-12-26 16:05 | 0f59e3b |
| scrollread | 2026-12-25 19:47 | 2026-12-25 19:50 | f167a1d |
| windvote | 2026-12-26 08:34 | 2026-12-27 07:19 | 8298f4a |
| jury | 2026-12-26 12:32 | 2026-12-26 16:04 | 4c49eaf |

## Each repository

### windvote (Polymindefinitivo)
- **In / out:** lasagna maps (cos, normals, density) and fibre maps, no annotations; a winding field, a tifxyz of the whole sheet, a surface volume, spiral-fit constraints (`winding_inference_crossings`), ink rendering and a mesh checker (README.md:11-16).
- **Method:** the phase of the cos map gives the fraction of a turn; patches of cells and fibre tracks vote for integer differences; the weighted L1 problem is solved to the global optimum with minimum cuts over the whole scroll, then polished by a robust smoother (README.md:161-177, REPORT.md:36-41).
- **Results:** PHerc0332 slice-line benchmark 65.3 / 88.9 % within 1/4 and 1/2 winding against 60.0 / 88.0 % for the team's best published fit (README.md:20, 88). Scroll 1 hand-placed pairs: wrong count in 2.6 % of 5,960 pairs, team's spiral (generation 19) 5.8 % (README.md:21; REPORT.md:218-229). PHerc0139, 4.9 mm, 79.0 % exact (REPORT.md:184). 77 min on two CPU cores for PHerc0332 (REPORT.md:277).
- **Exact:** yes, the integer step (REPORT.md:36-41). **Per turn:** one mesh of the whole sheet. **Coverage:** whole scroll. **Fit constraints:** yes, not run in a fit (REPORT.md:323-324). **Ink:** yes, rendered with public models and the team's 3D ink (README.md:25-50).

### turncount (YKZidan)
- **In / out:** surface prediction and winding density; turn numbers, one surface per turn, spiral-fit constraint lines (README.md:3, 138).
- **Method:** nodes are sheet crossings in 20-voxel cells; same-sheet and next-sheet links; whole numbers by minimum cuts in windows, then jointly; five disturbed re-solves mark sure pairs (docs/method.md:19, 56-67; README.md:146).
- **Results:** on Scroll 1 sure pairs right in 99.6 / 98.5 / 97.1 / 97.9 % for 1, 2-3, 4-8, 9+ turns (README.md:77). Spiral fit on slices 15200-15600, CPU, 2,000 steps: neighbouring turns 92.5 / 90.8 % against 85.5 / 82.7 % plain (README.md:24, 27). PHerc0139 1200-8400, 117 turns (README.md:48).
- **Exact:** its minimum-cut loop "until a round gains less than 0.3% of the cost" and reaches the global minimum only "when it runs to the end" (docs/method.md:58). So it is not certified optimal. **Per turn:** yes. **Coverage:** whole scrolls. **Fit constraints:** yes, and tested in the fit. **Ink:** one picture with the team's 3D ink (README.md:63).

### HerculeX (adambetka2)
- **In / out:** CT scan (surface predictions m7 or its own model); unrolled strip, tifxyz pieces, ink maps, viewer (README.md:1-28).
- **Method:** "m7" mode: 8-voxel surfels linked into patches, ray votes, exact parametric min cut in 768-slice slabs with 8 reweighted draws, seams stitched (README.md:28-49). "level" mode: weighted L1 problem solved by network simplex, "finds the exact optimum and certifies it" (README.md:79).
- **Results:** PHerc1545 m7 run 9,659 cm² (README.md:28); level mode eight scrolls, 69,290 cm² (README.md:99). It says that without published meshes "nothing yet measures whether each piece lies on the right wrap" (README.md:103). No wrap-accuracy figure was found in its README.
- **Exact:** yes for the level-mode objective; the m7 mode is draws plus stitching. **Per turn:** pieces and a strip. **Coverage:** whole scrolls. **Fit constraints:** none found. **Ink:** yes.

### lattice-unroll (mrwatts88)
- **In / out:** published spiral tracks and an axis; one tifxyz per winding (README.md:8-38).
- **Method:** each track is one integer; crossing, near-miss, next and order votes; convex cost solved exactly by repeated minimum cuts, tracks that change sheet are cut and solved again (README.md:19-35).
- **Results:** PHerc0343 held-out: one surface on 65 / 71 sheets of about 101 against 51 / 56 for the published chain; PHerc0175A: 114 / 117 against 86 / 89 sheets reached (README.md:49, 72).
- **Exact:** yes (README.md:31-33). **Per turn:** yes. **Coverage:** bands. **Fit constraints / ink / text:** no export; published letters used as a check (README.md:53).

### pherc139-unrolled, "VOLUTA" (AndreasHad04)
- **In / out:** the team's winding surface model v3 on the whole PHerc0139 scan, an axis; 118 per-turn meshes over 17.9 cm of height with ink and doubt masks (README.md:36-57). The code is announced for January (README.md:52-53); the solver could not be read.
- **Method:** phase of the winding model in tiles, one global solve over 64.7 million points with priors, flattening, jumps cut (README.md:36-48).
- **Results:** 15 % of papyrus on none of the turns (README.md:3); fibre length within a quarter winding 50.9 and 54.2 % (README.md:108-109); about one jump or cut fold per 6 cm (README.md:143). It calls itself a first pass, not finished (README.md:3).
- **Exact:** not stated. **Per turn:** yes. **Coverage:** whole height of PHerc0139. **Fit constraints:** no. **Ink:** yes.

### sheetwalk (musicowololo-source)
- **In / out:** surface and lasagna predictions; one surface per winding with per-point confidence for 21 scrolls; files for the spiral fit (README.md:3-5, 28).
- **Method:** rays along normals with density and sideways following as two opinions per gap, minimum cuts in 192-slice slabs then all at once ("an exact method"), four more solves with random weights, a field, contours, flattening (docs/how_it_works.md:18, 32-60); `certify` checks steps without the count (README.md:145-149).
- **Results:** 98.2 % of points of ATLAS-15k patches agree with their patch where confidence is 80 % or more (README.md:19). Scroll 1: 93.5 % of 3,317 hand-counted pairs (README.md:22). Against generation 19: 151 against 152 of 202 counted rows, 95.4 against 90.4 % on strips (README.md:288-289); it states that the published fit had the starred marks among its inputs (README.md:283-284). Reproduces foliation's Scroll 1 and PHerc0139 numbers in its own comparison (README.md:254-256).
- **Exact:** claims an exact method; no optimality certificate is claimed. **Per turn:** yes. **Coverage:** whole scrolls. **Fit constraints:** yes; 5,000-step CPU fit (docs/spiral_fit.md:27-39). **Ink / text:** yes, reads Scroll 1 text and shows shapes of letters on PHerc0125 without claiming a reading (README.md:41-67, 110-125).

### vesuvius-wraps (axquiles)
- **In / out:** surface prediction; wrap numbers, per-wrap tifxyz, spiral-fit inputs, a mesh checker, a join of several counts (README.md:12-19).
- **Method:** 32-voxel cell patches, relations from touching and normal rays, outward side from depth and bend rather than the axis, least absolute violations over all patches, then rounding and local polishing (README.md:212-231).
- **Results:** Scroll 1, 3,072 slices: neighbouring wraps right 93.1 % of 823 pairs (README.md:31). As the only spacing input of a 10,000-step fit: 69.3 % against 49.9 % for the team's winding_inference on any two points (README.md:111-112).
- **Exact:** no claim of optimality (rounded and polished). **Per turn:** yes. **Coverage:** regions / whole scroll. **Fit constraints:** yes, tested. **Ink:** published models, for comparison of surfaces (README.md:151-153).

### windcon (praysimanjuntak)
- **In / out:** CT slices; automatic same-winding paths and relative-winding pairs as point collections for `fit_spiral.py` (README.md:1-6).
- **Method:** a tracer of "drawn paths" linked through z, pairs on adjacent sheets one winding apart; many A/B fits (README.md:13-60).
- **Results:** 97.6 % of traced length on the human arc it claims (README.md:22); PHerc0332 whole-scroll fit without annotation 57.0 % within a quarter winding, equal to the annotated fit (experiments/annotation_free/README.md:36-38). Also reports negative results: with surface tracks on, the paths hurt as input (README.md, finding 6).
- **Exact:** no solver of this kind. **Per turn:** only through the fit. **Fit constraints:** yes, extensively tested. **Ink:** ink-model experiments (README.md:1115 on).

### curlwind (Lishishui)
- **In / out:** CT with m7 or lasagna; a `winding_inference` store (README.md:5).
- **Method:** loop-closure ray generator, no training (README.md:3-5).
- **Results:** 30,000-step fit, no patches, Scroll 1 slab: the dense density baseline (`grad_mag`) MAE 0.837 beats the team's neural store 1.322 and curlwind 1.541 (README.md:38-41, 53).
- **Exact / per turn:** no. **Fit constraints:** yes. **Ink:** no.

### winding-ruler (pscamillo)
- **In / out:** measurement tools for winding evidence in the spiral fit (README.md:3-6).
- **Results:** human winding annotations add +3 to +5 points where patches thin out and nothing where dense; an estimator recovers 93 % of adjacent labels, yet three generators all made the fit worse (README.md:12-17).
- **Exact / per turn / ink:** no.

### onesheet (praysimanjuntak)
- **In / out:** surface tracks, traced meshes; automatically grown and linked patches for a fit without checked patches, mesh cutter and switch detector, ink training labels (README.md:1-12).
- **Method:** patches grown from tracks, winding counted with lattice-unroll, patches on two sheets dropped (README.md:25-28).
- **Results:** Scroll 1 human points on the right sheet 65.7 / 79.7 / 78.0 % against 55.5 / 73.9 / 74.8 % with checked patches (README.md:42-45); PHerc0139 title read on a fitted surface (README.md:32).
- **Exact:** through lattice-unroll. **Per turn:** through the fit. **Fit inputs:** yes. **Ink:** yes.

### spiral-fit-repair (TAUIL-Abd-Elilah)
- **In / out:** a villa spiral-fit checkpoint, surface tracks, winding-model crossings; repaired flat segments per winding, whole scrolls (README.md:5-8, 38-43).
- **Method:** finds lost windings, solves one numbering from crossings, tracks and fibre traces, moves sheets to the papyrus (README.md:27-28).
- **Results:** PHerc0139 116 windings, slices 900-16250 (docs/details.md:7); 95.5 % of lines across 17 windings right against 4.6 % for the fit and 92.5 % for sheetwalk (README.md:61). Clean tests that did not pass are listed (README.md:75).
- **Exact:** no claim. **Per turn:** yes. **Coverage:** whole scrolls. **Fit constraints:** corrected rays. **Ink:** sampling plus public models.

### jury (RaduGoga)
- **In / out:** four published counts of Scroll 1 (sheetwalk, turncount, voluta, scrollturns); one fused count, per-node corrections, redrawn tifxyz (README.md:1-9, 54-60).
- **Method:** the counts vote on steps between neighbouring points; one integer field with fewest violations, primal-dual on a GPU, which prints a lower bound (README.md:6-9; jury/solve.py:10, 90).
- **Results:** held-out slabs, counted rows 87.9 % against best single 85.3 % (README.md:25); says redrawn surfaces are not better than the best published ones (README.md:58-60).
- **Exact:** bounded gap, not a proof of optimality. **Per turn:** yes. **Coverage:** slices 6000-18000 of Scroll 1; PHerc0139 1200-8400 (README.md:39). **Fit constraints / ink:** no.

### scrollread (phantom755)
- **In / out:** tifxyz surfaces (mostly sheetwalk's) and CT; ink per winding, TIFFs, ink volume (README.md:5-17).
- **Method:** Argus V3 and Rectina m6 detectors on 21 planes along the normals (README.md:271-278). No numbering of its own.
- **Results:** 19 scrolls, 2,092 windings, 10.7 h on a rented RTX 4090 D (README.md:148); average precision on labelled Scroll 1 segments 0.935 on sheetwalk's windings against 0.949 on hand-made surfaces (README.md:94). Those labels were in the detectors' training (README.md:108-111).
- Details of the comparison with our ink test are in docs/ink.md.

## Overlap with foliation's claims

"yes" = the repository states or shows it; "partly" = close but different; "not found" = not seen in what was read (not proof of absence). Empty cells in the list mean not found.

| claim of our README | who else does it |
|---|---|
| Exact minimum-cut wrap numbering with a certificate | Exact: lattice-unroll (README.md:31-33), windvote (REPORT.md:36-41), HerculeX level mode, which also says it certifies (README.md:79), sheetwalk ("exact method", docs/how_it_works.md:18). Bounded but not proven optimal: jury. turncount stops at a 0.3 % gain (docs/method.md:58). The certificate as such is not new. |
| Every 8-voxel patch a node | Partly HerculeX (8-voxel surfels, grouped into patches before solving, README.md:35-36) and lattice-unroll (tracks). turncount uses 20-voxel cells glued into pieces, vesuvius-wraps 32-voxel cells, windvote patches of up to 1000 cells. Not found: every 8-voxel patch as an unknown of one solve. |
| One joint solve per region, no windows | windvote (whole scroll, REPORT.md:43-45), sheetwalk (slabs then all at once), turncount (windows then joined and solved jointly), pherc139-unrolled (one solve for the whole scroll, README.md:38-39). lattice-unroll per band. HerculeX stitches slabs; jury joins slabs. |
| Size-aware debris handling (second solve) | Not found. |
| Fibre pieces as nodes of the same problem | Partly: windvote lets fibre tracks vote between patches (REPORT.md:30-34); lattice-unroll's nodes are surface tracks; spiral-fit-repair solves with fibre traces. Not found: fibre pieces as separate integer nodes. |
| Side rule from the axis | windvote (seeds where the normal points clearly away from the axis, then spreads, REPORT.md:19-20), turncount (starts from the axis cosine, then smooths, docs/method.md:29), HerculeX (normals oriented away from the umbilicus, README.md:35). vesuvius-wraps deliberately does not use the axis (README.md:216). |
| Per-turn tifxyz | lattice-unroll, turncount, sheetwalk, vesuvius-wraps, pherc139-unrolled, spiral-fit-repair, jury, HerculeX (pieces). |
| Constraints for the spiral fit | turncount, sheetwalk, windvote, vesuvius-wraps, windcon, curlwind, onesheet, spiral-fit-repair (winding-ruler studies them). Several also ran the fit with them; we did not. |
| Output loads in the team's tools | turncount (says `vc_object_ingest` takes its files, README.md:138), sheetwalk (importer and VC3D renderer, README.md:105-108; docs/spiral_fit.md:3-6), curlwind (compiled `vc_object_store`, 700/700 collections, README.md:69). Not found elsewhere: a point-for-point `vc_reader` read-back of every surface. |
| Whole cross-section results on PHerc0139 | turncount (slices 1200-8400), pherc139-unrolled (whole height, 118 turns), spiral-fit-repair (slices 900-16250), sheetwalk, jury (1200-8400). vesuvius-wraps wraps 38-47 and windvote a 4.9 mm slab are smaller. foliation's 46 mm is the shortest of the multi-turn whole-cross-section sets listed. |

## A fact about our own comparison, found while checking these

The published notes of the team's generation 19 fit (`PHercParis4/segments/20260926044226-spiral-output-generation-19/mesh/spiral-fit/FIT_NOTES.md` in the open-data bucket, read 2026-12-27) list `abs_winding.json`, `relative_windings.json` and `verified_patches` of spiral dataset revision 20261019084150 as inputs (lines 7-19), with `relative_winding_pcls` 387 per step, and say the checkpoint's manifest also lists `same_windings.json` (lines 98-99). `bench/winding.py` reads `relative_windings.json` and `same_windings.json` from that same revision. So the fit was given the hand-placed points we score it on. sheetwalk says the same (README.md:283-284).
Cannot be checked: the revision is dated 19 October, after the fit (26 September), and windvote infers that the points are newer than the spiral (REPORT.md:232). Whether the files the fit read are byte-identical to the published ones is unknown. Whether our hand-made segments are among the verified patches was not checked.
The comparison therefore favours the fit on these points, and foliation, which uses none of them, is still ahead on them. This should be said, with the caveat above.

## Claims that must change

README.md (line numbers of commit a7662ae) and the submission draft (`submission_new.txt` as read at 11:15 UTC on 27 December).

1. **README line 398:** "lattice-unroll ... came first". Proposed: "lattice-unroll (Matt Watts, November 2026) is the earliest of the programs I read that solves exact integer windings by repeated minimum cuts." (turncount itself cites an earlier winding-sync, which I did not read.)
2. **README line 412:** "lattice-unroll, turncount and windvote also solve exactly." turncount stops early. Proposed: "lattice-unroll, windvote, sheetwalk and HerculeX (its level mode, which also certifies) solve this kind of problem exactly; jury prints a lower bound; turncount stops its cuts when the gain falls below 0.3 %."
3. **README line 410 and line 141:** "Writing constraints for the fit is not new in itself: turncount does it too." / "turncount also writes constraints for the spiral fit". Proposed: "Writing constraints for the fit is not new: turncount, sheetwalk, windvote, vesuvius-wraps, windcon, curlwind, onesheet and spiral-fit-repair also do it, and several of them ran the fit with theirs. I did not."
4. **README line 141 and submission (Result 3, "it needs the team's full inputs and is built for CUDA"):** others ran `fit_spiral.py` with small settings on CPUs (turncount README.md:40, sheetwalk docs/spiral_fit.md:29-31). Proposed: "I did not run the fit. A full fit is made for a GPU; turncount and sheetwalk ran reduced fits on CPUs." (To be updated with project B's outcome.)
5. **Submission Result 2:** "I do not know whether these points were among the fit's inputs." Proposed: "The fit's published notes list these point files among its inputs (the published revision is dated after the fit, so I cannot confirm the files are identical). foliation uses none of them." README result 2 should say the same.
6. **README line 18, 407 and submission title and Result 2 ("ahead of the team's human-guided fit"):** still true as measured, but not unique: windvote reports 97.4 % against 94.2 % for generation 19 on 5,960 hand-placed pairs (REPORT.md:218-224), and sheetwalk is level with it on counted rows. Add: "Others (windvote, sheetwalk) report the same kind of comparison with their own programs."
7. **README line 17 and 406, submission title ("Highest-scoring surfaces of three programs"):** true for the three, but pherc139-unrolled, spiral-fit-repair and jury have since published surfaces of PHerc0139 that were not compared. Add one sentence saying so, or score them with `bench/surfaces.py` (reporting only, no choosing).
8. **README lines 41, submission downloads and Result 1 ("the whole cross-section"):** accurate, but say that it is 46 mm of about 196 mm, and that pherc139-unrolled, spiral-fit-repair and turncount publish much taller sets.
9. **README line 408 ("Every patch of the prediction is a node ... no windows to join"):** keep the first half (not found elsewhere); do not present the single solve as distinctive: windvote, sheetwalk and pherc139-unrolled also solve whole regions jointly.
10. **README "Related work" list:** add jury, scrollread, curlwind, windcon and winding-ruler; say that sheetwalk, turncount and vesuvius-wraps have a per-point or per-pair confidence, which foliation does not yet have (project step 7 may change this).
11. **README line 404 ("I read the code of lattice-unroll, turncount, sheetwalk and windvote"):** true of the earlier work; add that the other repositories here were read on 27 December, after 0.5.0 was frozen.
12. **README line 441 ("turncount found the same independently"):** others reported the repeated sheet at w045/w046 too (villa issues #1547, #3060, #3076, as cited in pherc139-unrolled README.md:88-94 and vesuvius-wraps README.md:274-277; issues not opened here). Credit them.

## Ideas that others' work suggests (not tried, for the lead)

- A per-point confidence is what turncount, sheetwalk, windvote and vesuvius-wraps all report; it is our step 7.
- jury shows that agreement between independent counts is a strong signal (87.9 % against 85.3 % best single). foliation is not in its four; offering our Scroll 1 numbering as a fifth vote would be a cheap, honest contribution, and also a test of whether foliation's errors are independent.
- Not found in what was read: an exact, brute-force-tested price of changing a wrap difference (our method A). It would be a distinct contribution if presented as a confidence.
