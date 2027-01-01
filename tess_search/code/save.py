"""Merge statuses (results/status.json) with vet.jsonl and published hits -> results tables."""
import pandas as pd,json,glob,sys
O='/home/user/demapp/tess_search/results/'
v=pd.read_json('vet.jsonl',lines=True,dtype={'gaia':str}).drop_duplicates('gaia',keep='last');H=json.load(open('hits.json'))
try: s=json.load(open(O+'status.json'))
except FileNotFoundError:
    o=pd.read_csv(O+'vetted_signals.csv',dtype={'gaia':str});s={str(t):x for t,x in zip(o.tic,o.status) if x not in('needs review','not seen in raw images')}
s.update(json.loads(sys.argv[1]) if len(sys.argv)>1 else {});json.dump(s,open(O+'status.json','w'),indent=0)
v['zenodo_records_mentioning']=[' '.join(H.get(str(t),[])) for t in v.tic]
v['status']=[s.get(str(t)) or ('not seen in raw images' if n<7 else 'source is another star' if d>=6 else 'mentioned in published records' if str(t) in H else 'needs review') for t,n,d in zip(v.tic,v.all_sn,v.target_dchi2)]
v.sort_values('all_sn',ascending=False).round(5).to_csv(O+'vetted_signals.csv',index=False)
R=pd.concat([pd.read_parquet(f,columns=['gaia','tic']) for f in glob.glob('out/t*.parquet')]);R['gaia']=R.gaia.astype('int64');R['tic']=pd.to_numeric(R.tic,errors='coerce').astype('Int64');R.to_parquet(O+'stars_searched.parquet',index=False,compression='zstd')
print(len(R),'stars;',len(v),'vetted');print(v[v.status=='needs review'][['tic','P','all_dep','all_sn']].round(3).to_string())
