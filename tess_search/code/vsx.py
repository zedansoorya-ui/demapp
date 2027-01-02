"""AAVSO VSX entries within 1 arcmin of given stars (public API)."""
import requests,sys,time,pandas as pd,json
def near(ra,dec,r=1/60):
    for k in range(4):
        x=requests.get('https://vsx.aavso.org/index.php',params={'view':'api.list','ra':ra,'dec':dec,'radius':r,'format':'json'},timeout=40)
        if x.status_code==200: 
            v=x.json().get('VSXObjects') or {};v=v.get('VSXObject',[]) if isinstance(v,dict) else v;return v if isinstance(v,list) else [v]
        time.sleep(4*(k+1))
    raise RuntimeError(x.status_code)
if __name__=='__main__':
    print('control, CM Dra:',near(248.5747,57.1676)[:1])
    R=pd.read_parquet('pass.parquet');A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id')
    for t in map(int,sys.argv[1:]):
        g=R.gaia[R.tic.astype(int)==t].iloc[0];a=A.loc[g];print(t,[{k:o.get(k) for k in('Name','AUID','RA2000','Declination2000','VariabilityType','Period')} for o in near(a.ra,a.dec)],flush=True);time.sleep(1)
