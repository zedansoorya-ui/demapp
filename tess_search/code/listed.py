"""Match screened signals to confirmed/TOI/CTOI/KOI lists by TIC number AND by position (60 arcsec, reported with distance)."""
import pandas as pd,numpy as np,sys
def listed(x):
    K=pd.read_parquet('cat/knownlist.parquet');o=[]
    T=pd.read_csv('cat/toi.csv');C=pd.read_csv('cat/ctoi.csv')
    for r in x.itertuples():
        t=int(r.tic);h=[f"TOI-{a.TOI} {a._2} P={a._3} byTIC" for a in T[T['TIC ID']==t][['TOI','TFOPWG Disposition','Period (days)']].itertuples()]
        h+=[f"CTOI-{a} byTIC" for a in C[C['TIC ID']==t]['CTOI']]
        d=np.hypot((K.ra-r.ra)*np.cos(np.radians(r.dec)),K.dec-r.dec)*3600
        for i in np.where(d<60)[0]: h.append(f"{K.name.iloc[i] if False else K['name'].iloc[i]} {K.disp.iloc[i]} P={K.P.iloc[i]:.4f} {d.iloc[i]:.1f}arcsec")
        o.append('; '.join(h))
    return o
if __name__=='__main__':
    x=pd.read_parquet('pass.parquet');x['listed']=listed(x);print(len(x));print(x[x.listed!=''][['tic','P','listed']].to_string(max_colwidth=200))
