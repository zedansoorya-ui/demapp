"""Two/three-event signals: shared event times on the same chip, and raw-image check of each predicted transit."""
import sys;sys.path.insert(0,'code');import pandas as pd,numpy as np,coinc,screen,cut
from concurrent.futures import ProcessPoolExecutor
A=pd.read_parquet('cat/all.parquet')
def one(r):
    a=AI.loc[r['gaia']]
    try: L,out,D=cut.report(f"TIC {r['tic']}",a.ra,a.dec,r['tmag'],r['P'],r['t0'],r['dur'],set(list(range(14,27))+list(range(40,54))))
    except Exception as e: L=f"TIC {r['tic']} {e!r}"
    return L
AI=A.set_index('source_id')[['ra','dec']]
if __name__=='__main__':
    R=screen.load();x=pd.read_parquet('pass.parquet');x=x[(x.ntr<=3)];x=coinc.add(R,x,A);x['gaia']=x.gaia.astype('int64')
    print(x[['tic','P','dur','dep','ntr','mes','co_n','co_frac']].round(4).to_string());x.to_parquet('pass2.parquet')
