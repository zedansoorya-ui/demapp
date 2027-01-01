import sys;sys.path.insert(0,'code');from gaia_sample import job
d=job(sys.argv[2]);d.to_csv(sys.argv[1],index=False);print(sys.argv[1],len(d));print(d.head(3).to_string())
