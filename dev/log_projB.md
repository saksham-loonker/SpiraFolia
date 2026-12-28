# Project B: our winding constraints in the team's spiral fit (branch projB)

## 2026-12-27 11:10 to 12:20 UTC: the fitter on this machine (4 cores, 15 GB, no GPU)
- villa commit c8f498097390750cf514c4029281f332ed863a15 (2026-12-26). Copy of spiral-fitting, vc_reader, vc_object_store in scratchpad r2/B/villa.
- Python 3.14.6 (uv python install), torch 2.12.1+cpu from download.pytorch.org (answered HTTP 200; 751 MB installed), the fitter's other
  dependencies from PyPI (venv 1.7 GB). vc_reader, vc_object_store (C++, one compile job, about 18 min) and vc_spiral built.
- Two things needed by hand: OpenCV CMake stub (-DOpenCV_DIR, Ubuntu ships no config) and
  LD_LIBRARY_PATH=venv/lib/python3.14/site-packages/lib for libvc_reader_native.so.
- Team tests on CPU (test_devices, test_config, test_object_store_{inputs,materialize,fibers,overlaps,startup}, test_rel_winding_pairs,
  test_winding_pcl_unwrap, test_winding_supervision, test_pcl_sampling), OMP_NUM_THREADS=2: 155 passed, 7 skipped, 30 s.
- foliation-pcl (this branch) on p4/out8320: 4997 collections, 39878 ray points, sha256 ca4e01cb3958e94fab19db5eb1dfb01e63a3de22e3d8b426686c29f6af39cecc
  (split_at_wrong_steps 599, split_at_gaps 7773). On p4/out9984: 4409 collections, 36441 points,
  sha256 3a9921800317ec452467f06e8f4b0390d091ee73ccb3b3fa5b475e644d05a271.

## 2026-12-27 11:40 to 11:47 UTC: inputs (lead: the S3 copy may be used, owner's choice)
- All from https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/
  (nothing from dl.ash2txt.org; it answered 200 to one listing request). Script r2/B/scripts/fetch.py, 74 s, 1.5 GB on disk:
  outer_shell (11 MB), winding_inference (184 MB, 59 files), eval_fibers (299 MB, 645 files), umbilicus.json, the three hand point files
  (identical to the ones bench/winding.py uses; kept aside, NOT given to the fit), verified_patches meta.json of 22564 patches, the 1909
  whose box meets z [8640, 9152) (601 MB), lasagna nx/ny resident pool cut to the 5771 of 155870 bricks of the range (378 MB).
- Not downloaded: tracks (input_use_tracks false by default; unused by the team's generation 19 fit), fiber_directions.npz (2.7 GB, weight 0 by
  default), patch_normals (15 GB, the link refresh falls back to the lasagna normals), grad_mag (not read in winding_model spacing mode),
  unverified patches, fibers.afv.
- Stores with vc_object_ingest (volume s1-reference; patches and shell scale 1, fibers scale 4 after removing their vc_open_data_* keys, which the
  ingest refused as a second volume name): base.vcobj, and ours.vcobj = base + our relative_windings.json of z8320 (4997 collections, 0 problems).

## 2026-12-27 12:25 UTC: the comparison, fixed before any fit was run or scored
Range: z [8704, 9088) of Scroll 1 (384 slices inside the development height 8320-9088), chosen as the 384-slice window of the two
development heights with the most hand-placed "n wraps apart" steps (239, against 66 to 206), from the point files alone.
Arms:
- base: verified patches, fibres (eval_fibers), winding inference, lasagna normals, outer shell, umbilicus. No hand point files in any arm
  (they are what is scored; the team's generation 19 fit was given them).
- ours: base + our relative_windings.json (z8320 run), every setting of its losses at villa's config.py defaults
  (loss_weight_rel_winding 5, loss_weight_unattached_pcl_radius 2, loss_weight_unattached_pcl_dt 4, spacing 16, counts 48 and 84 per 9500 slices).
  Sampling group: the default for relative collections (no other collection is in it, so nothing competes with ours).
- ours_gen19 (if time allows): the same store, with the point-collection settings the team's generation 19 fit used
  (FIT_NOTES.md in the open-data bucket): weights rel 4, unattached radius 6, min spacing 5, link window 5 with 3 points, 387 pcls per
  9500 slices for both counts, 48 points per unattached strip, pcl_stratified_pcl_sampling false.
All other settings: config.py defaults, except input_use_gradient_magnitude false (nothing reads it in winding_model spacing mode),
z_begin 8704, z_end 9088, and the step count N with the learning rate and the DT start scaled to it:
  N = the largest multiple of 500, at most 6000, that the measured speed of a timing run allows within 2.5 h per fit (at least 1500);
  optimizer_learning_rate = 3e-5 * min(10, 30000/N); loss_start_patch_dt = N * 5 / 6 (the default 25000 of 30000).
  optimizer_random_seed 1 for every arm; a second seed (2) of base and ours if time allows.
The timing run is scored by nothing.
Scoring (bench/spiralfit.py, unspliced per-winding meshes; fixed now): primary 1, hand-made segments, share of points with the right
winding, one offset per segment, on the points all compared fits cover; primary 2, hand-placed "n wraps apart" steps right; primary 3,
"same wrap" steps right. Secondary: within one; each fit's own coverage; segments on points over 3 voxels from every verified patch given
to the fits; the spliced meshes. Differences between seeds of one arm are the yardstick for any difference between arms.

## 2026-12-27 12:37 UTC: how much of the segment reference the fit is handed as patches
`bench/spiralfit.py:near_patches` over the 1909 verified patches of the fit window: 39.0% of the 926,684 hand-segment points in
z [8704, 9088) (21 segments, every second node) lie within 3 voxels of a verified patch. So segment scores are also given on the other 61%.
A first attempt, which refined whole patches at once, ran outside the shared lock and was killed by the kernel at 9.5 GB resident
(12:34 UTC; my process per dmesg). That broke the 2 GB rule once; the function now works block by block (ran under a 4 GB ulimit).

## 2026-12-27 15:43 UTC: timing run, and N fixed (before any fit is scored)
Timing run (`scripts/fit.sh smoke base`, 30 steps, z [8704, 9088), 4 threads, under the lock): ran 14:11-14:13 UTC, total 128 s, peak RSS
5.64 GB; 31 s loading, about 1.36 s per step (steps 4 to 29 in 34 s), the rest saving. 1587 patches and 645 fibres loaded; 57,798 winding
rays in range. Its output was not scored and is deleted. It survived in the log; the machine restarted at about 15:41 UTC, after it.
By the rule above: (9000 s - 90 s) / 1.36 s = 6,551 steps, capped, so **N = 6000**, `optimizer_learning_rate` 1.5e-4,
`loss_start_patch_dt` 5000, seed 1 (2 for base_s2, ours_s2). Order: base, ours, ours_gen19, base_s2, ours_s2 (`scripts/queue.sh`, each
fit takes the shared lock by itself). Configs are `runs/<name>.json`; base and ours are identical, the store is the difference. After
each fit its 0.5 GB checkpoint and private store copy are deleted. Note on sample counts: the fitter scales them by 384/9500, so base
and ours draw 2 cross-patch and 3 unattached collections per step, ours_gen19 16 and 16.

## Fit runs (command: `scripts/fit.sh NAME STORE runs/NAME.json`, one at a time under the shared lock)
- base (seed 1): ended 2026-12-27 19:39 UTC, exit 0, 9682 s (2 h 41 min), peak RSS 6.28 GB. Slightly over the 2.5 h planned
  (the machine's other jobs ran outside the lock); N unchanged.
- ours (seed 1): ended 2026-12-28 about 03:11 UTC, exit 0, 7562 s (2 h 6 min), peak RSS 6.38 GB. In the window: 782 cross-patch and 2,551
  unattached collections from our file (`logs/ours.log`).
