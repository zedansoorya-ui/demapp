#!/bin/bash
# every 10 min: test SIMBAD and VizieR on CM Dra; when both answer, run the look-ups and stop
for i in $(seq 11); do
 s=$(curl -s -m 25 "https://simbad.cds.unistra.fr/simbad/sim-id?Ident=CM+Dra&output.format=ASCII" | grep -c "CM Dra")
 v=$(curl -s -m 25 "https://vizier.cds.unistra.fr/viz-bin/asu-tsv?-source=B/vsx/vsx&-c=248.58+57.16&-c.rs=60" | grep -c "CM Dra")
 echo "$(date -u +%H:%M) simbad=$s vizier=$v"
 if [ "$s" -gt 0 ] && [ "$v" -gt 0 ]; then ve/bin/python code/pubcheck.py 159888695 232979864 230006777 149363410 236982688 467361228 343622246; exit 0; fi
 sleep 600
done
echo STILL_DOWN
