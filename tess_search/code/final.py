"""Final verdicts -> status.json, candidates.csv, eclipsing_binaries.csv"""
import sys,json,re,subprocess,shutil,os;sys.path.insert(0,'code');import triage,pandas as pd
O='/home/user/demapp/tess_search/results/';S=dict(triage.S)
C='candidate, no earlier report found (TOI, CTOI, ExoFOP, VSX, SIMBAD, Zenodo and public GitHub repositories; VizieR unchecked)'
pub=lambda w:'already reported: '+w
P306=pub('306-candidate list, Zenodo 25672450');LAS=pub('Lastovka et al. 2026, Zenodo 23504163');T10=pub('TESS Ten Thousand eclipse catalogue (via Zenodo 23986126)')
S.update({t:P306 for t in '1100994390 138418998 154452662 235668149 274676955 457108515'.split()});S.update({t:LAS for t in '219765998 219774789 219854818 233212125 255807400'.split()});S.update({t:T10 for t in '23673045 392385763'.split()})
S.update({'219762726':'already reported and rejected as a nearby false positive (Lastovka et al. 2026)','406537067':pub('Zenodo 25676476'),'72516862':pub('Zenodo 24429673'),'8353650':pub('Zenodo 25856461'),'43216578':pub('Zenodo 25682404, as a probable double star'),'468784322':pub('eclipsing binary, Zenodo 25655484'),
'316822151':'not ours to claim: no published report found, but another team has HPF spectra on ExoFOP; about 1.2 RJ on an M dwarf',
'18536343':'eclipsing binary: strong out-of-eclipse variation','1920619810':'likely eclipsing binary: about 9 percent deep, signal fits a neighbour better','391861345':'rejected: depth not repeatable','103099997':'uncertain: a star 4.6 arcsec away fits as well','379632242':'uncertain: transit too long for the star (density off by 1.1 dex)'})
S.update({'1400897859':'uncertain: host ambiguous, star 2.1 arcsec away is 1.8 mag brighter','840770678':'uncertain: unresolved star 1.2 arcsec away','462870995':'uncertain: star 5.1 arcsec away fits as well','69461733':'uncertain: crowded, several stars within 3 arcsec','198511758':'uncertain: Gaia DR4 orbit of 414 d shows a massive companion','172534565':'uncertain: only two dips (54.1 d)','18475926':'uncertain: weak, S/N 12','219726484':'uncertain: weak, S/N 14'})
for t,g,f,z in triage.keep:
    if t not in S and float(f['ruwe'])>3: S[t]=f"uncertain: Gaia fit poor (RUWE {f['ruwe']}), probably an unresolved double star"
new={t:'' for t in '288469671 284190028 159346961 88776521 388813109 230287722 130256188 401422399 237236154'.split()}
new.update({'323126559':'; weaker: transit longer than expected for the star','357718394':'; weaker: brighter star 4.4 arcsec away, probably a bound companion','8117053':'; weaker: event depths scatter','157588688':'; weaker: size uncertain','2007806338':'; weaker: companion star 2.1 arcsec away','125579832':'; weaker: near-grazing, faint star 1.0 arcsec away','27460778':'; weaker: only 5 transits'})
old={t:'' for t in '264076399 219518777 298602134 376926230 468874215 159888695 232979864 230006777 156494322'.split()};old.update({'149363410':'; weaker: active emission-line star','219489489':'; weaker: one of 18 events far too deep'})
old['468874215']='; weaker: in VSX as a variable of unknown type (Gaia, 2.1 h period, unrelated to the dip period)'
old['219518777']="; another searcher's eclipse-checking code names this star (Zenodo 25244484), no published result found"
S.update({t:C+w for t,w in {**old,**new}.items()})
# matches found when the larger Zenodo files and GitHub repositories were read (same star and same period)
DUP={'88776521':'GitHub ogienet/ogiebo-survey and macrogrants/skydex, as Ogiebo-31, 2026-12-24','130256188':'GitHub macrogrants/skydex, 61 giant-planet candidates, 2026-12-27','156494322':'Artemis planet candidates v12, Zenodo 25875509, 2027-01-01'}
OG='GitHub ogienet/ogiebo-survey, 2026-12-28 or earlier'
DUP.update({'288469671':OG+', as Ogiebo-123','264076399':OG+', listed as a signal with an unclear result','159346961':OG+', listed as a signal that passed its tests but fell below its planet-odds limit','219489489':OG+', listed as a signal below its planet-odds limit',
'2007806338':'eclipsing binary, listed under the star 2.1 arcsec away, TIC 2007806329 (Kostov et al. 2025)','379632242':OG+', as Ogiebo-62','219726484':'PHANTOM candidate, Zenodo 25882057, 2027-01-01','258875279':'Zenodo 25672450 candidate list','400709629':'Zenodo 25672450 candidate list'})
S['157588688']='likely eclipsing binary: red dwarf plus white dwarf; on two lists of such pairs (Li et al. 2025; Srinivas 2026, Zenodo 24609160)';old.pop('157588688',None);new.pop('157588688',None)
for t,w in DUP.items(): S[t]=pub(w);old.pop(t,None);new.pop(t,None)
left=[t for t,*_ in triage.keep if t not in S];print('unassigned',left)
subprocess.run(['ve/bin/python','code/save.py',json.dumps(S)],check=True)
A=pd.read_parquet('cat/all.parquet',columns=['source_id','ra','dec','parallax']).set_index('source_id');R=pd.read_parquet('pass.parquet').drop_duplicates('gaia').set_index('gaia');o=[]
for t,w in {**old,**new}.items():
    f=json.load(open(f'plots/fit_{t}.json'));g=int(f['gaia']);a=A.loc[g];o.append(dict(TIC=t,gaia_dr3=str(g),ra=round(a.ra,5),dec=round(a.dec,5),Tmag=round(R.tmag[g],2),distance_pc=round(1000/a.parallax),star_radius_Rsun=round(R.R[g],3),period_d=round(f['P'],5),t0_btjd=round(f['t0'],4),radius_RJ=round(f['Rp_RJ'],2),radius_err_RJ=round(f['Rp_sig'],2),snr=round(f['sn']),sectors=f.get('nsec'),strength='weaker' if 'weaker' in w else 'stronger',note=w.strip('; ')));shutil.copy(f'plots/fit_{t}.png',O+'plots/')
D=pd.DataFrame(o).sort_values(['strength','snr'],ascending=[True,False]);D.to_csv(O+'candidates.csv',index=False);print(D.drop(columns=['gaia_dr3','ra','dec']).to_string())
v=pd.read_csv(O+'vetted_signals.csv',dtype={'gaia':str,'tic':str});e=v[v.status.str.contains('eclipsing binary',case=False)&~v.status.str.contains('^already|earlier|reported',case=False)];e[['tic','gaia','P','t0','all_dep','status','zenodo_records_mentioning']].to_csv(O+'eclipsing_binaries.csv',index=False);print(len(e),'EBs')
for w in('^candidate','^uncertain','^already','eclipsing binary','not seen','another star','needs review','not confirmed'): print(w,v.status.str.contains(w).sum())
