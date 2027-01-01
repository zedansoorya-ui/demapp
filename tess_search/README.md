# Transit search of faint northern K/M dwarfs in public TESS data

Status: **running** (started 1 Jan 2027). Nothing here is a confirmed planet.

Run order: `gaia_sample.py` (Gaia DR3 sample) -> `get_wcs.py` -> `coverage.py` (sector coverage, ranking) -> compile `core.c`
(`gcc -O3 -march=native -ffast-math -shared -fPIC -o libcore.so core.c -lm`) -> `known.py`, `val.py` (recovery tests) -> `drive.py` (search) -> `screen.py` (vetting).

Data: TGLC light curves (sectors 14-26, 40-53) streamed from the public bucket `stpubdata`; no light curves are stored.
