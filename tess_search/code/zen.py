"""Zenodo: list/download small text files of candidate deposits (data only, never executed)."""
import requests,sys,os,json
from concurrent.futures import ThreadPoolExecutor
def rec(i):
    r=requests.get(f'https://zenodo.org/api/records/{i}',timeout=40)
    if r.status_code!=200: return i,r.status_code,[]
    j=r.json();return i,j['metadata']['title'],[(f['key'],f['size'],f['links']['self']) for f in j['files']]
def get(a):
    i,(k,s,u)=a;p=f"zen/{i}__{k.replace('/','_')}"
    if not os.path.exists(p):
        b=requests.get(u,timeout=100).content;open(p,'wb').write(b)
    return p,os.path.getsize(p)==s
if __name__=='__main__':
    ids=sys.argv[1:];J=[]
    with ThreadPoolExecutor(4) as e:
        for i,t,f in e.map(rec,ids):
            print(i,t)
            for x in f: print('   ',x[0],x[1]);
            J+=[(i,x) for x in f if x[1]<25e6 and not x[0].lower().endswith(('.png','.pdf','.jpg'))]
        for p,ok in e.map(get,J): print(p,ok)
