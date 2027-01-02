#!/bin/sh
# usage: build_all.sh ID RAW_DIR PARK_DIR   (after the download); everything between the raw data and web/resorts/ID. Needs about 6 GB of memory and 5 minutes on 4 cores.
set -e; cd "$(dirname "$0")/.."; export RESORT="$PWD/tools/resorts/$1.json"; R=$2; O=$R/out; export OUTDIR=$O; T=tools; D=web/resorts/$1; mkdir -p $O
python3 $T/build_resort.py $R $O; python3 $T/build_view.py $R $O base; python3 $T/build_mesh.py $R $O far
(python3 $T/build_mesh.py $R $O far s; python3 $T/build_near.py $R $O bld) & (python3 $T/build_view.py $R $O mid; python3 $T/build_view.py $R $O out) & wait
(python3 $T/build_mesh.py $R $O out; python3 $T/build_near.py $R $O trees; python3 $T/build_tracks.py $O) & python3 $T/build_view.py $R $O far & wait
python3 $T/pack.py $O web $1; for k in starts dodge join ground; do python3 $T/$k.py $D; done; mkdir -p data/near/$1; mv $D/near.png data/near/$1/
python3 $T/sun.py $D $R/pan/H5.npy; python3 $T/parks.py $3 $1; python3 $T/carpets.py $3 $1; python3 $T/join.py $D; echo BUILT $1; du -sh $D
