import sys,numpy as np,pandas as pd;sys.path.insert(0,'code');import search
mode,part,N=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
C=[f's{s}' for s in search.SEC]
def alias(p,P):
    for a in(1,2,3,4,5,1/2,1/3,1/4,1/5,2/3,3/2):
        if abs(p/P/a-1)<.004: return a
    return 0
if mode=='known':
    k=pd.read_parquet('cat/known.parquet');k=k[(k[C]>0).sum(axis=1)>0];k=k[(k.dep>.008)&(k.P>0)].sort_values('sep').drop_duplicates('source_id').iloc[part::N]
    R,i=search.run(k.drop_duplicates('source_id'));m=k.merge(R,left_on='source_id',right_on='gaia',suffixes=('_cat',''))
    m['alias']=[alias(a,b) for a,b in zip(m.P,m.P_cat)]
else:
    d=pd.read_parquet('cat/all.parquet');d=d[(d[C]>0).sum(axis=1)>0];d=d[d.snr1*np.sqrt(d.nsec)>12].sort_values('source_id')
    # compact blocks so that the chip ensemble works as in the real run
    r=np.random.default_rng(100+part);j=r.integers(0,len(d)-400);d=d.iloc[j:j+400].sample(140,random_state=1) 
    inj={}
    for s in d.itertuples():
        P=np.exp(r.uniform(np.log(1.2),np.log(60)));Rp=r.uniform(.6,1.2);b=r.uniform(0,.8);M=s.R
        aR=4.208*(M/s.R**3)**(1/3)*P**(2/3);kk=.1005*Rp/s.R;T=P/np.pi*np.arcsin(min(1,np.sqrt((1+kk)**2-b*b)/aR))
        inj[s.source_id]=dict(P=P,t0=1683+r.uniform(0,P),dep=min(kk**2,.5),T14=T,Rp=Rp,b=b)
    R,i=search.run(d,inj);I=pd.DataFrame(inj).T.add_suffix('_inj');I['gaia']=I.index
    m=R.merge(I,on='gaia').merge(d[['source_id','R','rp']],left_on='gaia',right_on='source_id');m['alias']=[alias(a,b) for a,b in zip(m.P,m.P_inj)]
    dt=(m.ev0_t-m.t0_inj+m.P_inj/2)%m.P_inj-m.P_inj/2;m['tid']=[i for i in range(len(m))];m['evhit']=abs(dt)<.15
m.to_parquet(f'val/{mode}_{part}.parquet');print(mode,part,i,flush=True)
