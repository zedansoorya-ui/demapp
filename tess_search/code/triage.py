"""Apply the same fixed cuts to every reviewed signal; prints survivors, writes st_final.json."""
import re,json,sys
S={};keep=[];unc=[]
for l in open('review_final.txt'):
    a,b=l.split(' | ',1);t,g=a.split()[:2];f=dict(re.findall(r'(\w+)=(\S+)',a));z=re.search(r'zen: (.*)',l);zen=z[1] if z else ''
    if not b.startswith('-'): S[t]='already listed: '+b.split(' [')[0].strip()[:90];continue
    if 'no fit' in a: unc.append((t,'no fit'));S[t]='unresolved: no usable fit';continue
    R,Rs=map(float,f['Rp'].split('±'));q={k:float(f[k]) for k in('k','b','sn','oe','s05','P','R','ruwe','ic','dep')};ms,ph=map(float,f['ms'].split('@'))
    if q['sn']<10: S[t]=f"not confirmed in own fit (S/N {q['sn']:.0f})"
    elif q['s05']>=3.5: S[t]=f"likely eclipsing binary: {q['s05']:.1f} sigma secondary at phase 0.5"
    elif q['oe']>=3.5: S[t]=f"likely eclipsing binary: odd/even depths differ by {q['oe']:.1f} sigma"
    elif R-Rs>1.3: S[t]=f"likely eclipsing binary: companion radius {R:.2f} RJ"
    elif q['k']+q['b']>1.0 and Rs>.15: S[t]=f"uncertain: grazing, size unknown ({R:.2f}+-{Rs:.2f} RJ)";unc.append((t,S[t]))
    elif ms>=4: S[t]=f"uncertain: {ms:.1f} sigma dip at phase {ph}";unc.append((t,S[t]))
    else: keep.append((t,g,f,zen))
json.dump(S,open('st_final.json','w'))
if __name__=='__main__':
    print(len(S),'decided',len(keep),'kept');[print(u) for u in unc]
    for t,g,f,z in keep: print(t,g,f['P'],'T',f['T'],'R',f['R'],'dep',f['dep'],'ic',f['ic'],'nev',f['nev'],'ru',f['ruwe'],'Rp',f['Rp'],'b',f['b'],'sn',f['sn'],'oe',f['oe'],'ms',f['ms'],z)
