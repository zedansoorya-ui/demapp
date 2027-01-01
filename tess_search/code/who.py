"""Which Gaia star does the dip come from? chi2 of the stacked difference images with the source fixed at each star."""
import sys;sys.path.insert(0,'code');import cut,numpy as np,pandas as pd,pickle
from gaia_sample import job
from scipy.special import erf
def neigh(ra,dec,r=63):
    v=job(f"select source_id,ra,dec,phot_g_mean_mag as g,phot_rp_mean_mag as rp,parallax from gaiadr3.gaia_source where 1=contains(point('ICRS',ra,dec),circle('ICRS',{ra},{dec},{r/3600}))",3)
    v['de']=(v.ra-ra)*np.cos(np.radians(dec))*3600;v['dn']=(v.dec-dec)*3600;v['sep']=np.hypot(v.de,v.dn);return v.sort_values('sep').reset_index(drop=True)
def psf(dx,dy,x,y,sh,s=.65):
    Y,X=np.mgrid[:sh[0],:sh[1]];q=s*2**.5;g=lambda u:.5*(erf((u+.5)/q)-erf((u-.5)/q));return g(X-x-dx)*g(Y-y-dy)
def off(w,de,dn): return np.linalg.solve(w.wcs.cd if w.wcs.has_cd() else w.wcs.get_pc()*w.wcs.get_cdelt()[:,None],np.array([de,dn])/3600.)
def score(D,V,tmag,rad=3.2,s=.65):
    """one amplitude shared by all epochs (same fractional depth), local constant per image"""
    rows=[];sc=[]
    for j in range(len(V)):
        num=den=0;keep=[]
        for S,e,d,v,x,y,w,_,_ in D:
            Y,X=np.mgrid[:d.shape[0],:d.shape[1]];k=np.hypot(X-x,Y-y)<rad;W=1/(v[k]**2+.3**2);p=psf(*off(w,V.de[j],V.dn[j]),x,y,d.shape,s)[k]
            pm=p-(p*W).sum()/W.sum();dm=d[k]-(d[k]*W).sum()/W.sum();num+=(pm*dm*W).sum();den+=(pm*pm*W).sum();keep.append((pm,dm,W))
        a=num/den;c=sum(((dm-a*pm)**2*W).sum() for pm,dm,W in keep);n=sum(len(x[0]) for x in keep);rows.append((a,den**-.5,c,n))
    V=V.copy();V['amp'],V['amp_e'],V['chi2'],V['npix']=zip(*rows);rc=V.chi2.min()/(V.npix-len(D)-1);V['dchi2']=(V.chi2-V.chi2.min())/rc
    T=V.rp.fillna(V.g-1);V['depth_needed']=V.amp/10**(-.4*(T-20.44));return V
def go(name,ra,dec,tmag,P,t0,dur,out=None):
    o,D=cut.check(ra,dec,tmag,P,t0,dur);V=neigh(ra,dec)
    if not D: return None,V
    W=score(D,V[V.g<V.g[0]+6].reset_index(drop=True),tmag);return o,W
if __name__=='__main__':
    R=pd.read_parquet('pass.parquet').set_index('gaia');A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id')
    for g in map(int,sys.argv[1:]):
        r=R.loc[g];a=A.loc[g];P,t0=(44.79947,1782.79) if g==2281200277873919488 else (r.P,r.t0)
        _,W=go(r.tic,a.ra,a.dec,r.tmag,P,t0,r.dur);print(r.tic,g);print(W[(W.dchi2<60)|(W.sep<1)][['source_id','sep','de','dn','g','rp','parallax','amp','dchi2','depth_needed']].round(3).to_string(),flush=True)
