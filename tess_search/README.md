# TESS search for transiting giant planets around faint northern stars

Updated 2027-01-02. Everything listed is a **candidate, not a planet**. None has a mass measurement, and a brown dwarf or very small star is about the same size as a giant planet.

| | |
|---|---|
| Stars processed | 740,215 (K4 and later dwarfs, RP 13.4-16, ecliptic latitude above 5 degrees) |
| Stars with enough data to search | 715,008 |
| Signals checked in the raw images | 1,273 |
| Candidates with no earlier report found | 18 (11 stronger, 7 weaker) |

## Files

- `results/candidates.csv`: the 18 candidates.
- `results/eclipsing_binaries.csv`: eclipsing and likely eclipsing binaries. These were not all checked for earlier reports.
- `results/vetted_signals.csv`: all 1,273 signals and the verdict on each.
- `results/stars_searched.parquet`: Gaia DR3 and TIC numbers of every star searched.
- `results/plots/`: folded raw-image light curves with transit fits.
- `code/`: sample, search, vetting, fits and catalogue look-ups.

## Checks

Each candidate passed: repeat detection in raw full-frame images, odd/even depths, a secondary-eclipse scan, location of the dimming star, a transit fit using the star's density, and Gaia checks for companions. Gaia velocities for stars this faint are too noisy to rule out a small stellar companion.

TIC 468874215 is in VSX as a variable star of unknown type; the other 17 are not in VSX.

"No earlier report found" covers the TOI, CTOI, confirmed-planet, Villanova and VSX lists, ExoFOP, SIMBAD, about 9,300 Zenodo files and 646 GitHub repositories.

## Limits

- VizieR was unavailable, so its catalogues were not checked.
- 646 public GitHub repositories were searched by star number and sky position. Twelve more could not be downloaded, and 12 tables in `carldr/tess-transiting-planet-search` are in storage that could not be reached.
- Zenodo images, numerical array files, AutoTTV light-curve archives and large records unlikely to list candidates were skipped, and three restricted files were refused. New lists appear almost daily, so this is only current to 2027-01-02.
- Nine of the first 27 candidates were removed after these searches; the reason for each is in `vetted_signals.csv`.
- Recovery test: 14 of 19 confirmed planets in the sample. Injected 0.6-1.2 Jupiter-radius planets were recovered 76-100% of the time below 3 days, falling to 39% at 25-60 days.
