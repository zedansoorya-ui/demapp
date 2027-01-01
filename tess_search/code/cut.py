"""Independent check from raw full-frame images (TESScut): own photometry in every sector, incl. those after the search data,
   plus difference-image centroid of the dip relative to Gaia stars."""
import sys,io,os,zipfile,requests,numpy as np,pandas as pd,time,warnings;warnings.simplefilter('ignore')
from astropy.io import fits;from astropy.wcs import WCS
from concurrent.futures import ThreadPoolExecutor
U='https://mast.stsci.edu/tesscut/api/v0.1/'
def sectors(ra,dec):
    for k in range(5):
        try: return [int(r['sector']) for r in requests.get(U+'sector',params=dict(ra=ra,dec=dec),timeout=90).json()['results']]
        except Exception: time.sleep(3*(k+1))
    return []
def cutout(ra,dec,s,n=13):
    for k in range(5):
        try:
            r=requests.get(U+'astrocut',params=dict(ra=ra,dec=dec,x=n,y=n,sector=s),timeout=300)
            if r.status_code==200:
                z=zipfile.ZipFile(io.BytesIO(r.content));return [fits.open(io.BytesIO(z.read(x))) for x in z.namelist()][0]
        except Exception: pass
        time.sleep(3*(k+1))
    return None
def reduce(ra,dec,s,binm=30):
    h=cutout(ra,dec,s)
    if h is None: return s,None
    d=h[1].data;t=d['TIME'].astype(float);F=d['FLUX'].astype(float);q=(d['QUALITY']==0)&np.isfinite(t)&(np.nansum(F,(1,2))>0)
    t,F=t[q],F[q]
    if len(t)<200: return s,None
    # bin to ~30 min
    dt=np.median(np.diff(t));k=max(1,int(round(binm/1440/dt)));b=np.floor((t-t[0])/(k*dt)+.01).astype(int);u,i=np.unique(b,return_inverse=True);c=np.bincount(i)
    T=np.bincount(i,t)/c;G=np.zeros((len(u),)+F.shape[1:]);np.add.at(G,i,F);G/=c[:,None,None]
    w=WCS(h[2].header);x,y=w.all_world2pix(ra,dec,0);return s,dict(exp=k*dt,t=T,F=G,x=float(x),y=float(y),wcs=w)
def photometry(R,rad=1.5):
    F,t=R['F'],R['t'];ny,nx=F.shape[1:];Y,X=np.mgrid[:ny,:nx];m=np.median(F,0);ap=np.hypot(X-R['x'],Y-R['y'])<=rad
    bg=m<=np.percentile(m,35)
    P=F.reshape(len(t),-1);S=F[:,bg];  # background: PCA of the faint pixels removes scattered light
    u,s,v=np.linalg.svd(S-np.median(S,0),full_matrices=False);A=np.c_[np.ones(len(t)),u[:,:4]*len(t)**.5]
    raw=F[:,ap].sum(1);ok=np.isfinite(raw)
    for _ in range(3):
        c=np.linalg.lstsq(A[ok],raw[ok],rcond=None)[0];r=raw-A@c;ok=abs(r)<4*1.4826*np.median(abs(r[ok]))
    return r+np.median(raw),ap,A
def detrend(t,f,mask,win=1.2):
    o=np.full(len(t),np.nan)
    for i in range(len(t)):
        k=(abs(t-t[i])<win/2)&~mask;x=f[k]
        if len(x)<10: k=(abs(t-t[i])<win)&~mask;x=f[k]
        if len(x)<10: continue
        m=np.median(x);s=1.4826*np.median(abs(x-m));g=abs(x-m)<3*s
        p=np.polyfit(t[k][g]-t[i],x[g],1) if g.sum()>12 else [0,m];o[i]=p[1]
    return o
def check(ra,dec,tmag,P,t0,dur,secs=None,nw=6):
    """returns per-sector depth (absolute, scaled by the star's own expected flux) and stacked difference image"""
    secs=secs or sectors(ra,dec);out=[];flux0=1.0*10**(-.4*(tmag-20.44));D=[]
    with ThreadPoolExecutor(nw) as e: res=list(e.map(lambda s:reduce(ra,dec,s),secs))
    for s,R in res:
        if R is None: out.append(dict(s=s,n=0));continue
        t=R['t'];x=(t-t0+P/2)%P-P/2;E=np.round((t-t0)/P);I=abs(x)<max(dur/48-.008,.012);near=abs(x)<dur/48+.03
        f,ap,A=photometry(R);tr=detrend(t,f,near);y=(f-tr)/flux0;good=np.isfinite(y);sg=1.4826*np.median(abs(y[good&~near]-np.median(y[good&~near])))
        floor=.3*10**(.2*(tmag-15))*.01/1.0
        if not sg>floor*.3: out.append(dict(s=s,n=0,bad=1));continue   # star off the lit pixels: blank cut-out
        g=I&good
        n=len(np.unique(E[g]));r=dict(s=s,n=n,sig=sg)
        if g.sum(): r.update(dep=-y[g].mean(),err=sg/g.sum()**.5)
        # difference image: mean(out of transit, +-0.1-0.35 d) - mean(in)
        for e0 in np.unique(E[g]):
            i=g&(E==e0);o=(abs(x)>dur/48+.03)&(abs(x)<dur/48+.3)&(E==e0)
            if i.sum()>=1 and (o&(x<0)).sum()>=3 and (o&(x>0)).sum()>=3:
                d=R['F'][o].mean(0)-R['F'][i].mean(0);v=R['F'][o].std(0)*np.sqrt(1/i.sum()+1/o.sum());D.append((s,e0,d,v,R['x'],R['y'],R['wcs'],y[i].mean()*-1,sg/i.sum()**.5))
        r['lc']=(x[good],y[good]);out.append(r)
    return out,D
def centroid(D,sigpix=.62):
    """fit a Gaussian PRF position jointly to all difference images (offsets in pixels from the target)"""
    from scipy.optimize import minimize
    from scipy.special import erf
    def psf(dx,dy,x,y,sh):
        Y,X=np.mgrid[:sh[0],:sh[1]];q=sigpix*2**.5;g=lambda u:.5*(erf((u+.5)/q)-erf((u-.5)/q));return g(X-x-dx)*g(Y-y-dy)
    def chi(p,sel=None,full=False):
        c=0
        for s,e,d,v,x,y,w,_,_ in D:
            Y,X=np.mgrid[:d.shape[0],:d.shape[1]];k=(np.hypot(X-x,Y-y)<3.5)&np.isfinite(d)&np.isfinite(v);v2=v[k]**2+.09
            # world offsets -> this sector's pixel axes
            j=w.wcs.cd if w.wcs.has_cd() else w.wcs.get_pc()*w.wcs.get_cdelt()[:,None];o=np.linalg.solve(j,np.array(p)/3600.)
            M=np.c_[psf(o[0],o[1],x,y,d.shape)[k],np.ones(k.sum())];W=1/v2;a=np.linalg.lstsq(M*W[:,None]**.5,d[k]*W**.5,rcond=None)[0];c+=((d[k]-M@a)**2*W).sum() if a[0]>0 else ((d[k]-d[k].mean())**2*W).sum()
        return c
    g=[(chi((a,b)),a,b) for a in np.arange(-63,64,10.5) for b in np.arange(-63,64,10.5)];g.sort()
    r=minimize(chi,g[0][1:],method='Nelder-Mead',options=dict(xatol=.3,fatol=.05));nfree=1
    # 1-sigma from curvature, scaled by reduced chi2
    red=r.fun/max(sum((np.hypot(*(np.mgrid[:d[2].shape[0],:d[2].shape[1]]-np.array([d[5],d[4]])[:,None,None]))<3.5).sum() for d in D)-2*len(D)-2,1)
    h=4.;e=[]
    for v in((h,0),(0,h)): c=chi(r.x+np.array(v))+chi(r.x-np.array(v))-2*r.fun;e.append(h*np.sqrt(2*max(red,1)/max(c,1e-3)))
    return r.x,np.array(e),(chi((0,0))-r.fun)/max(red,1),red
def report(name,ra,dec,tmag,P,t0,dur,searched=(),plot=None):
    out,D=check(ra,dec,tmag,P,t0,dur);L=[f'{name} T={tmag:.2f} P={P:.4f} t0={t0:.3f}']
    for grp,k in(('all',lambda r:True),('new sectors',lambda r:r['s'] not in searched)):
        q=[r for r in out if r['n'] and k(r)]
        if q: w=np.array([r['err']**-2 for r in q]);d=np.array([r['dep'] for r in q]);L.append(f"  {grp}: depth {(w*d).sum()/w.sum():.4f} +- {w.sum()**-.5:.4f}  ({(w*d).sum()/w.sum()**.5:.1f} sigma, {len(q)} sectors, {sum(r['n'] for r in q)} transits)")
    L.append('  per sector: '+' '.join(f"s{r['s']}:{r['dep']:.3f}±{r['err']:.3f}({r['n']})" for r in out if r['n']))
    if D:
        c,e,dc,red=centroid(D);L.append(f'  dip offset from target (arcsec E,N): {c[0]:.1f}±{e[0]:.1f}, {c[1]:.1f}±{e[1]:.1f}  dchi2(target)={dc:.1f} redchi={red:.2f} nimg={len(D)}')
    return '\n'.join(L),out,D
