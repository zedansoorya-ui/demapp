"""Transit fit to own raw-image photometry (30-min bins, exposure-smoothed batman model) plus odd/even, secondary and shape tests."""
import sys;sys.path.insert(0,'code');import cut,numpy as np,pandas as pd,batman,json
from scipy.optimize import minimize
from concurrent.futures import ThreadPoolExecutor
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
def data(ra,dec,tmag,P,t0,dur):
    fl=10**(-.4*(tmag-20.44));o=[]
    with ThreadPoolExecutor(4) as e:
        for s,R in e.map(lambda s:cut.reduce(ra,dec,s,10),cut.sectors(ra,dec)):
            if R is None: continue
            t=R['t'];x=(t-t0+P/2)%P-P/2;f,_,_=cut.photometry(R);y=(f-cut.detrend(t,f,abs(x)<dur/48+.05))/fl;k=np.isfinite(y)
            if k.sum()<200: continue
            sg=1.4826*np.median(abs(y[k]-np.median(y[k])));
            if sg<.02*10**(.3*(tmag-15))*.25: print('skip sector',s,sg);continue
            k&=(y<4*sg);o.append(np.c_[t[k],y[k],np.full(k.sum(),sg),np.full(k.sum(),s+R['exp'])])
    return np.vstack(o)
def model(t,P,t0,k,b,rho,X=None):
    if X is not None:
        o=np.zeros(len(t))
        for e in np.unique(np.round(X,4)): i=np.round(X,4)==e;o[i]=model1(t[i],P,t0,k,b,rho,e)
        return o
    return model1(t,P,t0,k,b,rho,1/144)
def model1(t,P,t0,k,b,rho,e):
    m=batman.TransitParams();m.t0=t0;m.per=P;m.rp=k;m.a=4.2083*(rho*P**2)**(1/3);m.inc=np.degrees(np.arccos(min(b/m.a,1)));m.ecc=0;m.w=90;m.u=[.3,.3];m.limb_dark='quadratic'
    return batman.TransitModel(m,t,supersample_factor=9,exp_time=e).light_curve(m)-1
def run(name,gaia,ra,dec,tmag,Rs,P,t0,dur):
    d=data(ra,dec,tmag,P,t0,dur);t,y,s,sec=d.T;X=sec-np.floor(sec);sec=np.floor(sec);E=np.round((t-t0)/P);x=t-t0-E*P;w=abs(x)<.35*min(1,P/2);Ms=Rs;rho=Ms/Rs**3
    T,Y,S,XX=t[w],y[w],s[w],X[w]
    def chi(p):
        dP,dt,k,b,lr=p
        if not(0<k<.9 and 0<=b<1+k and abs(lr)<1.5): return 1e9
        r=(Y-model(T,P+dP/1e4,t0+dt/10,k,b,rho*10**lr));r=r-np.average(r,weights=S**-2);return np.minimum((r/S)**2,16).sum()+(lr/.08)**2
    best=min((minimize(chi,(0,0,k0,b0,0),method='Nelder-Mead',options=dict(maxiter=1500,xatol=1e-4,fatol=.05)) for k0 in(np.sqrt(-np.median(Y[abs(x[w])<dur/60])),) for b0 in(.2,.7,.95)),key=lambda r:r.fun)
    free=best.fun;dP,dt,k,b,lr=best.x;P1,t1=P+dP/1e4,t0+dt/10;n0=len(Y);null=np.minimum((Y/S)**2,16).sum()
    # errors on k: profile in b
    G=[]
    for bb in np.arange(0,1.3,.05):
        r=minimize(lambda q:chi((dP,dt,q[0],bb,q[1])),(max(k,bb-.9 if bb>1 else k),lr),method='Nelder-Mead',options=dict(xatol=1e-4,fatol=.05));G.append((bb,r.x[0],r.fun))
    G=np.array(G);red=max(1,free/n0);L=np.exp(-.5*(G[:,2]-G[:,2].min())/red);L/=L.sum();km=(L*G[:,1]).sum();ks=np.sqrt((L*(G[:,1]-km)**2).sum());bm=(L*G[:,0]).sum();
    x=(t-t1+P1/2)%P1-P1/2;E=np.round((t-t1)/P1);M=model(t,P1,t1,k,b,rho*10**lr,X)
    def amp(sel): v=(M[sel]**2/s[sel]**2).sum();return ((M*y)[sel]/s[sel]**2).sum()/v,v**-.5
    ov=(M<0);o1,e1=amp(ov&(E%2==0));o2,e2=amp(ov&(E%2!=0))
    xs=(t-t1)%P1/P1;sec_=[]
    for ph in np.arange(.1,.9,.01):
        q=abs(xs-ph)*P1<dur/48; 
        if q.sum()>3: sec_.append((ph,-np.average(y[q],weights=s[q]**-2),(s[q]**-2).sum()**-.5))
    sec_=np.array(sec_);h=abs(sec_[:,0]-.5).argmin()
    sn=np.std(sec_[:,1]/sec_[:,2])
    a=4.2083*((rho)*P1**2)**(1/3)
    res=dict(k_lo=float(G[L>.15*L.max()][:,1].min()),k_hi=float(G[L>.15*L.max()][:,1].max()),b_lo=float(G[L>.15*L.max()][:,0].min()),b_hi=float(G[L>.15*L.max()][:,0].max()),tic=name,gaia=str(gaia),P=P1,t0=t1,k=k,b=b,k_marg=km,k_sig=ks,b_marg=bm,Rp_RJ=km*Rs/.10276,Rp_sig=Rs/.10276*np.hypot(ks,km*.04),log_rho_shift=lr,sn=np.sqrt(max(null-free,0)),chi2=free/n0,nsec=len(set(sec)),odd=o1,odde=e1,even=o2,evene=e2,oddeven_sig=abs(o1-o2)/np.hypot(e1,e2),sec05=sec_[h,1],sec05e=sec_[h,2]*max(1,sn),maxsec=(sec_[:,1]/sec_[:,2]).max()/max(1,sn),maxsec_ph=sec_[(sec_[:,1]/sec_[:,2]).argmax(),0],a_over_R=a)
    fig,ax=plt.subplots(1,2,figsize=(13,4));xx=(t-t1+P1/2)%P1-P1/2
    for q,rg,bn in((ax[0],P1/2,P1/150),(ax[1],.25,.02)):
        bb=np.arange(-rg,rg+bn,bn);i=np.digitize(xx,bb);c=[(bb[j-1]+bn/2,np.average(y[i==j],weights=s[i==j]**-2),(s[i==j]**-2).sum()**-.5) for j in range(1,len(bb)) if (i==j).sum()>1];c=np.array(c);q.errorbar(c[:,0]*24,1+c[:,1],c[:,2],fmt='k.',ms=4);z=np.linspace(-rg,rg,1500);q.plot(z*24,1+model(z+t1,P1,t1,k,b,rho*10**lr),'r');q.set_xlabel('hours from mid-transit')
    ax[0].set_ylabel('relative flux');ax[0].set_title(f'TIC {name}  P={P1:.5f} d');ax[1].set_title(f'Rp={res["Rp_RJ"]:.2f} RJ  b={bm:.2f}  S/N={res["sn"]:.0f}');plt.tight_layout();plt.savefig(f'plots/fit_{name}.png',dpi=70);return res
if __name__=='__main__':
    R=pd.read_parquet('pass.parquet').set_index('gaia');A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id')
    for g in map(int,sys.argv[1:]):
        r=R.loc[g];a=A.loc[g];q=run(int(r.tic),g,a.ra,a.dec,r.tmag,r.R,*((44.79947,1782.79) if g==2281200277873919488 else (r.P,r.t0)),max(r.dur,1.));open(f'plots/fit_{int(r.tic)}.json','w').write(json.dumps({k:(v if isinstance(v,(str,int)) else float(v)) for k,v in q.items()}));print({k:(round(float(v),5) if not isinstance(v,(str,int)) else v) for k,v in q.items()},flush=True)
