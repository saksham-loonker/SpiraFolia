set -x
date -u
cd /tmp/claude-0/s/754604028403/scratchpad/r2/B
export UV_PYTHON_INSTALL_DIR=$PWD/uvpy UV_CACHE_DIR=$PWD/uvcache CMAKE_BUILD_PARALLEL_LEVEL=1 MAKEFLAGS=-j1 OMP_NUM_THREADS=2
export CMAKE_ARGS=-DOpenCV_DIR=/tmp/claude-0/s/754604028403/scratchpad/cvstub
for p in vc_object_store; do
  date -u
  uv pip install --python venv/bin/python --no-deps --no-build-isolation -e villa/$p || echo FAIL $p
done
date -u
