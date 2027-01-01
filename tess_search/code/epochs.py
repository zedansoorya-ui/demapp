"""Per-sector and per-event transit depth scale (1 = mean model depth), using the saved fit."""
import sys;sys.path.insert(0,'code');import json,numpy as np,pandas as pd,fit
A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id');R=pd.read_parquet('pass.parquet').drop_duplicates('gaia').set_index('gaia')
for t in sys.argv[1:]:
    f=json.load(open(f'plots/fit_{t}.json'));g=int(f['gaia']);r=R.loc[g];a=A.loc[g];d=fit.data(a.ra,a.dec,r.tmag,f['P'],f['t0'],max(r.dur,1.));T,y,s,sec=d.T;X=sec-np.floor(sec);sec=np.floor(sec)
    rho=r.R**-2*10**f['log_rho_shift'];M=fit.model(T,f['P'],f['t0'],f['k'],f['b'],rho,X);E=np.round((T-f['t0'])/f['P'])
    def amp(k):
        v=(M[k]**2/s[k]**2).sum();return (M*y)[k].dot(s[k]**-2)/v,v**-.5
    print(t,'sectors',' '.join(f"{int(q)}:{amp(sec==q)[0]:.2f}±{amp(sec==q)[1]:.2f}" for q in np.unique(sec[M<0])))
    o=[amp(E==q) for q in np.unique(E[M<0])];o=[(q,)+z for q,z in zip(np.unique(E[M<0]),o) if z[1]<1];import itertools
    for nm,p in(("even",0),("odd",1)): w=np.array([z[1:] for z in o if int(z[0])%2==p]);print("  ",nm,"median %.2f +- %.2f n=%d"%(np.median(w[:,0]),1.25*1.4826*np.median(abs(w[:,0]-np.median(w[:,0])))/len(w)**.5,len(w)))
    if len(np.unique(E[M<0]))<25: print('  events',' '.join(f"{int(q)}:{amp(E==q)[0]:.2f}±{amp(E==q)[1]:.2f}" for q in np.unique(E[M<0])))
