"""Scan Zenodo files skipped earlier for target ids. Zips are read remotely member by member; tar/gz streamed; pdf/parquet/fits fetched to tmp and deleted. Nothing is executed."""
import json,re,io,os,sys,zipfile,tarfile,gzip,tempfile,subprocess,time,requests
from concurrent.futures import ThreadPoolExecutor
S='/tmp/claude-0/s/624812259668/scratchpad/';I=[l.strip() for l in open(S+'tgt.txt')];IS=set(I);NI={int(i) for i in I}
RX=re.compile(rb'(?<![\d.])0{0,10}(\d{6,19})(?!\d)');IB={i.encode() for i in I};TMP=S+'ztmp/';os.makedirs(TMP,exist_ok=True)
T=('.csv','.txt','.md','.json','.tsv','.dat','.jsonl','.ecsv','.tex','.yaml','.yml','.html','.py','.ipynb','.log','.tbl','.mrt','.toml','.xml','.rst','.geojson','.ndjson','.bib','.parquet','.fits','.fit','.pdf','.gz','.zip','.tar','.tgz','')
SKIP=('.png','.jpg','.jpeg','.mp4','.mov','.gif','.svg','.sha256','.sha256sums','.license','.pptx','.cff','.nc','.npy','.npz','.pkl','.h5','.pth','.pt','.ttf','.woff2','.wav','.mat','.rar','.exe','.jar','.tfrecord','.keras','.hdf5')
import csv as _c
K=open('/tmp/claude-0/s/624812259668/scratchpad/cand27.csv').readline().strip().split(',');CAND=[(r[K[0]],float(r[K[2]]),float(r[K[3]])) for r in _c.DictReader(open('/tmp/claude-0/s/624812259668/scratchpad/cand27.csv'))]
POS={}
for _t,_r,_d in CAND:
    for k in(-1,0,1): POS[f'{int(_r*1000)/1000+k/1000:.3f}'.encode()]=(_t,_r,_d)
PX=re.compile(rb'(?<![\d.])('+b'|'.join(re.escape(k) for k in POS)+rb')\d*(?!\.)');FX=re.compile(rb'[-+]?\d{1,2}\.\d{2,}')
def pos(name,b,out):
    for m in PX.finditer(b):
        t,r,d=POS[m.group(1)]
        if any(abs(float(x)-d)<.0025 for x in FX.findall(b[m.end():m.end()+120])): out.append((t,name,'POSITION '+b[max(0,m.start()-80):m.end()+120].decode('utf8','replace')))
class R(io.RawIOBase):
    def __init__(s,u,n): s.u=u;s.n=n;s.p=0;s.s=requests.Session();s.b=b'';s.o=0
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o;return s.p
    def read(s,k=-1):
        k=s.n-s.p if k is None or k<0 else min(k,s.n-s.p)
        if k<=0: return b''
        if not(s.o<=s.p and s.p+k<=s.o+len(s.b)):
            e=min(s.n,s.p+max(k,1<<21))-1
            for a in range(6):
                r=s.s.get(s.u,headers={'Range':f'bytes={s.p}-{e}'},timeout=90)
                if r.status_code==206: break
                if r.status_code==200: raise IOError('no range')
                time.sleep(5*(a+1))
            else: raise IOError(f'HTTP {r.status_code}')
            s.b=r.content;s.o=s.p
        x=s.b[s.p-s.o:s.p-s.o+k];s.p+=len(x);return x
    def readinto(s,b): x=s.read(len(b));b[:len(x)]=x;return len(x)
def hit(name,b,out):
    pos(name,b,out)
    for m in set(RX.findall(b)):
        if m in IB: q=b.find(m);a=max(b.rfind(b'\n',0,q)+1,q-150);e=b.find(b'\n',q);out.append((m.decode(),name,b[a:min(q+250,e if e>0 else q+250)].decode('utf8','replace')))
def scan(name,b,out,d=0):
    l=name.lower();ext=os.path.splitext(l)[1]
    for i in IS:
        if len(i)>6 and re.search(r'(?<!\d)0*'+i+r'(?!\d)',name): out.append((i,name,'(in file name)'))
    if ext in SKIP: return
    if l.endswith('.zip') and d<4:
        with zipfile.ZipFile(io.BytesIO(b)) as Z: members(name,Z,out,d+1)
    elif ext=='.gz' and not l.endswith('.tar.gz'): scan(name[:-3],gzip.decompress(b),out,d+1)
    elif l.endswith(('.tar','.tgz','.tar.gz','.tar.bz2','.tar.xz')):
        with tarfile.open(fileobj=io.BytesIO(b)) as t:
            for m in t:
                if m.isfile() and m.size<4e8: scan(name+'>'+m.name,t.extractfile(m).read(),out,d+1)
    elif ext in('.parquet','.pdf','.fits','.fit'):
        f=tempfile.NamedTemporaryFile(dir=TMP,suffix=ext,delete=False);f.write(b);f.close()
        try: table(name,f.name,ext,out)
        finally: os.unlink(f.name)
    else: hit(name,b,out)
def table(name,p,ext,out):
    if ext=='.pdf': hit(name,subprocess.run(['pdftotext','-layout',p,'-'],capture_output=True,timeout=120).stdout,out);return
    import numpy as np
    def col(c,a):
        a=np.asarray(a)
        if a.dtype.kind in 'iuf': x=np.intersect1d(a[np.isfinite(a)] if a.dtype.kind=='f' else a,np.array([i for i in NI if a.dtype.kind!='f' or i<1e15]));out.extend((str(int(i)),name+':'+c,'column value') for i in x)
        elif a.dtype.kind in 'OSU':
            s=a.astype(str);u=np.unique(s[:5_000_000]);hit(name+':'+c,'\n'.join(u).encode('utf8','replace'),out)
    def near(ra,de):
        ra,de=np.ma.filled(np.ma.asarray(ra,float),np.nan),np.ma.filled(np.ma.asarray(de,float),np.nan)
        for t,r,d in CAND:
            i=np.flatnonzero((abs(de-d)<.0014)&(abs(ra-r)*np.cos(np.radians(d))<.0014))
            if len(i): out.append((t,name,f'POSITION column row {i[0]}'))
    def rd(N):
        for a,b in(('ra','dec'),('ra_deg','dec_deg'),('raj2000','dej2000'),('ra_icrs','de_icrs'),('ra_j2000','dec_j2000'),('raj2000','decj2000'),('ra','de')):
            L={n.lower():n for n in N}
            if a in L and b in L: return L[a],L[b]
    if ext=='.parquet':
        import pyarrow.parquet as pq;P=pq.ParquetFile(p)
        import pyarrow as pa
        q=rd(P.schema_arrow.names)
        if q and pa.types.is_floating(P.schema_arrow.field(q[0]).type):
            for rb in P.iter_batches(columns=list(q),batch_size=2_000_000): near(rb.column(0).to_numpy(zero_copy_only=False),rb.column(1).to_numpy(zero_copy_only=False)) if rb.schema.names[0]==q[0] else near(rb.column(1).to_numpy(zero_copy_only=False),rb.column(0).to_numpy(zero_copy_only=False))
        for f in P.schema_arrow:
            if pa.types.is_integer(f.type) or pa.types.is_floating(f.type) and re.search('id|tic|source|gaia',f.name,re.I) or pa.types.is_string(f.type) or pa.types.is_large_string(f.type):
                for rb in P.iter_batches(columns=[f.name],batch_size=2_000_000): col(f.name,rb.column(0).drop_null().to_numpy(zero_copy_only=False))
    else:
        from astropy.io import fits
        with fits.open(p,memmap=True) as H:
            for h in H:
                hit(name+':header',repr(h.header).encode(),out)
                if getattr(h,'columns',None) is not None and len(h.data)<5e7:
                    q=rd(h.columns.names)
                    if q and h.data[q[0]].dtype.kind=='f' and h.data[q[0]].ndim==1: near(h.data[q[0]],h.data[q[1]])
                    for c in h.columns:
                        if re.fullmatch(r'1?[JKDA]|\d+A',c.format) and (c.format[-1]!='D' or re.search('id|tic|source|gaia',c.name,re.I)): col(c.name,np.asarray(h.data[c.name]).astype(h.data[c.name].dtype.newbyteorder('=')) if c.format[-1]!='A' else h.data[c.name])
def members(name,Z,out,d=0):
    for i in Z.infolist():
        n=i.filename;ext=os.path.splitext(n.lower())[1]
        if ext in SKIP or i.file_size>1.2e9 or i.is_dir():
            if any(t in n for t in I if len(t)>7): out.append((next(t for t in I if len(t)>7 and t in n),name+'>'+n,'(in file name)'))
            continue
        try: scan(name+'>'+n,Z.read(i),out,d+1)
        except Exception as e: out.append(('ERR',name+'>'+n,repr(e)[:80]))
def one(j):
    sz,rec,key,title=j;u=f"https://zenodo.org/api/records/{rec}/files/{requests.utils.quote(key,safe='')}/content";out=[];t=time.time();st='ok'
    try:
        if key.lower().endswith('.zip') and sz>3e6: members(key,zipfile.ZipFile(io.BufferedReader(R(u,sz),1<<20)),out)
        elif key.lower().endswith(('.tar.gz','.tgz','.tar','.tar.xz','.tar.bz2')) and sz>1.5e8:
            r=requests.get(u,stream=True,timeout=120);r.raise_for_status()
            with tarfile.open(fileobj=r.raw,mode='r|*') as tf:
                for m in tf:
                    if m.isfile() and m.size<4e8:
                        if os.path.splitext(m.name.lower())[1] in SKIP: continue
                        try: scan(key+'>'+m.name,tf.extractfile(m).read(),out,1)
                        except Exception as e: out.append(('ERR',m.name,repr(e)[:80]))
        else:
            for a in range(5):
                r=requests.get(u,timeout=300)
                if r.status_code==200: break
                time.sleep(8*(a+1))
            r.raise_for_status()
            if len(r.content)!=sz: st='short'
            scan(key,r.content,out)
    except Exception as e: st='FAIL '+repr(e)[:120]
    return dict(rec=rec,key=key,size=sz,title=title,status=st,sec=round(time.time()-t,1),hits=sorted(set(out))[:400])
if __name__=='__main__':
    from multiprocessing import Pool
    lst,logf,n=sys.argv[1],sys.argv[2],int(sys.argv[3]);J=json.load(open(lst));done=set()
    if os.path.exists(logf): done={(r['rec'],r['key']) for r in map(json.loads,open(logf)) if r['status'] in('ok',)}
    J=[j for j in J if (j[1],j[2]) not in done];print(len(J),'to do',flush=True)
    with Pool(n,maxtasksperchild=30) as p,open(logf,'a') as f:
        for r in p.imap_unordered(one,J): f.write(json.dumps(r)+'\n');f.flush()
    print('finished')
