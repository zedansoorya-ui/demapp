#!/bin/bash
# shallow, no checkout, one at a time; nothing from the repositories is run. Clones already scanned without a hit are removed.
cd ghr || exit 1
while read r; do d=${r//\//__}; grep -qx "ok $r" ../logs2/clone.txt && continue
 [ -n "$(find . -maxdepth 1 -name '*:*')" ] && exit 2
 GIT_TERMINAL_PROMPT=0 GIT_LFS_SKIP_SMUDGE=1 timeout 150 git clone -q --depth 1 --no-checkout https://github.com/$r $d </dev/null 2>>../logs2/clone_err.txt && echo "ok $r" || { echo "fail $r"; rm -rf "./$d"; }
 ../ve/bin/python - <<'P'
import json,os,shutil
T=set(open('../tgt.txt').read().split())
for l in open('../logs2/gh.jsonl'):
    r=json.loads(l);d=r['repo'].replace('/','__',1)
    if r['status']=='ok' and not any(h[0]!='ERR' for h in r['hits']) and os.path.isdir(d+'/.git'): shutil.rmtree(d)
P
done < ../ghlist.txt
