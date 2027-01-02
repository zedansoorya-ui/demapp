"""Gaia checks one table at a time with retries (archive slow): python gq.py <gaia...> -> gq/*.csv"""
import sys,os,time,requests,io,pandas as pd
from concurrent.futures import ThreadPoolExecutor as E
U='https://gea.esac.esa.int/tap-server/tap/sync';os.makedirs('gq',exist_ok=True)
A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id');G=sys.argv[1:];ids=','.join(G)
Q={t:f"select * from gaiadr4.{t} where source_id in ({ids})" for t in('gaia_exoplanet_candidates','vari_planetary_transit','vari_eclipsing_binary','nss_two_body_orbit','vari_rad_vel_statistics','nss_multiplicity')}
Q['g3eb']=f"select source_id,frequency from gaiadr3.vari_eclipsing_binary where source_id in ({ids})"
Q['g3rv']=f"select source_id,ruwe,rv_amplitude_robust,radial_velocity_error,rv_nb_transits,ipd_frac_multi_peak,ipd_gof_harmonic_amplitude,non_single_star from gaiadr3.gaia_source where source_id in ({ids})"
for g in G: a=A.loc[int(g)];Q['n_'+g]=f"select source_id,ra,dec,phot_g_mean_mag,parallax,ruwe,distance(point({a.ra},{a.dec}),point(ra,dec))*3600 as sep from gaiadr3.gaia_source where 1=contains(point(ra,dec),circle({a.ra},{a.dec},0.0175)) and phot_g_mean_mag<20.5"
def go(k):
    f=f'gq/{k}.csv'
    if k[:2]=='n_' and os.path.exists(f): return
    for _ in range(8):
        try:
            r=requests.post(U,data=dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',QUERY=Q[k]),timeout=65)
            if r.status_code==200 and ',' in r.text[:2000] and '<' not in r.text[:5]: open(f,'w').write(r.text);print('ok',k,r.text.count('\n')-1,flush=True);return
            e=r.text[-200:]
        except Exception as x: e=type(x).__name__
        time.sleep(4)
    print('FAIL',k,e,flush=True)
with E(3) as p: list(p.map(go,Q))
