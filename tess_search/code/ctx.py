import sys,re,zipfile,io,os,json,glob
sys.path.insert(0,'code');import triage
ids={}
for t,g,f,z in triage.keep:
    for r in re.findall(r'\d+',z): ids.setdefault(r,{})[t]=g
def scan(name,b,r,d):
    if name.lower().endswith('.zip') and d<3:
        try:
            with zipfile.ZipFile(io.BytesIO(b)) as Z:
                for i in Z.infolist():
                    if i.file_size<3e7: scan(name.split('/')[-1]+'>'+i.filename,Z.read(i),r,d+1)
        except Exception: pass
        return
    if b.find(b'\0',0,2000)>=0: return
    s=b.decode('utf8','replace')
    for t,g in ids[r].items():
        for m in list(re.finditer(r'(?<!\d)(%s|%s)(?!\d)'%(t,g),s))[:1]:
            a=s.rfind('\n',0,m.start())+1;e=s.find('\n',m.end());e=len(s) if e<0 else e;h=s[:s.find('\n')][:220] if name.endswith(('csv','txt','tsv')) else ''
            out.setdefault((t,r),[]).append(f"{name[-70:]}: [{h}] {s[max(a,m.start()-120):min(e,m.end()+230)]}")
out={}
Z=json.load(open('zen_index.json'))
for r in ids:
    for p in glob.glob(f'zen/{r}__*'): scan(p,open(p,'rb').read(),r,0)
for (t,r),L in sorted(out.items()):
    print('##',t,r,Z.get(r,['',''])[0:2])
    for l in L[:2]: print('   ',l[:620].replace('\n',' '))
