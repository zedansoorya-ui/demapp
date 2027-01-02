"""Plot one candidate: full light curve, each transit, phase fold, odd/even, secondary region."""
import sys,numpy as np,pandas as pd;sys.path.insert(0,'code');import search,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
A=None
def rows(ids):
    global A
    if A is None: A=pd.read_parquet('cat/all.parquet')
    return A[A.source_id.isin(ids)]
def near(ids,n=40):
    """candidate plus nearby sample stars on the same chips, so that the chip ensemble is usable"""
    r=rows(ids);o=[r]
    for x in r.itertuples():
        q=A[(abs(A.dec-x.dec)<3)&(abs((A.ra-x.ra+180)%360-180)*np.cos(np.radians(x.dec))<3)&(A.nsec>=x.nsec*.6)];o.append(q.iloc[((q.ra-x.ra)**2+(q.dec-x.dec)**2).argsort()[:n]])
    return pd.concat(o).drop_duplicates('source_id')
def plot(L,c,fn):
    t,f,a,w,sec=(L[k] for k in('t','f','a','w','sec'));P,t0=c.P,c.t0;x=(t-t0+P/2)%P-P/2;E=np.round((t-t0)/P).astype(int)
    h=max(.35,c.dur/24*1.6);u=[e for e in np.unique(E[abs(x)<c.dur/48])];fig=plt.figure(figsize=(17,10));y=(1-1.7*c.dep,1+1.0*c.dep+2*c.sig)
    ax=fig.add_subplot(4,1,1);ax.plot(t,f,'k,');[ax.axvline(t0+e*P,color='r',lw=.5,alpha=.5) for e in u];ax.set_ylim(min(y[0],np.percentile(f,.1)),np.percentile(f,99.9));ax.set_title(f'TIC {c.tic}  Gaia {c.gaia}  T={c.tmag:.2f} R={c.R:.2f} P={P:.4f} dur={c.dur:.1f}h depth={c.dep:.4f} (ap {c.dep_ap:.4f}) Rp={c.Rp:.2f}RJ SNR={c.mes:.1f} n={c.ntr:.0f} {getattr(c,"name_k","") or ""}')
    for i,e in enumerate(u[:12]):
        ax=fig.add_subplot(4,6,7+i);m=(E==e)&(abs(x)<max(1,2.5*h));ax.plot(x[m],f[m],'k.',ms=4);ax.plot(x[m],a[m],'c.',ms=2);ax.set_ylim(*y);ax.axhline(1-c.dep,color='r',lw=.5);ax.set_title(f'E{e} {t0+e*P:.2f} s{sec[m][0] if m.any() else ""}',fontsize=7)
    b=lambda q,y_,n:(np.array([q[(q>=l)&(q<l+n)].mean() if ((q>=l)&(q<l+n)).any() else np.nan for l in np.arange(-3*h,3*h,n)]),np.array([np.average(y_[0][(q>=l)&(q<l+n)],weights=y_[1][(q>=l)&(q<l+n)]) if ((q>=l)&(q<l+n)).any() else np.nan for l in np.arange(-3*h,3*h,n)]))
    for k,(m,n) in enumerate(((np.ones(len(x),bool),'all'),(E%2==0,'even'),(E%2==1,'odd'))):
        ax=fig.add_subplot(4,4,13+k);ax.plot(x[m],f[m],'.',color='.7',ms=2);ax.plot(*b(x[m],(f[m],w[m]),c.dur/24/5),'ro',ms=4);ax.set_xlim(-3*h,3*h);ax.set_ylim(*y);ax.axhline(1-c.dep,color='b',lw=.5);ax.set_title(n,fontsize=8)
    ax=fig.add_subplot(4,4,16);ph=x/P;B=np.linspace(-.5,.5,max(int(min(P*24/c.dur*2,300)),10));i=np.digitize(ph,B);ax.plot(B,np.r_[[np.average(f[i==j],weights=w[i==j]) if (i==j).any() else np.nan for j in range(len(B))]],'k.-',ms=3,lw=.4);ax.set_title('whole orbit, binned',fontsize=8)
    plt.tight_layout();plt.savefig(fn,dpi=55);plt.close()
if __name__=='__main__':
    R=pd.read_parquet('pass.parquet').set_index('gaia',drop=False);ids=[int(i) for i in sys.argv[1:]];L,_,_=search.prep(near(ids));
    for g in ids: plot(L[g],R.loc[g],f'plots/{g}.png')
