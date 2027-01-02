"""Automatic vetting of every searched star. Reasons are recorded so the funnel can be reported."""
import pandas as pd,numpy as np,glob,sys
def load():
    R=pd.concat([pd.read_parquet(f) for f in glob.glob('out/t*.parquet')],ignore_index=True)
    d=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec','ecl_lat','parallax','g','bp','rp','MG','R','ruwe','non_single_star','ipd_frac_multi_peak','phot_variable_flag'])
    return R.merge(d,left_on='gaia',right_on='source_id')
def tmax(P,R,k):   # longest central transit for a circular orbit, hours (M~R on the lower main sequence)
    a=4.208*(1/R**2)**(1/3)*P**(2/3); return 24*P/np.pi*np.arcsin(np.minimum(1,(1+k)/a))
def screen(R):
    R=R.copy();k=np.sqrt(R.dep.clip(0,1));R['Rp']=k*R.R/.1005;R['tmax']=tmax(R.P,R.R,k.clip(0,.5))
    # cadence times shared by many stars: fraction of stars whose strongest single event falls in the same 0.25 d
    e=np.concatenate([R[f'ev{i}_t'][R[f'ev{i}_snr']>5.5].values for i in range(3)]);b=np.arange(1680,2780,.25);h=np.histogram(e,b)[0]
    bad=h>8*np.median(h[h>0])+5;R.attrs['badtimes']=b[:-1][bad]
    c={}
    c['signal']=(R.mes>8)&(R.ntr>=2)
    c['not 1-day / 13.7-day alias']=~((abs(R.P-np.round(R.P))<.006)&(R.P<3.1))
    c['duration fits stellar density']=(R.dur<1.5*R.tmax+.5)
    c['size < 2.2 RJ']=(R.Rp<2.2)
    c['aperture agrees']=(R.dep_ap/R.dep).between(.5,1.8)
    c['events consistent']=(R.chi2<4)&(R.maxfrac<.8)
    c['stands above noise']=(R.mes>1.25*R.inv_snr)&(R.sde>6.5)
    c['odd=even']=~(R.oddeven>3.5)
    c['no secondary']=(R.sec_snr/R.beta<np.maximum(5.5,.35*R.mes))
    m=pd.Series(True,R.index);F=[]
    for n,x in c.items(): R['p_'+n]=x;m&=x.fillna(False);F.append((n,int(x.sum()),int(m.sum())))
    R['pass']=m;return R,F
if __name__=='__main__':
    R,F=screen(load());print(len(R),'searched');print(pd.DataFrame(F,columns=['test','pass alone','pass so far']).to_string(index=False))
    print('bad times',len(R.attrs['badtimes']),R.attrs['badtimes'][:30])
    k=pd.read_parquet('cat/known.parquet').sort_values('sep').drop_duplicates('source_id')[['source_id','name','P','disp']].rename(columns={'P':'Pk'})
    x=R[R['pass']].merge(k,on='source_id',how='left').sort_values('mes',ascending=False);x.to_parquet('pass.parquet')
    print(x[['tic','gaia','tmag','R','P','dur','tmax','dep','dep_ap','Rp','mes','sde','ntr','maxfrac','chi2','oddeven','sec_snr','vshape','inv_snr','ruwe','name','Pk','disp']].round(3).head(int(sys.argv[1]) if len(sys.argv)>1 else 60).to_string())
