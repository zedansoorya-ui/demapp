"""Stream TGLC light curves from the public bucket straight to memory; nothing is written to disk."""
import asyncio,aiohttp,ssl,numpy as np,os
B='https://stpubdata.s3.amazonaws.com/'
SEC=list(range(14,27))+list(range(40,54))         # sectors 54/55 are not fully on the bucket (Jan 2027)
RD=np.dtype([('time','>f8'),('psf','>f4'),('ap','>f4'),('cpsf','>f4'),('cap','>f4'),('bg','>f4'),('cad','>i4'),('tf','>i2'),('gf','>i2')])
def key(g,s,v):
    i='00'+str(g);cam,ccd=(v-1)//4+1,(v-1)%4+1
    return f'mast/hlsp/tglc/s{s:04d}/cam{cam}-ccd{ccd}/{i[0:4]}/{i[4:8]}/{i[8:12]}/{i[12:16]}/hlsp_tglc_tess_ffi_gaiaid-{g}-s{s:04d}-cam{cam}-ccd{ccd}_tess_v1_llc.fits'
def card(b,k):
    i=b.find(k.ljust(8).encode()+b'=',0,14400)
    return None if i<0 else b[i+10:i+80].split(b'/')[0].decode().strip().strip("'").strip()
def parse(b):
    x=b.find(b'XTENSION',0,14400); e=x
    while b.find(b'END'+b' '*77,e,e+2880)<0: e+=2880
    e+=2880; n=int(card(b[x:e],'NAXIS2'))
    assert int(card(b[x:e],'NAXIS1'))==36
    return np.frombuffer(b,RD,n,e),card(b,'TICID'),card(b,'TESSMAG')
async def _get(J,c,cb):
    sem=asyncio.Semaphore(c);out={};bad=[]
    ctx=ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
    async with aiohttp.ClientSession(trust_env=True,connector=aiohttp.TCPConnector(limit=c,ssl=ctx),timeout=aiohttp.ClientTimeout(total=90)) as S:
        async def one(j):
            async with sem:
                for k in range(6):
                    try:
                        async with S.get(B+key(*j)) as r:
                            if r.status==404: return
                            if r.status==200: out[j]=cb(j,*parse(await r.read())); return
                    except Exception as ex: err=ex
                    await asyncio.sleep(.5*2**k)
                bad.append(j)
        await asyncio.gather(*map(one,J))
    return out,bad
def fetch(jobs,c=64,cb=lambda j,*x:x): return asyncio.run(_get(jobs,c,cb))   # cb reduces each file on arrival
