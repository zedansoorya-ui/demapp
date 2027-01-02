"""One-shot review of every 'needs review' signal: catalogues, Zenodo text search, fits -> review_table.txt"""
import sys;sys.path.insert(0,'code');import pandas as pd,json,re,subprocess as sp,ast,os,vsx,listed
from concurrent.futures import ThreadPoolExecutor
v=pd.read_csv('/home/user/demapp/tess_search/results/vetted_signals.csv',dtype={'gaia':str,'tic':str});n=v[v.status=='needs review']
open('ids_new.txt','w').write('\n'.join(list(n.tic)+list(n.gaia))+'\n');z=sp.Popen(['true'] if '--nogrep' in sys.argv else ['bash','code/pubgrep_new.sh'])
P=pd.read_parquet('pass.parquet').drop_duplicates('gaia');P['gaia']=P.gaia.astype('int64').astype(str);x=P[P.gaia.isin(n.gaia)].copy();x['listed']=listed.listed(x)
def near(r):
    try: return [(o['Name'],o['VariabilityType'],o.get('Period')) for o in vsx.near(r.ra,r.dec)]
    except Exception as e: return type(e).__name__
def ok(g):
    try: return 'Rp_RJ' in ast.literal_eval(open('plots/fitlog_'+g).read().strip().split('\n')[-1])
    except Exception: return False
def fit(g):
    if ok(g): return
    with open('plots/fitlog_'+g,'w') as o: sp.run(['ve/bin/python','code/fit.py',g],stdout=o,stderr=sp.STDOUT,timeout=600)
with ThreadPoolExecutor(4) as p: x['vsx']=list(p.map(near,x.itertuples()));list(p.map(fit,x.gaia[x.listed.fillna('')=='']))
z.wait();m=dict(zip(n.gaia,n.tic));H=json.load(open('hits.json'))
for f in('hits_plain_new.txt','hits_zip_new.txt'):
    for l in open(f):
        a,k=l.strip().rsplit(':',1);t=m.get(k,k);H[t]=sorted(set(H.get(t,[]))|{re.search(r'zen/(\d+)__',a)[1]})
json.dump(H,open('hits.json','w'));V=n.set_index('gaia')
for r in x.itertuples():
    q=V.loc[r.gaia]
    try: f=ast.literal_eval(open('plots/fitlog_'+r.gaia).read().strip().split('\n')[-1]);s=f"Rp={f['Rp_RJ']:.2f}±{f['Rp_sig']:.2f} k={f['k']:.2f} b={f['b_marg']:.2f} sn={f['sn']:.0f} oe={f['oddeven_sig']:.1f} s05={f['sec05']/f['sec05e']:.1f} ms={f['maxsec']:.1f}@{f['maxsec_ph']}"
    except Exception: s='no fit'
    print(q.tic,r.gaia,f"P={q.P:.3f} T={r.tmag:.1f} R={r.R:.2f} dep={q.all_dep:.4f} ic={q.all_chi2:.1f} nev={q.nev} ruwe={r.ruwe:.1f}",s,'|',r.listed or '-',r.vsx,'zen:',H.get(q.tic,[]))
