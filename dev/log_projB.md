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
