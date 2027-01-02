"""Scan committed files of each clone via `git archive` (no checkout, nothing run). Resumable; waits for the clone job to finish."""
import sys,os,subprocess,tarfile,json,time;sys.path.insert(0,'code');import zdeep as z
S=z.S+'ghr/';LOG=z.S+'logs2/gh.jsonl'
def one(d):
    out=[];n=lfs=0;st='ok';t=time.time()
    try:
        p=subprocess.Popen(['timeout','900','git','-C',S+d,'archive','--format=tar','HEAD'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        with tarfile.open(fileobj=p.stdout,mode='r|',errorlevel=0) as tf:
            for m in tf:
                if not m.isfile(): continue
                n+=1;e=os.path.splitext(m.name.lower())[1]
                if e in z.SKIP or m.size>6e8:
                    z.scan(m.name.rsplit('.',1)[0]+'.png',b'',out);continue
                b=tf.extractfile(m).read()
                if b[:40].startswith(b'version https://git-lfs'): lfs+=1
                try: z.scan(m.name,b,out)
                except Exception as x: out.append(('ERR',m.name,repr(x)[:80]))
        p.stdout.close()
        if p.wait(): st=f'exit {p.returncode}'
    except Exception as x: st='FAIL '+repr(x)[:100]
    return dict(repo=d.replace('__','/',1),status=st,files=n,lfs=lfs,sec=round(time.time()-t,1),hits=sorted(set(out))[:400])
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(2,maxtasksperchild=10) as p,open(LOG,'a') as f:
        while True:
            done={json.loads(l)['repo'] for l in open(LOG)};C=[l.split() for l in open(z.S+'logs2/clone.txt')];J=[r[1].replace('/','__') for r in C if r[0]=='ok' and r[1] not in done and os.path.isdir(S+r[1].replace('/','__')+'/.git')]
            for r in p.imap_unordered(one,J): f.write(json.dumps(r)+'\n');f.flush()
            if not J:
                if len([c for c in C if c[0] in('ok','fail') and '/' in c[-1]])>=sum(1 for _ in open(z.S+'ghlist.txt'))-2: break
                time.sleep(20)
    print('finished')
