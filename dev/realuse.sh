#!/usr/bin/env bash
# Load foliation's outputs with the Vesuvius team's own tools (github.com/ScrollPrize/villa), as recorded in the README:
#   1. every written surface with vc_reader's tifxyz reader, compared with the raw tif files;
#   2. surfaces and winding point collections into an object store with vc_object_ingest, the input stage of
#      spiral-fitting's fit_spiral.py (--object-store), then linked with vc_object_links --link-pcl-surfaces.
# Usage: dev/realuse.sh SURFACES PCL_FOLDER VOLUME_ID WORK
#   SURFACES   folder written by foliation-scroll
#   PCL_FOLDER folder written by foliation-pcl (relative_windings.json)
#   VOLUME_ID  coordinate frame name for the store, e.g. the prediction's volume id
#   WORK       empty folder for the clone, the builds and the store
# Needs on Ubuntu 24.04: build-essential cmake pkg-config python3-venv libcurl4-openssl-dev libsqlite3-dev
#   nlohmann-json3-dev libblosc-dev libblosc2-dev liblz4-dev libzstd-dev libtiff-dev libpng-dev libjpeg-dev
#   libboost-dev libconcurrentqueue-dev libopencv-core-dev libssl-dev libomp-dev
set -euo pipefail
SURF=$(realpath "$1"); PCL=$(realpath "$2"); VOL=$3; W=$(realpath "$4")
mkdir -p "$W" && cd "$W"
[ -d villa ] || git clone -q --depth 1 --filter=blob:none --sparse https://github.com/ScrollPrize/villa villa
git -C villa sparse-checkout set --no-cone '/*.md' '/vc_reader/' '/vc_object_store/' '/lasagna/tifxyz_format.md'

# 1. vc_reader (Python package with the C++ reader)
[ -d vcr ] || python3 -m venv vcr
vcr/bin/pip install -q numpy tifffile
CMAKE_BUILD_PARALLEL_LEVEL=2 vcr/bin/pip install -q ./villa/vc_reader
cat > check_tifxyz.py <<'EOF'
import sys, glob, os
import numpy as np, tifffile
from vc_reader import tifxyz
n = bad = 0
for d in sorted(glob.glob(os.path.join(sys.argv[1], 'w*_*'))):
    s = tifxyz.read(d, mask=False)
    xyz, valid = np.asarray(s.xyz), np.asarray(s.valid)
    raw = np.stack([tifffile.imread(f'{d}/{c}.tif') for c in 'xyz'], -1)
    ok = raw[..., 2] > 0
    n += 1
    bad += not (valid.shape == ok.shape and (valid == ok).all() and np.allclose(xyz[valid], raw[ok]))
    tifxyz.read_metadata(d)
print('surfaces', n, 'read back differently', bad)
EOF
(cd /tmp && "$W/vcr/bin/python" -I "$W/check_tifxyz.py" "$SURF")

# 2. vc_object_ingest and vc_object_links (Ubuntu's OpenCV core ships no CMake config: give it a small one)
mkdir -p cv build
cat > cv/OpenCVConfig.cmake <<'EOF'
if(NOT TARGET opencv_core)
  add_library(opencv_core SHARED IMPORTED)
  set_target_properties(opencv_core PROPERTIES IMPORTED_LOCATION /usr/lib/x86_64-linux-gnu/libopencv_core.so
                        INTERFACE_INCLUDE_DIRECTORIES /usr/include/opencv4)
endif()
set(OpenCV_FOUND TRUE)
set(OpenCV_LIBS opencv_core)
set(OpenCV_INCLUDE_DIRS /usr/include/opencv4)
EOF
cmake -S villa/vc_object_store -B build -DOpenCV_DIR="$W/cv" -DCMAKE_BUILD_TYPE=Release \
  -DVC_OBJECT_STORE_BUILD_TESTS=OFF -DVC_OBJECT_STORE_BUILD_SERVER=OFF -DVC_OBJECT_STORE_BUILD_PYTHON=OFF > cmake.log
make -C build -j2 vc_object_ingest vc_object_links_cli > make.log
rm -f store.vcobj
NS=$(python3 -c 'import uuid; print(uuid.uuid4())')
build/bin/vc_object_ingest --db store.vcobj --author foliation --derive-uuids "$NS" --volume-uuid "$VOL" --scale-factor 1 \
  --no-progress --surface "$SURF" --point-collections "$PCL/relative_windings.json"
build/bin/vc_object_links --db store.vcobj --author foliation --no-progress --link-pcl-surfaces
