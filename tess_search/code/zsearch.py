"""Index every Zenodo deposit that mentions TESS plus planets/transits/eclipses, then download its small text/zip files."""
import requests,json,time,os,sys
from concurrent.futures import ThreadPoolExecutor
J={}
Q=['+TESS +transit*','+TESS +(planet planets exoplanet exoplanets)','+TESS +(eclipsing binary binaries eclipses)','+TIC +(transit planet candidate candidates eclipsing)']
def page(q,p,sort):
    for k in range(5):
        try:
            r=requests.get('https://zenodo.org/api/records',params=dict(q=q,size=25,page=p,sort=sort),timeout=40)
            if r.status_code==200: return r.json()['hits']
        except Exception: pass
        time.sleep(10*(k+1))
    return None
for q in Q:
    p=1
    while p<=60:
        h=page(q,p,'mostrecent')
        if not h or not h['hits']: break
        for x in h['hits']: J[str(x['id'])]=(x['metadata']['publication_date'],x['metadata']['title'],[(f['key'],f['size'],f['links']['self']) for f in x.get('files',[])])
        if p==1: print(q,h['total'],flush=True)
        if p*25>=h['total']: break
        p+=1;time.sleep(1.1)
    json.dump(J,open('zen_index.json','w'))
T=('.csv','.txt','.md','.json','.tsv','.dat','.zip','.ecsv','.jsonl')
W=[(i,f) for i,(d,t,fs) in J.items() if d>='2026' for f in fs if f[1]<30e6 and f[0].lower().endswith(T)]
print(len(J),'records',len(W),'files',sum(f[1] for _,f in W)/1e9,'GB',flush=True)
def get(a):
    i,(k,s,u)=a;p=f"zen/{i}__{k.replace('/','_')[-80:]}"
    if os.path.exists(p): return 1
    for n in range(4):
        try:
            r=requests.get(u,timeout=120)
            if r.status_code==200: open(p,'wb').write(r.content);return 1
            time.sleep(15*(n+1))
        except Exception: time.sleep(5)
    print('FAIL',i,k,flush=True);return 0
with ThreadPoolExecutor(4) as e: print('ok',sum(e.map(get,W)),'of',len(W))
