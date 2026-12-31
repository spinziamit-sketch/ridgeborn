#!/bin/sh
# usage: build_all.sh NAME RAW_DIR   (after the download); everything between the raw data and web/resorts/ID
set -e; cd "$(dirname "$0")/.."; export RESORT="$PWD/tools/resorts/$1.json"; R=$2; O=$R/out; export OUTDIR=$O; T=tools; mkdir -p $O; ID=$(python3 -c "import json,os;print(json.load(open(os.environ['RESORT']))['id'])")
python3 $T/build_resort.py $R $O; python3 $T/build_view.py $R $O base
python3 $T/build_mesh.py $R $O far
python3 $T/build_mesh.py $R $O far s & python3 $T/build_view.py $R $O mid & python3 $T/build_view.py $R $O out & wait
python3 $T/build_mesh.py $R $O out & python3 $T/build_view.py $R $O far & python3 $T/build_near.py $R $O bld & wait
python3 $T/build_near.py $R $O trees; python3 $T/build_tracks.py $O; python3 $T/pack.py $O web $ID; python3 $T/starts.py web/resorts/$ID; python3 $T/dodge.py web/resorts/$ID; python3 $T/join.py web/resorts/$ID; python3 $T/ground.py web/resorts/$ID; mkdir -p data/near/$ID; mv web/resorts/$ID/near.png data/near/$ID/; echo DONE; du -sh web/resorts/$ID
