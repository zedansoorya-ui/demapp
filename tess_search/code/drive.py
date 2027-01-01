"""Run the search over the sample in order of usefulness for long periods; resumable (one parquet per chunk)."""
import sys,os,json,time,numpy as np,pandas as pd;sys.path.insert(0,'code')
from multiprocessing import Pool
import search
C=[f's{s}' for s in search.SEC];N=1500
def plan():
    d=pd.read_parquet('cat/all.parquet');d['n']=(d[C]>0).sum(axis=1);q=d.snr1*np.sqrt(d.n)
    d['tier']=np.select([(d.n>=5)&(q>15),(d.n>=3)&(q>15),(d.n>=2)&(q>13)],[1,2,3],9)
    d=d[d.tier<9].sort_values(['tier','source_id']).reset_index(drop=True)
    d['chunk']=d.groupby('tier').cumcount()//N
    print(d.groupby('tier').agg(stars=('n','size'),files=('n','sum'),chunks=('chunk','nunique')).to_string(),'total',len(d),flush=True);return d
def go(a):
    t,c,x=a;f=f'out/t{t}_{c:04d}.parquet'
    if os.path.exists(f): return
    try:
        R,i=search.run(x);i.update(tier=t,chunk=c,T=time.time());R.to_parquet(f+'.tmp');os.rename(f+'.tmp',f)
        open('out/log.jsonl','a').write(json.dumps(i)+'\n')
    except Exception as e: open('out/err.log','a').write(f'{t} {c} {e!r}\n')
if __name__=='__main__':
    d=plan(); 
    if len(sys.argv)>1 and sys.argv[1]=='plan': sys.exit()
    J=[(t,c,x[['source_id']+C]) for (t,c),x in d.groupby(['tier','chunk'])];del d
    r=np.random.default_rng(0);J=[J[i] for t in(1,2,3) for i in r.permutation([k for k,j in enumerate(J) if j[0]==t])]
    with Pool(6,maxtasksperchild=10) as p: 
        for _ in p.imap_unordered(go,J): pass
    print('ALL DONE')
