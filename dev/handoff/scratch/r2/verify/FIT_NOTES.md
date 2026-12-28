# Spiral fit: PHercParis4 full scroll, spiral-output-generation-19

Notes by the fit's author (Sean), followed by notes added when the fit was ingested into the atlas.

Run in the VC3D spiral workspace using a RTX5090, for 41295 steps. The first 30k steps ran as one uninterrupted fit and then from 30k to 41295 extended by ~3k at a time , with DT losses disabled for the first 75% of the fit extension. 

## Inputs

- verified patches  - https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/verified_patches/ (original: https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/verified_patches_100226/)
- lasagna normals   - https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/lasagna_inputs/las_008_grad_mag.ome.zarr.respool_g4/ (original: https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/lasagna_inputs/las_008_grad_mag.ome.zarr.respool_g4/)
- winding inference - https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/winding_inference/ (original: https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/winding_inference/)
- fibers: 
                    - https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/eval_fibers/ (original: https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/eval_fibers/)
                    - https://huggingface.co/buckets/scrollprize/datasets/tree/spiral/PHercParis4/fibers
- outer shell       - https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/outer_shell/ (original: https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/outer_shell/)
- umbilicus         - https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/umbilicus.json (original: https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/umbilicus.json)
- point collections: 
                    - https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/abs_winding.json (original: https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/abs_winding.json)
                    - https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/relative_windings.json (original: https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/relative_windings.json)

unused: 
- tracks
- grad mag
- unverified patches

## Non-default settings - value (default)

**Run / optimizer**
- `z_end` 17750 (17000)
- `optimizer_num_training_steps` 66131 (30000)
- `optimizer_weight_decay_gap_expander` 0 (0.01)
- `optimizer_flow_grad_smoothing` True (False)
- `optimizer_flow_grad_smoothing_low_res_sigma_voxels` 128 (0)
- `optimizer_flow_grad_clip_median_multiple` 250 (0)
- `optimizer_flow_lazy_moments` True (False)
- `optimizer_flow_shared_second_moment` True (False)

**Model**
- `model_flow_field_type` bspline_cylindrical (cartesian)
- `model_flow_voxel_resolution` 32 (16)
- `model_flow_field_low_res_lr_scale` 0.35 (1.0)
- `model_flow_field_high_res_lr_scale_initial` / `_final` 0.03 (0.2)
- `model_gap_expander_min_gap` 2.5 (1.0)
- `shell_outer_winding_idx` 135 (130)

**Inputs toggled**
- `input_use_fiber_directions` True (False)
- `input_use_gradient_magnitude` False (True)

**Loss weights**
- `loss_weight_dense_spacing` 50 (12) - winding-model relative loss in `winding_model` mode
- `loss_weight_dense_spacing_density` 16 (12) - winding-model density loss
- `loss_weight_dense_normals` 20 (100)
- `loss_weight_fiber_directions` 4 (0)
- `loss_weight_min_spacing` 10 (2)
- `loss_weight_abs_winding` 6 (5)
- `loss_weight_rel_winding` 4 (5)
- `loss_weight_patch_radius` 6 (8)
- `loss_weight_sym_dirichlet` 8 (10)
- `loss_weight_unattached_pcl_radius` 6 (2)
- `loss_start_patch_dt` 500000 (25000) - beyond total steps, so patch DT never switched on
- `loss_fiber_link_branch_probability` 0.15 (0.5)
- `dense_min_spacing_d_min_wv` 3 (6)
- `winding_model_relative_pair_delta` [3, 7] ([3, 15])

**PCLs / patches**
- `pcl_fiber_min_point_spacing` 5 (40)
- `pcl_unattached_pcl_min_point_spacing` 5 (16)
- `pcl_link_window_points` 5 (1)
- `pcl_link_window_min_points` 3 (1)
- `pcl_stratified_pcl_sampling` False (True)
- `patch_sampling_area_exponent` 0.15 (0.5)

**Sample counts** (`sample_count_` prefix)
- `points_per_patch` 1500 (800)
- `patches_per_step` 512 (360)
- `regularisation_points` 32000 (4500)
- `minimum_spacing_independent_samples` 12000 (2000)
- `dense_normal_points` 96000 (60000)
- `fiber_direction_points` 96000 (60000)
- `winding_model_relative_pairs` 96000 (128000)
- `winding_model_density_pairs` 96000 (128000)
- `relative_winding_pcls` 387 (48)
- `unattached_pcls_per_step` 387 (84)
- `unattached_pcl_points_per_step` 48 (32)
- `absolute_winding_points_per_pcl` 8 (4)

## Atlas notes

- The inputs are published as the `spiral-dataset` of volume 20260411134726, revision
  20261019084150: https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/
- The dl.ash2txt.org folder `verified_patches_100226/` is published as `verified_patches/`.
- `checkpoint_autosave.ckpt` is the fitter's resumable checkpoint (villa `spiral-fitting`,
  checkpoint schema 2) after 41295 iterations, written 2026-09-26T04:36:43Z, a few minutes before
  this mesh was exported. Its `model_state_sha256` is
  `ae51258636eec321cdc924a68d840378b58d449e4d00cb44a4a0852b48ed9796`. It is a PyTorch archive
  containing pickled Python objects (including NumPy RNG state): only load a trusted copy.
- The checkpoint's input manifest additionally lists `fiber_directions.npz`, `patch-normals`
  (published as `patch_normals/`) and `same_windings.json`. Its lasagna normal inputs are
  `las_008_nx` / `las_008_ny` (published as `lasagna_inputs/las_008_nx.ome.zarr.respool_g4_pair/`),
  not the grad_mag link above, consistent with `input_use_gradient_magnitude` False.
- The `fibers` input on Hugging Face is not part of the atlas spiral dataset.
- The settings above match the configuration stored in the checkpoint. Two further settings differ
  from the defaults: `input_use_pcl_drawn_control_points` False (True) and `loss_start_track_dt`
  None (25000), i.e. track DT never switched on. The checkpoint additionally holds 85 settings of
  a newer, unreleased fitter version whose defaults could not be checked; the complete
  configuration is the checkpoint's `resolved_config`.
