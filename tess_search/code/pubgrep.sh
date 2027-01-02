#!/bin/bash
# exact search of every downloaded Zenodo file (zen/) for the numbers in ids.txt
grep -aoFwf ids.txt -r zen --exclude='*.zip' | sort -u > hits_plain.txt
ls zen/*.zip | xargs -P 2 -I{} sh -c 'python3 -I code/pre.py "{}" 2>/dev/null | grep -aoFwf ids.txt | sort -u | sed "s|^|{}:|"' > hits_zip.txt
