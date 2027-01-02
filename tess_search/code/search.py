"""Search one chunk of stars. Output: one row per star (everything searched), whether or not anything is found."""
import numpy as np,pandas as pd,sys,os,time,warnings
warnings.simplefilter('ignore')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from tglc import fetch,SEC
from core import bls
mad=lambda x:1.4826*np.nanmedian(np.abs(x-np.nanmedian(x)))
def smooth(t,f,win=1.0):
    """1-d running biweight, as in the TGLC calibrated flux; used only for the injection test"""
    o=np.full(len(t),np.nan)
    for i in range(0,len(t)):
        a,b=np.searchsorted(t,(t[i]-win/2,t[i]+win/2)); x=f[a:b]; x=x[np.isfinite(x)]
        if len(x)<5: continue
        m=np.median(x);s=np.median(abs(x-m))+1e-9
        for _ in range(3): u=(x-m)/(5*s);w=np.where(abs(u)<1,(1-u*u)**2,0);m=(w*x).sum()/w.sum()
        o[i]=m
    return o
def trap(t,P,t0,dep,T14,b=.3,k=.17):
    """trapezoid transit model with ingress set by k,b"""
    x=abs((t-t0+P/2)%P-P/2); ing=np.clip(k/((1+k)*max(1-b*b,.05)),.05,1)*T14/2*2
    return 1-dep*np.clip((T14/2-x)/max(ing,1e-3),0,1)
def prep(rows,inj=None,conc=64):
    """-> {gaia: dict(t,f,a,w,sec)} on 30-min bins, systematics down-weighted using the other stars on the chip"""
    J=[(int(r.source_id),s,int(v)) for r in rows.itertuples() for s in SEC if (v:=getattr(r,f's{s}'))>0]
    def reduce(j,d,tic,tm):
        g,s,v=j
        f=d['cpsf'].astype(float);a=d['cap'].astype(float);t=d['time'].astype(float)
        q=(d['tf']==0)&(d['gf']==0)&np.isfinite(t)
        if inj is not None and g in inj:
            p=inj[g];m=trap(t,p['P'],p['t0'],p['dep'],p['T14']);raw=np.where(q,d['psf'],np.nan).astype(float)
            if (m<1).any():               # inject in the raw flux, then apply the change after re-detrending
                n0=np.nanmedian(raw); r=smooth(t,raw)/smooth(t,raw*m)*m if n0>0 else m
                r=np.where(np.isfinite(r),r,1);f=f*r;a=a*r
        c=d['cad'].astype(int)//(1 if s<27 else 3); c0=c.min();n=c.max()-c0+1;c=c-c0
        def b(x):
            o=q&np.isfinite(x); k=np.bincount(c[o],minlength=n);y=np.bincount(c[o],x[o],minlength=n)
            return np.where(k>=(1 if s<27 else 2),y/np.maximum(k,1),np.nan)
        F=b(f);A=b(a);T=np.bincount(c,t,minlength=n)/np.maximum(np.bincount(c,minlength=n),1)
        if np.isfinite(F).sum()<300:
            F=A.copy()                    # PSF light curve failed: use the aperture one
            if np.isfinite(F).sum()<300: return None
        F=F/np.nanmedian(F);A=A/np.nanmedian(A);sg=mad(F)
        if not(0<sg<.2): return None
        return T,F.astype('f4'),A.astype('f4'),sg,c0,tic,tm
    D,bad=fetch(J,conc,reduce); G={};meta={};nf=len(D)
    for (g,s,v),x in list(D.items()):
        if x is None: continue
        D[(g,s,v)]=None;T,F,A,sg,c0,tic,tm=x;G.setdefault((s,v),[]).append((g,T,F,A,sg,c0+np.arange(len(T))));meta[g]=(tic,tm)
    D=None
    S={}
    for (s,v) in list(G):
        L=G.pop((s,v))
        lo=min(x[5][0] for x in L);hi=max(x[5][-1] for x in L)+1;Z=np.full((len(L),hi-lo),np.nan,'f4')
        for i,x in enumerate(L): Z[i,x[5][0]-lo:x[5][-1]+1-lo]=(x[2]-1)/x[4]
        if len(L)>=30:
            m=np.nanmedian(Z,0);e=1.4826*np.nanmedian(abs(Z-m),0);e=np.where(np.isfinite(e),e,9);m=np.nan_to_num(m)
        else: m=np.zeros(hi-lo);e=np.ones(hi-lo)
        bd=(e>2)|(abs(m)>.6)
        for i,(g,T,F,A,sg,c) in enumerate(L):
            z=slice(c[0]-lo,c[-1]+1-lo); f=F-m[z]*sg;w=1/(sg*np.maximum(e[z],1))**2
            ok=np.isfinite(f)&~bd[z]&(f<1+4*sg)
            # drop the first/last 0.3 d of each data stretch
            tt=T[ok]; 
            if len(tt)<200: continue
            br=np.where(np.diff(tt)>.5)[0];st=np.r_[0,br+1];en=np.r_[br,len(tt)-1];kk=np.ones(len(tt),bool)
            for p,q in zip(st,en): kk&=~((tt>=tt[p])&(tt<tt[p]+.3)|(tt<=tt[q])&(tt>tt[q]-.3))
            o=S.setdefault(g,[]); o.append((tt[kk],f[ok][kk],np.where(np.isfinite(A),A,F)[ok][kk],w[ok][kk],np.full(kk.sum(),s)))
    R={}
    for g,o in S.items():
        o.sort(key=lambda x:x[0][0] if len(x[0]) else 0); t,f,a,w,sec=map(np.concatenate,zip(*o))
        R[g]=dict(t=t,f=f,a=a,w=w,sec=sec,tic=meta[g][0],tmag=float(meta[g][1] or np.nan))
    return R,nf,bad
def hourly(t,d,w):
    b=np.floor(t*24).astype(int);u,i=np.unique(b,return_inverse=True);W=np.bincount(i,w)
    return np.bincount(i,w*t)/W,np.bincount(i,w*d)/W,W
def refine(t,d,w,a,sec,P,t0,span):
    """finer period/epoch/duration fit at 30 min and the vetting numbers"""
    best=(0,)
    for p in P+np.linspace(-1.6,1.6,25)*(.05*P/span):
        x=(t-t0+p/2)%p-p/2; m=abs(x)<.45; X,D,W=x[m],d[m],w[m]
        if len(X)<4: continue
        o=np.argsort(X);X,cy,cw=X[o],np.r_[0,np.cumsum((D*W)[o])],np.r_[0,np.cumsum(W[o])]
        for T in(1.,1.5,2.,2.5,3.,4.,5.,6.5,8.):
            c=np.arange(-.22,.221,.0104); i,j=np.searchsorted(X,c-T/48),np.searchsorted(X,c+T/48); sw=cw[j]-cw[i];sy=cy[j]-cy[i]
            s=np.where(sw>0,sy/np.sqrt(np.maximum(sw,1e-9)),0);k=s.argmax()
            if s[k]>best[0]: best=(s[k],p,t0+c[k],T/24)
    if best[0]==0: return None
    s,P,t0,T=best; x=(t-t0+P/2)%P-P/2; E=np.round((t-t0)/P).astype(int); I=abs(x)<T/2
    u=np.unique(E[I]);dep=[];err=[];
    for e in u: m=I&(E==e);W=w[m].sum();dep.append((d[m]*w[m]).sum()/W);err.append(W**-.5)
    dep,err=np.array(dep),np.array(err);D=(dep/err**2).sum()/(1/err**2).sum()
    mn=lambda m,y=d:((y[m]*w[m]).sum()/w[m].sum(),w[m].sum()**-.5) if m.sum()>1 else (np.nan,np.nan)
    o,eo=mn(I&(E%2==1));ev,ee=mn(I&(E%2==0)); ap,_=mn(I,1-a)
    ss=(dep/err)**2; out=dict(snr=s,P=P,t0=t0,dur=T*24,dep=D,ntr=len(u),ntr3=int((err<D/2).sum() if D>0 else 0),maxfrac=ss.max()/ss.sum(),
        chi2=(((dep-D)/err)**2).sum()/max(len(u)-1,1),oddeven=abs(o-ev)/np.hypot(eo,ee) if len(u)>1 else np.nan,dep_ap=ap,
        vshape=mn(abs(x)<T/5)[0]/mn((abs(x)>T*.3)&(abs(x)<T*.5))[0] if (abs(x)<T/5).any() else np.nan)
    # strongest secondary anywhere else in phase
    ph=x/P;nb=max(int(P/T*2),10);q=np.floor((ph+.5)*nb).astype(int)%nb;far=abs(x)>1.2*T
    if far.sum()>5:
        Y=np.bincount(q[far],(d*w)[far],nb);W=np.bincount(q[far],w[far],nb);Y=Y+np.roll(Y,-1);W=W+np.roll(W,-1)
        z=np.where(W>0,Y/np.sqrt(np.maximum(W,1e-9)),0);k=z.argmax();out.update(sec_snr=z[k],sec_dep=Y[k]/W[k],sec_ph=((k+1)/nb-.5))
        out['inv_snr']=-z.min()
    return out
def events(t,d,w,beta):
    """single-event statistic for 2.5/4/6.5/10 h boxes, needing good data on both sides"""
    cy,cw=np.r_[0,np.cumsum(d*w)],np.r_[0,np.cumsum(w)];B=[]
    for T in(2.5,4.,6.5,10.):
        i=np.searchsorted(t,t-T/48);j=np.searchsorted(t,t+T/48);sw=cw[j]-cw[i];s=(cy[j]-cy[i])/np.sqrt(sw)
        L=i-np.searchsorted(t,t-T/48-.25);R=np.searchsorted(t,t+T/48+.25)-j
        ok=(j-i>=.75*T*2)&(L>=8)&(R>=8);B.append(np.where(ok,s,0)/beta)
    B=np.array(B);b=B.max(0);k=B.argmax(0);ev=[]
    for _ in range(4):
        i=b.argmax()
        if b[i]<=0: break
        T=(2.5,4.,6.5,10.)[k[i]];m=abs(t-t[i])<T/48;ev.append((b[i],t[i],T,(d[m]*w[m]).sum()/w[m].sum()));b=np.where(abs(t-t[i])<.6,0,b)
    return ev
def star(L):
    """search; if one event dominates a 'periodic' signal, log it as a single event, mask it and search again"""
    L=dict(L);first=None;n=0
    while True:
        r=star1(L)
        if r is None: return first
        if first is None: first=r
        m=r.get('mes',0);bad=m>7 and r.get('ntr',1)>=1 and (r['maxfrac']>.7 or r['ntr']==1)
        if not bad or n==2: break
        n+=1;t0,P=r['ev0_t'],r['P'];k=abs(L['t']-t0)>max(.5,r['dur']/24)
        for q in('t','f','a','w','sec'): L[q]=L[q][k]
    for c in first:                       # keep the raw single-event record from the first pass
        if c[:2]=='ev': r[c]=first[c]
    r['nmask']=n
    return r
def star1(L):
    t,d,w,a,sec=L['t'],1-L['f'],L['w'],L['a'],L['sec']
    if len(t)<250: return None
    T0=np.floor(t[0]);t=t-T0
    cy,cw=np.r_[0,np.cumsum(d*w)],np.r_[0,np.cumsum(w)]; n=6;z=(cy[n:]-cy[:-n])/np.sqrt(cw[n:]-cw[:-n]);beta=max(1.,mad(z))
    r=dict(npts=len(t),nsec=len(np.unique(sec)),sig=float(np.median(w)**-.5),beta=beta,T0=T0)
    for i,e in enumerate(events(t,d,w,beta)): r.update({f'ev{i}_snr':e[0],f'ev{i}_t':e[1]+T0,f'ev{i}_dur':e[2],f'ev{i}_dep':e[3]})
    H=hourly(t,d,w);span=t[-1]-t[0];best=None
    # short periods: the year with more data; long periods: everything phased together
    y=H[0]+T0<2200;y=y if y.sum()>=(~y).sum() else ~y
    for nm,(x,D,W),lo,hi in(('S',tuple(q[y] for q in H),1.5,3.),('L',H,3.,min(70.,max(span*.75,6)))):
        S=np.ptp(x)
        if S<5: continue
        x0=x[0];P=(1/np.arange(1/hi,1/lo,.05/S));s,p0,_=bls(x-x0,D,W,P);k=int(s.argmax());md=np.median(s)
        if s[k]<6.3*beta:                      # noise peak: record it, skip the expensive fit
            if best is None: r.update(raw_snr=float(s[k]),raw_P=float(P[k]))
            continue
        # prefer the long-period alias when it explains the data as well
        R=refine(t,d,w,a,sec,P[k],p0[k]+x0,span if nm=='L' else S)
        if R is None: continue
        for m in(2,3) if R['ntr']>=2 else ():
            for q in range(m):
                if R['P']*m>min(70,span): continue
                R2=refine(t,d,w,a,sec,R['P']*m,R['t0']+q*R['P'],span)
                if R2 and R2['snr']>R['snr']*(1-1e-3): R=R2
        R['sde']=(s[k]-md)/(mad(s)+1e-9);R['which']=nm
        if best is None or R['snr']>best['snr']: best=R
    if best: best['t0']+=T0;best['mes']=best['snr']/beta;r.update(best)
    return r
def run(rows,inj=None):
    t=time.time();L,nf,bad=prep(rows,inj);t1=time.time();out=[]
    for g,l in L.items():
        r=star(l)
        if r: r.update(gaia=g,tic=l['tic'],tmag=l['tmag']);out.append(r)
    return pd.DataFrame(out),dict(files=nf,bad=len(bad),stars=len(rows),searched=len(out),t_dl=round(t1-t,1),t_search=round(time.time()-t1,1))
