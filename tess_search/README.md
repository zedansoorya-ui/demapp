# TESS search for transiting giant planets around faint northern stars

Status: running. Results here are interim. Everything listed is a **candidate at most, not a planet**.

- `code/`: sample, search, vetting, transit fits, catalogue and publication lookups.
- `results/stars_searched.parquet`: Gaia DR3 and TIC numbers of every star searched so far.
- `results/vetted_signals.csv`: each signal checked in the raw full-frame images, with its status and any Zenodo record that mentions the star.
- `results/plots/`: folded raw-image light curves with transit fits.

"No earlier report found yet" means not in the TOI, CTOI, confirmed-planet, Villanova or VSX lists, nor in 5,173 Zenodo files from TESS planet and eclipsing-binary records, nor on ExoFOP (checked 2027-01-01). SIMBAD and VizieR were unavailable, and very large Zenodo files were not downloaded, so this is not proof that a signal is new.
