# sample stars that host known transiting planets / TOIs / CTOIs -> cat/known.parquet
import pandas as pd,numpy as np
from astropy.coordinates import SkyCoord; import astropy.units as u
d=pd.read_parquet('cat/all.parquet')
L=[]
p=pd.read_csv('cat/ps.csv');p=p[p.tran_flag==1];L.append(pd.DataFrame(dict(name=p.pl_name,ra=p.ra,dec=p.dec,P=p.pl_orbper,dep=p.pl_trandep/100,disp='CONF')))
t=pd.read_csv('cat/toi.csv');c=SkyCoord(t.RA.values,t.Dec.values,unit=('hourangle','deg')) if not pd.api.types.is_numeric_dtype(t.RA) else SkyCoord(t.RA.values,t.Dec.values,unit='deg')
L.append(pd.DataFrame(dict(name='TOI-'+t.TOI.astype(str),ra=c.ra.deg,dec=c.dec.deg,P=t['Period (days)'],dep=t['Depth (ppm)']/1e6,disp=t['TFOPWG Disposition'].fillna('').astype(str))))
t=pd.read_csv('cat/ctoi.csv');c=SkyCoord(t.RA.values,t.Dec.values,unit=('hourangle','deg')) if not pd.api.types.is_numeric_dtype(t.RA) else SkyCoord(t.RA.values,t.Dec.values,unit='deg')
L.append(pd.DataFrame(dict(name='CTOI-'+t['CTOI'].astype(str),ra=c.ra.deg,dec=c.dec.deg,P=t['Period (days)'],dep=t['Depth ppm']/1e6,disp=t['TFOPWG Disposition'].fillna('').astype(str))))
k=pd.read_csv('cat/koi.csv',comment='#');L.append(pd.DataFrame(dict(name=k.kepoi_name,ra=k.ra,dec=k.dec,P=k.koi_period,dep=k.koi_depth/1e6,disp='KOI '+k.koi_disposition)))
k=pd.concat(L,ignore_index=True).dropna(subset=['ra','dec']);k.to_parquet('cat/knownlist.parquet')
i,s,_=SkyCoord(k.ra.values,k.dec.values,unit='deg').match_to_catalog_sky(SkyCoord(d.ra.values,d.dec.values,unit='deg'))
k['source_id']=d.source_id.values[i];k['sep']=s.arcsec;k=k[k.sep<4];m=k.merge(d,on='source_id',suffixes=('_k',''));m.to_parquet('cat/known.parquet')
print(len(m),m[m.dep>.008][['name','disp','P','dep','rp','R','nsec','sep']].sort_values('rp').to_string())
