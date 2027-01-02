#!/bin/sh
# usage: fetch_all.sh ID RAW_DIR   downloads everything a resort is built from, 2 to 3 GB (after tools/new_resort.py wrote tools/resorts/ID.json)
set -e; cd "$(dirname "$0")"; J=resorts/$1.json; R=$2; T=$(python3 -c "import json;c=json.load(open('$J'));print('fetch_world' if 'canopy' in c else 'fetch_ign' if c['epsg']==2154 else 'fetch_at')")
python3 $T.py $R $J photo & if [ $T = fetch_world ]; then python3 $T.py $R $J terrain; python3 $T.py $R $J surface; else python3 $T.py $R $J terrain & python3 $T.py $R $J surface; fi; wait
if [ $T = fetch_world ]; then T=fetch_at; fi; python3 $T.py $R $J houses & python3 fetch_ign.py $R $J sat & python3 fetch_ign.py $R $J sat40 & wait
python3 fill.py $R $J; echo FETCHED
