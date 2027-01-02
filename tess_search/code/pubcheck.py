"""SIMBAD, VizieR (all catalogues) and ExoFOP look-ups for given TICs."""
import sys,requests,pandas as pd,re,time
from concurrent.futures import ThreadPoolExecutor as E
A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec']).set_index('source_id');V=pd.read_json('vet.jsonl',lines=True,dtype={'gaia':str}).drop_duplicates('tic').set_index('tic')
def get(u,p,n=3):
    e=''
    for k in range(n):
        try:
            r=requests.get(u,params=p,timeout=25)
            if r.status_code==200 and 'Page unavailable' not in r.text: return r.text
            e=f'HTTP {r.status_code} unavailable'
        except Exception as x: e=type(x).__name__
        time.sleep(2)
    return 'FAILED '+e
def one(t):
    a=A.loc[int(V.gaia[t])];c=f'{a.ra:.6f} {a.dec:+.6f}'
    q=f"SELECT b.main_id,b.otype,b.nbref,DISTANCE(POINT('ICRS',b.ra,b.dec),POINT('ICRS',{a.ra},{a.dec}))*3600 AS d FROM basic b WHERE CONTAINS(POINT('ICRS',b.ra,b.dec),CIRCLE('ICRS',{a.ra},{a.dec},0.00834))=1"
    s=get('https://simbad.cfa.harvard.edu/simbad/sim-tap/sync',dict(request='doQuery',lang='adql',format='csv',query=q))
    v=get('https://vizier.cds.unistra.fr/viz-bin/asu-tsv',{'-source':'','-c':c,'-c.rs':'3','-out.max':'3','-out':'_r'})
    x=get('https://exofop.ipac.caltech.edu/tess/target.php',dict(id=t,json=''))
    return t,s,v,x
for t,s,v,x in E(3).map(one,map(int,sys.argv[1:])):
    print('#####',t,'\nSIMBAD:',s[:500]);print('VizieR:',sorted(set(re.findall(r'^#Name: (\S+)|^#RESOURCE=(\S+)',v,re.M)))[:80] if not v.startswith('FAILED') else v)
    try:
        import json;j=json.loads(x);print('ExoFOP:',{k:(len(j[k]) if isinstance(j[k],list) else '') for k in j if j[k]});print({k:j.get(k) for k in('tois','ctois','planet_parameters','files','time_series','spectroscopy','imaging')if j.get(k)} .__str__()[:900])
    except Exception as e: print('ExoFOP raw',x[:200])
