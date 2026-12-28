# Our winding constraints in the team's spiral fit

Question: do the constraints of `foliation-pcl` (`relative_windings.json`, one collection per ray from the axis) make the team's spiral
fit ([villa `spiral-fitting`](https://github.com/ScrollPrize/villa/tree/main/spiral-fitting)) better? File and line numbers below are villa
commit `c8f4980` (26 December 2026).

## 1. Running the fit without a GPU

It runs on a CPU. What was checked here (4 cores, 15 GB, no GPU):

- `FIT_SPIRAL_DEVICE=cpu` is supported: without CUDA the fit uses MPS and else the CPU; the Triton kernels are CUDA only, so the CPU
  takes the PyTorch paths and the CUDA startup check is skipped (`spiral-fitting/README.md`, "Running without CUDA"; `devices.py`). The
  tutorial still says a GPU is needed (`scrollprize.org/docs/38_tutorial_spiral.md`, "How to run it").
- Python >= 3.14 and torch >= 2.11, < 2.13 (`pyproject.toml`). Python 3.14.6 came from `uv python install`; torch 2.12.1+cpu from
  `download.pytorch.org/whl/cpu` (751 MB installed, against several GB for the CUDA build); the other dependencies from PyPI
  (environment 1.7 GB). Three C++ packages build from the repository: `vc_reader`, `vc_object_store` (about 18 minutes with one compile
  job) and `vc_spiral`. Triton is not needed.
- Two workarounds on Ubuntu 24.04: `libopencv-core-dev` ships no CMake config (give a stub with `-DOpenCV_DIR`, as
  `dev/realuse.sh` writes), and the Python module needed `LD_LIBRARY_PATH=<venv>/lib/python3.14/site-packages/lib` to find
  `libvc_reader_native.so` (installed with `uv pip install -e`, not `uv sync`).
- The team's own tests that need no data (devices, config, object-store inputs, materialise, fibres, overlaps, startup, winding pairs,
  unwrap, supervision, PCL sampling): 155 passed, 7 skipped, 30 s.

The inputs for a short range are small. The published spiral dataset is also in the team's open-data bucket
(`s3://vesuvius-challenge-open-data/PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/`; the generation 19
fit's `FIT_NOTES.md` points there). For z 8704-9088: 1.5 GB (1909 of 22,564 verified patches, 0.6 GB; the lasagna normals cut to the
range, 0.38 GB; winding inference 0.18 GB; fibres 0.3 GB; outer shell). Tracks (34 GB and more) are off by default
(`input_use_tracks`, `config.py:537`) and generation 19 did not use them.

## 2. Running the comparison on a GPU

The team's docs give no memory figure. They say a whole-scroll fit needs "a lot of GPU memory and time" and that "a ~1,000-slice range
is a good first run on a smaller GPU" (tutorial, "The fit configuration"). Generation 19, the whole scroll, ran on an RTX 5090 (32 GB;
its `FIT_NOTES.md`). Others report windows like ours on 8 to 12 GB cards (curlwind: 256 slices without patches, about 2.3 GiB;
winding-ruler: 1,000 slices on an RTX 5070, 12 GB). Those are their claims, not measured here. A 24 GB card (RTX 4090), 64 GB of RAM and
100 GB of disk leaves room.

```sh
# Ubuntu 24.04, NVIDIA driver for CUDA 12.8
sudo apt-get install -y build-essential cmake ninja-build pkg-config git libboost-dev libconcurrentqueue-dev nlohmann-json3-dev \
  libsqlite3-dev libssl-dev libcurl4-openssl-dev zlib1g-dev libblosc-dev libblosc2-dev liblz4-dev libzstd-dev libopencv-dev \
  libtiff-dev libpng-dev libjpeg-dev python3-dev            # spiral-fitting/README.md, "Creating the Spiral Python environment"
git clone https://github.com/ScrollPrize/villa && git -C villa checkout c8f498097390750cf514c4029281f332ed863a15
(cd villa/spiral-fitting && uv sync)                        # Python 3.14, torch from the CUDA 12.8 index
cmake -S villa/vc_object_store -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j8   # vc_object_ingest
```

Data (from the tutorial; the same files are in the open-data bucket under the path in section 1, and `s5cmd` or `aws s3 cp
--no-sign-request` is faster):

```sh
rclone copy :http: ./paris4 --http-url https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/ --transfers 32 -P \
  --include "verified_patches/**" --include "outer_shell/**" --include "winding_inference/**" --include "eval_fibers/**" \
  --include "umbilicus.json" --include "lasagna_inputs/las_008_nx.ome.zarr.respool_g4_pair/**"      # about 13 GB
```

`verified_patches` on dl.ash2txt.org may be the folder `verified_patches_100226/` (`FIT_NOTES.md`). The lasagna folder is a packed
pool, not a zarr: put it at `cache/lasagna/s1slab/normals_g4/` and give the fit this document as `lasagna.manifest`:
`{"format": "spiral-lasagna-source", "version": 1, "identity": "s1slab", "location": "local", "group": "4", "stores":
{"normal_x": "nx", "normal_y": "ny"}}`. Input manifest:

```json
{"schema_version": 1, "volume_uuid": "s1-reference",
 "scroll": {"name": "PHercParis4", "voxel_size_um": 9.6, "spiral_outward_sense": "CW", "lasagna_scale": 4},
 "umbilicus": {"path": "umbilicus.json"}, "lasagna": {"manifest": "lasagna-s1slab.json"}, "winding_inference": "winding_inference"}
```

Do **not** ingest `relative_windings.json`, `same_windings.json` or `abs_winding.json`: they are what the fits are scored on. Then:

```sh
NS=6f1c0b9e-5a57-4f7e-9a0e-3a1d2c4b5e6f
ing() { build/bin/vc_object_ingest --db base.vcobj --author me --derive-uuids $NS --volume-uuid s1-reference "$@"; }
ing --scale-factor 1 $(for p in paris4/verified_patches/*/; do printf ' --surface %s' "${p%/}"; done)
ing --scale-factor 4 --drop-dangling-branches --fiber fibers_plain    # eval_fibers without their vc_open_data_* keys, see below
ing --scale-factor 1 --tag spiral-outer-shell --surface paris4/outer_shell
cp base.vcobj ours.vcobj
build/bin/vc_object_ingest --db ours.vcobj --author me --derive-uuids $NS --volume-uuid s1-reference --scale-factor 1 \
  --point-collections pcl/relative_windings.json                     # written by foliation-pcl
```

The ingest refuses the published fibres beside `--volume-uuid s1-reference` ("geometry coordinate conflict: volume_uuid"), since each
names its volume; deleting the keys that start with `vc_open_data` from a copy of each file gets past it.

The constraints:

```sh
foliation-pcl out8320 pcl --umbilicus umbilicus.json --hand 1   # out9984 for the other height
```

| height | surfaces | collections | points | sha256 of `relative_windings.json` |
|---|---|---|---|---|
| z 8320-9088 | the 0.5.0 run of that height | 4,997 | 39,878 | `ca4e01cb3958e94fab19db5eb1dfb01e63a3de22e3d8b426686c29f6af39cecc` |
| z 9984-10752 | the 0.5.0 run of that height | 4,409 | 36,441 | `3a9921800317ec452467f06e8f4b0390d091ee73ccb3b3fa5b475e644d05a271` |

The fits, at the team's defaults. **The weights are fixed here, before any score:** `loss_weight_rel_winding` 5 (`config.py:632`, the
team's default for relative-winding collections whose points attach to patches) and `loss_weight_unattached_pcl_radius` 2
(`config.py:634`, for collections that lie off the patches). Choosing nothing is the point: neither was picked from a score.

```sh
# 30,000 steps (config.py:448), seeds 1 and 2; same for base.vcobj and ours.vcobj, one output folder each
for s in 1 2; do for arm in base ours; do
  cp $arm.vcobj run_$arm$s.vcobj
  FIT_SPIRAL_OUT_DIR=$PWD/out_$arm$s FIT_SPIRAL_CONFIG_OVERRIDES='{"z_begin":8320,"z_end":9088,"optimizer_random_seed":'$s',
    "input_use_gradient_magnitude":false}' villa/spiral-fitting/.venv/bin/python villa/spiral-fitting/fit_spiral.py \
    --inputs inputs.json --object-store $PWD/run_$arm$s.vcobj --cache $PWD/cache
done; done
python bench/spiralfit.py ROOT/paris4 8320 9088 base=out_base1/.../meshes/fitted_* ours=out_ours1/.../meshes/fitted_* \
  --patches paris4/verified_patches --out scores.json
```

For the other development height use `z_begin` 9984, `z_end` 10752 and its file. For a range where the team's hand points are dense and
neither program was tuned, any range can be taken: count the steps in `relative_windings.json` first and write the range down before
running. `ROOT/paris4` is the folder `bench/winding.py PHercParis4` downloads.

What to measure (`bench/spiralfit.py` does all of it): hand-made segments, share of points with the right winding, one offset per
segment, on the points both fits cover; steps of the hand-placed points, "n wraps apart" and "same wrap"; each fit's coverage; the
segments again on points over 3 voxels from every verified patch (39% of segment points in z 8704-9088 lie on a patch the fit is
given); and the differences between seeds, without which a difference between arms means little. The script reads the fit's per-winding
`tifxyz` meshes and applies the rules `bench/winding.py` applies to the team's published fit (nearest vertex within 20 voxels).

## 3. What others measured with constraints in this fitter

Read from their repositories on 27 December 2026; nothing was run here. Numbers are theirs and their measures differ, so rows do not
compare with each other.

| who (commit) | constraints given to the fit | scroll, slices, steps, settings | what they report | verdict |
|---|---|---|---|---|
| turncount (`2d9e18d`) | lines from the axis outward with turn numbers, about 2,200 on the slab | Scroll 1, z 15200-15600, 2,000 steps on a CPU, tracks + normals + `grad_mag`, **no** verified patches; unattached weight 20 (not 2), 100 per step (not 4), spacing 0, DT off; seeds 1, 2 (`README.md:18-40`, `eval/fit/settings.toml`) | share of 2,429 hand label pairs right: plain 20.0/19.5%, plain rescaled 50.0/49.7%, ray counting 35.9/37.5%, **lines 74.9/73.3%** | helped; they say that with villa's default settings "constraints hardly count" (`eval/fit/README.md:85`) and chose the weight and line count on z 8600-9000 (`:119`) |
| vesuvius-wraps (`0f59e3b`) | a `winding_inference` store exported from its wrap numbers (not point collections) | Scroll 1, z 8256-9152, 10,000 steps, no patches or points (`README.md:100-118`) | wraps between any two hand points right: `grad_mag` 44.0%, team's network 49.9%, **theirs 69.3%**; neighbours 92.8 / 93.4 / 95.2%; on patches 35.8 / 49.5 / 47.4% | helped over many wraps; tie with the network on single sheets |
| windcon (`f8f2041`) | traced same-winding paths and relative pairs | Scroll 1, z 9900-10900, 30,000 steps (`README.md:207-232`), villa `5a4388f` | with every human input the paths did not help (held-out arcs 74.9% without, 73.4% with chains, `:339-350`); without human data they helped (patch area 19.4 to 28.6%, `:322`); with villa's tracks on, chains hurt (curated area 60 to 43%, `:53-59`) | mixed |
| curlwind (`cc280fc`) | relative-winding rays as a `winding_inference` store | Scroll 1, z 15308-15564, no patches or points, 10,000 (3 seeds) and 30,000 steps (`README.md:19-56`) | 30,000 steps, one seed, mean error in wraps: **`grad_mag` 0.837**, team's network 1.322, theirs 1.541; exact 42.65 / 34.95 / 42.86% | mixed: the density baseline had the lowest error |
| winding-ruler (`2d34dcb`) | human collections (a); three automatic generators (b) | Scroll 1, z 8000-9000 and 10000-11000, 30,000 steps, two seeds (`docs/SUBMISSION_winding_evidence.md:104-180`) | human: +3 to +5 points where patches are thin, nothing where dense; automatic: 45.4, 43.0, 52.0 against 73.7 without | human helped a little; automatic hurt |

Two things follow for our constraints. With the defaults an unattached collection weighs 2 and is drawn 84 times per step per 9,500
slices (turncount's point; `config.py:509`, `:634`); points closer than 16 voxels along a collection are dropped
(`config.py:556`, `spiral_helpers.py`), and our neighbouring wraps are often about that close. The team's own generation 19 used 6, 387
and 5 instead (`FIT_NOTES.md`). And winding-ruler's and windcon's findings say that next to verified patches, more constraints add
little or hurt: the fair test is the one with patches in, which is what section 4 runs.


## 4. Pre-registered CPU fit comparison

Both fits used Scroll 1 z [8704, 9088), seed 1, 6,000 steps and the same verified patches. The two stores differ by the foliation point collections. Relative-winding and unattached-radius weights were fixed at 5 and 2 before scoring. The reference point collections were held out of both inputs. The archived fit manifests agree on the 1,909 candidate patches, whose geometry was retrieved from the published S3 revision. The fit materialized 1,587 patches in the window. The unspliced comparison is primary.

| Score | Unspliced base | Unspliced + constraints | Spliced base | Spliced + constraints |
|---|---:|---:|---:|---:|
| Hand-made segments, exact on common coverage | 57.62% | 63.25% | 58.29% | 64.00% |
| Hand-made segments, within one on common coverage | 90.19% | 93.94% | 90.22% | 93.97% |
| Hand-made segments, exact on common coverage over 3 voxels from patches | 51.34% | 57.11% | 51.63% | 57.54% |
| Hand-made segments, each fit's own coverage | 97.29% | 96.10% | 97.29% | 96.11% |
| Hand-placed relative steps, common coverage (208 steps) | 69.71% | 75.00% | 73.56% | 75.48% |
| Hand-placed same-wrap steps, common coverage (391 unspliced, 393 spliced) | 93.86% | 91.56% | 94.15% | 92.37% |

The unspliced common segment comparison has 870,810 points, including 536,587 over 3 voxels from verified patches. With splicing, the counts are 870,876 and 536,346. Exact agreement improves on the common segment points, including away from the patches. Relative-step accuracy also rises. Same-wrap accuracy and overall segment coverage fall. The unspliced rerun reproduced the score JSON byte for byte. The fit comparison is from one seed and one short development-region window. [Unspliced scores](../bench/spiralfit_z8704_unspliced.json) and [spliced scores](../bench/spiralfit_z8704_spliced.json).

Turncount and vesuvius-wraps reported better relative pair scores with their own evidence. Windcon reported gains in some input configurations and losses in others. Curlwind's dense gradient-magnitude baseline had the lowest mean winding error in its 30,000-step test. Winding-ruler reported losses from three automatic generators. The settings, regions and measures in section 3 differ from this test, so the reported numbers do not establish a ranking across methods.
