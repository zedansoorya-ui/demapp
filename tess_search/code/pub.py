"""Search every downloaded published table (and text inside zips) for given TIC / Gaia ids."""
import glob,re,zipfile,sys,os,pandas as pd
EXT=('.csv','.txt','.md','.json','.tsv','.dat','.jsonl','.ecsv','.tex','.yaml','.yml','.html','.py')
def texts():
    for f in sorted(glob.glob('zen/*')):
        if f.endswith('.zip'):
            try: z=zipfile.ZipFile(f)
            except Exception: continue
            for n in z.infolist():
                if n.filename.lower().endswith(EXT) and n.file_size<60e6:
                    yield f[4:30]+':'+n.filename.split('/')[-1],z.read(n).decode('utf8','ignore')
        else: yield f[4:],open(f,errors='ignore').read()
def find(ids):
    S={str(i) for i in ids};out=[]
    for n,t in texts():
        for l in t.split('\n'):
            h=S&set(re.findall(r'(?<![\d.])\d{6,19}(?!\d)',l))
            for i in h: out.append((i,n,l[:230]))
    return pd.DataFrame(out,columns=['id','file','line']).drop_duplicates(['id','file'])
if __name__=='__main__':
    R=pd.read_parquet('pass.parquet');m={str(g):int(t) for g,t in zip(R.gaia,R.tic)}
    x=find(list(m)+list(m.values()));x['tic']=[m.get(i,i) for i in x.id]
    for r in x.sort_values('file').itertuples(): print(r.tic,'|',r.file,'|',r.line)
    print('stars with a hit',x.tic.nunique(),'of',len(R))
