# Gaia DR3 sample: northern dwarfs, M_G>6.4 (about K4V and later), 13.4<RP<16.0
# Archive caps a job at 50,000 rows, so count per level-5 HEALPix cell, then pack cells into source_id ranges.
import requests,time,io,glob
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
U='https://gea.esac.esa.int/tap-server/tap/async'
W="""dec>0 and phot_rp_mean_mag between 13.4 and 16.0 and parallax>1.5 and parallax_over_error>10
 and phot_g_mean_mag+5*log10(parallax/100.0)>6.4 and bp_rp>1.0 and ecl_lat>5"""
def job(q,tries=6):
    for k in range(tries):
        try:
            r=requests.post(U,data=dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',PHASE='RUN',QUERY=q),allow_redirects=False,timeout=60)
            j=r.headers['location']
            while True:
                p=requests.get(j+'/phase',timeout=60).text
                if p in('COMPLETED','ERROR','ABORTED'): break
                time.sleep(2)
            if p=='COMPLETED':
                c=requests.get(j+'/results/result',timeout=300); c.raise_for_status(); return pd.read_csv(io.BytesIO(c.content))
            print(requests.get(j+'/error').text[-300:])
        except Exception as e: print('retry',repr(e)[:120],flush=True)
        time.sleep(5*(k+1))
    raise SystemExit('failed')
S=2**49   # level 5
if __name__=='__main__':
    t=time.time()
    n=job(f"select source_id/{S} as hp, count(*) as n from gaiadr3.gaia_source where {W} group by hp").sort_values('hp')
    n.to_csv('cat/counts.csv',index=False); print('cells',len(n),'stars',n.n.sum(),'max cell',n.n.max(),round(time.time()-t),flush=True)
    rng=[];lo=None;c=0
    for hp,k in n.values:
        if lo is None or c+k>45000: 
            if lo is not None: rng.append((lo,last,c))
            lo,c=hp,0
        c+=k;last=hp
    rng.append((lo,last,c)); print(len(rng),'queries',flush=True)
    def run(a):
        i,(lo,hi,c)=a
        d=job(f"select source_id,ra,dec,ecl_lon,ecl_lat,parallax,parallax_error,pmra,pmdec,phot_g_mean_mag as g,phot_bp_mean_mag as bp,phot_rp_mean_mag as rp,ruwe,teff_gspphot,phot_variable_flag,non_single_star,ipd_frac_multi_peak from gaiadr3.gaia_source where source_id>={int(lo)*S} and source_id<{(int(hi)+1)*S} and {W}")
        assert len(d)==c,(i,len(d),c); d.to_parquet(f'cat/gaia_{i:03d}.parquet'); return len(d)
    with ThreadPoolExecutor(8) as e: m=sum(e.map(run,enumerate(rng)))
    print('got',m,round(time.time()-t))
