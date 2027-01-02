"""Vet every screened signal from raw images; results appended to vet.jsonl (resumable)."""
import sys,os,json,time;sys.path.insert(0,'code');import numpy as np,pandas as pd,cut,who,screen
from concurrent.futures import ProcessPoolExecutor,as_completed
SEARCH=set(list(range(14,27))+list(range(40,54)))
def shared(R,x,A):
    """percentile of (events on the same chip within 0.25 d of this transit) among random times of the same sector"""
    C=[c for c in A if c[0]=='s' and c[1:].isdigit()];V=A.set_index('source_id')[C]
    E=pd.concat([R[['gaia',f'ev{i}_t',f'ev{i}_snr']].set_axis(['gaia','t','snr'],axis=1) for i in range(4)]);E=E[E.snr>5].join(V,on='gaia');o=[]
    for r in x.itertuples():
        v=V.loc[r.gaia];T=r.t0+np.arange(-400,401)*r.P;p=[]
        for c in C:
            if not v[c]: continue
            z=1683.4+(int(c[1:])-14)*27.0 # rough start, refined by data below
            q=np.sort(E.t[(E[c]==v[c])&(E.gaia!=r.gaia)].values);q=q[(q>z-25)&(q<z+40)]
            if len(q)<20: continue
            lo,hi=q[0],q[-1];g=np.arange(lo,hi,.1);n=np.searchsorted(q,g+.25)-np.searchsorted(q,g-.25)
            for t in T[(T>lo)&(T<hi)]: k=np.searchsorted(q,t+.25)-np.searchsorted(q,t-.25);p.append((n<k).mean())
        o.append(np.median(p) if p else np.nan)
    return o
def one(a):
    r,ra,dec=a;o=dict(gaia=str(r['gaia']),tic=int(r['tic']),P=r['P'],t0=r['t0'],shared=r['shared'],nev=int(r['ntr']));t=time.time()
    try:
        L,D=cut.check(ra,dec,r['tmag'],r['P'],r['t0'],max(r['dur'],1.),nw=2)
        for n,f in(('all',lambda s:True),('new',lambda s:s not in SEARCH)):
            q=[x for x in L if x['n'] and f(x['s'])]
            if q: w=np.array([x['err']**-2 for x in q]);d=np.array([x['dep'] for x in q]);m=(w*d).sum()/w.sum();o.update({n+'_dep':m,n+'_sn':m*w.sum()**.5,n+'_sec':len(q),n+'_ntr':sum(x['n'] for x in q),n+'_chi2':((d-m)**2*w).sum()/max(len(q)-1,1)})
        V=who.neigh(ra,dec);W=who.score(D,V[V.g<V.g[0]+5.5].reset_index(drop=True),r['tmag']) if D else None
        if W is not None:
            b=W.sort_values('dchi2');b=b[b.depth_needed<1.2] if (b.depth_needed<1.2).any() else b;o.update(target_dchi2=W.dchi2[0]-b.dchi2.iloc[0],best_sep=b.sep.iloc[0],next_dchi2=(b.dchi2[b.sep>1].min()-W.dchi2[0]) if (b.sep>1).any() else 999)
    except Exception as e: o['error']=repr(e)[:200]
    o['sec']=time.time()-t;return {k:(float(v) if isinstance(v,(np.floating,float)) else v) for k,v in o.items()}
if __name__=='__main__':
    R=screen.load();x,_=screen.screen(R);x=x[x['pass']].copy();A=pd.read_parquet('cat/all.parquet')
    done={json.loads(l)['gaia'] for l in open('vet.jsonl')} if os.path.exists('vet.jsonl') else set()
    x=x[~x.gaia.astype(str).isin(done)];x['shared']=shared(R,x,A);P=A.set_index('source_id')[['ra','dec']];print(len(x),'to vet',flush=True)
    lim=float(sys.argv[1]) if len(sys.argv)>1 else 1e9;T=time.time()
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv)>2 else 1) as e,open('vet.jsonl','a') as f:
        J=[e.submit(one,(r,*P.loc[r['gaia']])) for r in x.to_dict('records')]
        for j in as_completed(J): f.write(json.dumps(j.result())+'\n');f.flush()
    print('done',time.time()-T)
