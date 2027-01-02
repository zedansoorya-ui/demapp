"""Gaia DR4/DR3 facts for given stars: neighbours within 63 arcsec, binarity, variability, RV scatter."""
import sys;sys.path.insert(0,'code');from gaia_sample import job;import pandas as pd,numpy as np
from concurrent.futures import ThreadPoolExecutor
def q(t,w='*',ids=None): return job(f"select {w} from {t} where source_id in ({ids})",2)
if __name__=='__main__':
    ids=','.join(sys.argv[1:]);A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id')
    J={'neigh':"select g.source_id,g.ra,g.dec,g.phot_g_mean_mag,g.phot_rp_mean_mag,g.parallax,g.ruwe from gaiadr3.gaia_source as g where "+' or '.join(f"1=contains(point('ICRS',g.ra,g.dec),circle('ICRS',{A.ra[int(i)]},{A.dec[int(i)]},0.0175))" for i in sys.argv[1:])}
    for t in('gaia_exoplanet_candidates','vari_planetary_transit','vari_eclipsing_binary','nss_two_body_orbit','vari_rad_vel_statistics','nss_multiplicity','vari_summary'): J[t]=f"select * from gaiadr4.{t} where source_id in ({ids})"
    J['g3eb']=f"select source_id,frequency from gaiadr3.vari_eclipsing_binary where source_id in ({ids})"
    def run(k):
        try: return k,job(J[k],2)
        except BaseException as e: return k,repr(e)
    with ThreadPoolExecutor(5) as e: O=dict(e.map(run,J))
    for k,v in O.items():
        if k=='neigh' and not isinstance(v,str):
            for i in sys.argv[1:]:
                a=A.loc[int(i)];v['de']=(v.ra-a.ra)*np.cos(np.radians(a.dec))*3600;v['dn']=(v.dec-a.dec)*3600;v['sep']=np.hypot(v.de,v.dn);x=v[v.sep<63].sort_values('sep');g0=x.phot_g_mean_mag.iloc[0];print(i);print(x[x.phot_g_mean_mag<g0+5][['source_id','sep','de','dn','phot_g_mean_mag','phot_rp_mean_mag','parallax','ruwe']].round(2).to_string())
        else: print(k,v if isinstance(v,str) else (len(v),v.iloc[:,:14].to_string() if len(v) else ''))
