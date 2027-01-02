"""How many other stars on the same sector/chip have an event within 0.25 d of this candidate's transits?"""
import numpy as np,pandas as pd
def add(R,x,A):
    C=[c for c in A if c[0]=='s' and c[1:].isdigit()];E=pd.concat([R[['gaia',f'ev{i}_t',f'ev{i}_snr',f'ev{i}_dep']].set_axis(['gaia','t','snr','dep'],axis=1) for i in range(4)]);E=E[E.snr>5]
    V=A.set_index('source_id')[C];E=E.join(V,on='gaia');o=[]
    for r in x.itertuples():
        v=V.loc[r.gaia];n=np.arange(-400,401);T=r.t0+n*r.P;best=0;tot=[]
        for c in C:
            if v[c]==0: continue
            q=E[E[c]==v[c]]; tt=q.t[q.gaia!=r.gaia].values;N=(V.loc[R.gaia,c]==v[c]).sum()
            if not len(tt): continue
            # rate of events per star per 0.5 d near each predicted transit, vs the average for that chip
            lo,hi=np.percentile(tt,[0,100]);
            for z in T[(T>1680)&(T<2780)]:
                k=(abs(tt-z)<.25).sum()
                if k: tot.append((k,k/max(N,1)))
        o.append((max([k for k,_ in tot],default=0),max([f for _,f in tot],default=0)))
    x=x.copy();x['co_n'],x['co_frac']=zip(*o) if o else ((),());return x
