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
