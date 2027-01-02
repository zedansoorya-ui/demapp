import sys,time;sys.path.insert(0,'code');import cut,pandas as pd
T=dict(k5205=(1,),)
A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id');R=pd.read_parquet('pass.parquet').set_index('gaia')
S=set(list(range(14,27))+list(range(40,54)))
for g in map(int,sys.argv[1:]):
    t=time.time();r=R.loc[g];a=A.loc[g];print(cut.report(f'TIC {r.tic}',a.ra,a.dec,r.tmag,r.P,r.t0,r.dur,S)[0],f'[{time.time()-t:.0f}s]',flush=True)
