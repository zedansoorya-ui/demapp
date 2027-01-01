"""Transit-by-transit view from raw images: search +-w days around each prediction."""
import sys;sys.path.insert(0,'code');import cut,numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from concurrent.futures import ThreadPoolExecutor
def curves(ra,dec,tmag,P,t0,dur,win=1.2,secs=None):
    secs=secs or cut.sectors(ra,dec);fl=10**(-.4*(tmag-20.44));o=[]
    with ThreadPoolExecutor(6) as e:
        for s,R in e.map(lambda s:cut.reduce(ra,dec,s),secs):
            if R is None: continue
            t=R['t'];x=(t-t0+P/2)%P-P/2;f,_,_=cut.photometry(R);tr=cut.detrend(t,f,abs(x)<dur/48+.04,win);y=(f-tr)/fl;k=np.isfinite(y);o.append((s,t[k],y[k],1.4826*np.median(abs(y[k]-np.median(y[k])))))
    return o
def timing(o,P,t0,dur,w=.5):
    r=[]
    for s,t,y,sg in o:
        for e in range(int(np.floor((t[0]-t0)/P)),int(np.ceil((t[-1]-t0)/P))+1):
            c=t0+e*P;g=np.arange(c-w,c+w,.01);z=[(-y[abs(t-q)<dur/48].sum()/sg/max((abs(t-q)<dur/48).sum(),1)**.5,q) for q in g if (abs(t-q)<dur/48).sum()>=max(1,int(dur*2*.6))]
            if z: b=max(z);r.append((s,e,b[1],b[1]-c,b[0]))
    return pd.DataFrame(r,columns=['sec','E','t','oc','snr'])
if __name__=='__main__':
    R=pd.read_parquet('pass.parquet').set_index('gaia');A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id');g=int(sys.argv[1]);r=R.loc[g];a=A.loc[g]
    o=curves(a.ra,a.dec,r.tmag,r.P,r.t0,r.dur);T=timing(o,r.P,r.t0,max(r.dur,1.5));print(T.round(3).to_string())
    fig,ax=plt.subplots(3,6,figsize=(18,8));ax=ax.ravel()
    for q,(s,e,tt,oc,sn) in zip(ax,T.values):
        for s2,t,y,sg in o:
            if s2==s: m=abs(t-r.t0-e*r.P)<.8;q.plot(t[m]-r.t0-e*r.P,1+y[m],'k.');q.set_title(f's{int(s)} E{int(e)} oc{oc:.2f} {sn:.1f}');q.set_ylim(1-2*r.dep,1+1.5*r.dep)
    plt.tight_layout();plt.savefig(f'plots/ttv_{g}.png',dpi=50)
