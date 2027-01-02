# Which TGLC sector/cam/ccd each star falls on, star radius from M_G, expected SNR, and ranking
import numpy as np,pandas as pd,glob,pickle
from astropy.io import fits
from astropy.wcs import WCS
import warnings; warnings.simplefilter('ignore')
from multiprocessing import Pool
fs=sorted(glob.glob('cat/gaia_*.parquet'))
H=pickle.load(open('cat/wcs.pkl','rb'));SEC=sorted({k[0] for k in H})
MG=[6.4,7.0,7.6,8.1,8.7,9.3,9.9,10.6,11.3,12.0,13.0,14.5]
RR=[.72,.68,.63,.58,.52,.46,.40,.34,.28,.22,.17,.12]   # Pecaut & Mamajek main sequence
def go(f):
    d=pd.read_parquet(f).reset_index(drop=True)
    ra,de=np.radians(d.ra.values),np.radians(d.dec.values);V=np.stack([np.cos(de)*np.cos(ra),np.cos(de)*np.sin(ra),np.sin(de)],1)
    cov=np.zeros((len(d),len(SEC)),'i1')
    for (s,c,k),h in H.items():
        w=WCS(fits.Header.fromstring(h)); r0,d0=np.radians(w.all_pix2world(1068,1024,0))
        m=np.where(V@np.array([np.cos(d0)*np.cos(r0),np.cos(d0)*np.sin(r0),np.sin(d0)])>np.cos(np.radians(9.5)))[0]
        if not len(m): continue
        x,y=w.wcs_world2pix(d.ra.values[m],d.dec.values[m],0)   # linear prefilter, then the full SIP solution
        j=(x>-130)&(x<2230)&(y>-130)&(y<2180); m=m[j]
        if not len(m): continue
        x,y=w.all_world2pix(d.ra.values[m],d.dec.values[m],0,quiet=True)
        ok=(x>44+2)&(x<2092-3)&(y>2)&(y<2048-3); cov[m[ok],SEC.index(s)]=(c-1)*4+k
    d['MG']=d.g+5*np.log10(d.parallax/100); d['R']=np.interp(d.MG,MG,RR).astype('f4')
    for i,s in enumerate(SEC): d[f's{s}']=cov[:,i]
    d['nsec']=(cov>0).sum(1)
    sig=np.interp(d.rp,[13.4,14,14.5,15,15.5,16],[.0040,.0055,.0075,.0105,.0155,.024])  # measured per 30 min
    d['snr1']=(0.1005/d.R)**2/sig*np.sqrt(6)       # 1 R_J, 3 h transit, single event
    return d
if __name__=='__main__':
    with Pool(4) as p: d=pd.concat(p.map(go,fs),ignore_index=True)
    d.to_parquet('cat/all.parquet'); print(len(d),d.source_id.nunique()); print(d.nsec.value_counts().sort_index().to_string())
    for q in(12,15,20,30): print('snr1*sqrt(nsec)>',q,(d.snr1*np.sqrt(d.nsec)>q).sum(),d.nsec[d.snr1*np.sqrt(d.nsec)>q].sum())
    print({s:int((d[f's{s}']>0).sum()) for s in SEC})
