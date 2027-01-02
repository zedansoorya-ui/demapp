# One calibrated FFI header (WCS) per sector/camera/ccd -> cat/wcs.pkl
import requests,re,pickle,io
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
B='https://stpubdata.s3.amazonaws.com/'
SEC=list(range(14,27))+[40,41]+list(range(42,56))
def ls(p,d=True,n=50): 
    r=requests.get(B,params={'list-type':2,'prefix':p,'max-keys':n,**({'delimiter':'/'} if d else {})},timeout=60).text
    return re.findall('<Prefix>([^<]*/)</Prefix></Common',r),re.findall('<Key>([^<]*)</Key>',r)
def one(a):
    s,c,k=a
    p=f'tess/public/ffi/s{s:04d}/'
    days=[d for y in ls(p)[0] for d in ls(y)[0]]
    for fr in(.25,.5,.75,.15,.35,.6,.85,.1,.9):   # skip images with no astrometric solution
        key=[x for x in ls(f'{days[int(fr*len(days))]}{c}-{k}/',False)[1] if x.endswith('ffic.fits')]
        if not key: continue
        b=requests.get(B+key[len(key)//2],headers={'Range':'bytes=0-40319'},timeout=60).content
        raw=b[b.find(b'XTENSION'):]
        h=fits.Header.fromstring(raw[:raw.find(b'END'+b' '*77)+80].decode('ascii'))
        if 'CTYPE1' in h: return a,h.tostring()
    return a,None
with ThreadPoolExecutor(32) as e: R=dict(e.map(one,[(s,c,k) for s in SEC for c in range(1,5) for k in range(1,5)]))
print('missing',[k for k in R if R[k] is None]);pickle.dump(R,open('cat/wcs.pkl','wb')); print(len(R),fits.Header.fromstring(R[(15,3,1)])['CTYPE1'])
