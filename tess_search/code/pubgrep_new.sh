#!/bin/bash
# exact search of every downloaded Zenodo file (zen/) for the numbers in ids_new.txt
grep -aoFwf ids_new.txt -r zen --exclude='*.zip' | sort -u > hits_plain_new.txt
ls zen/*.zip | xargs -P 1 -I{} sh -c 'python3 -I code/pre.py "{}" 2>/dev/null | grep -aoFwf ids_new.txt | sort -u | sed "s|^|{}:|"' > hits_zip_new.txt
