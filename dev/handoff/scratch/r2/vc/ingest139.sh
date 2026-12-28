#!/bin/bash
# usage: ingest.sh SURF PCL TAG
S=/tmp/claude-0/s/754604028403/scratchpad; B=$S/vcosbuild/bin; cd $S/r2/vc
(cd /tmp && $S/vcrvenv/bin/python -I $S/r2/vc/check_tifxyz.py "$1")
rm -f store_$3.vcobj
$B/vc_object_ingest --db store_$3.vcobj --author foliation --derive-uuids $(cat $S/ingest/ns.txt) --volume-uuid PHerc0139 --scale-factor 1 --no-progress --surface "$1" --point-collections "$2/relative_windings.json" 2>&1 | tail -4
$B/vc_object_links --db store_$3.vcobj --author foliation --no-progress --link-pcl-surfaces 2>&1 | tail -3
rm -f store_$3.vcobj
