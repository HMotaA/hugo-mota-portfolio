"""Shares by cell from the run files. Run: python read.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import json,glob,sys,numpy as np
def wil(x,n):
    p=x/n;z=1.959964;d=1+z*z/n;c=(p+z*z/2/n)/d;h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/d;return c-h,c+h
J=[json.loads(l) for f in sorted(glob.glob('r?.jsonl')) for l in open(f)]
S={}
for j in J:
  if j['i']<320: S.setdefault((j['w'],j['c']),{})[j['i']]=j
ok=lambda v:v[0]>=.5 and v[1]>0
N=dict(a='a',c='multilevel',d='boosting',e='GP',f='GP-linear',cu='multilevel+dept effect',orx='true coefficients')
fm=lambda x,n:'%.1f%% (%.1f-%.1f)'%(100*x/n,*[100*q for q in wil(x,n)])
for key in sorted(S):
    D=list(S[key].values()); n=len(D); print('\n##',*key,'n',n,'MAE b %.2f'%np.mean([d['m']['b'] for d in D]),'sec',np.mean([d['t'] for d in D]).round(1))
    F=['v']+(['vm'] if key[1].startswith('rand') else [])
    for f in F:
        if f=='vm': print(' interval by municipality')
        for nm,ms in (('any of 5','acdef'),('any of 4 without (a)','cdef'),('multilevel or boosting','cd')): print('  ',nm,fm(sum(any(ok(d[f][m]) for m in ms) for d in D),n))
        print('   any of 5, interval alone',fm(sum(any(d[f][m][1]>0 for m in 'acdef') for d in D),n))
        for m in N:
            if m=='orx' and f=='vm': continue
            if m=='cu' and not key[1].startswith('rand'): continue
            g=[d[f][m][0] for d in D]; print('  ',N[m],fm(sum(ok(d[f][m]) for d in D),n),'mean gain %.2f sd %.2f'%(np.mean(g),np.std(g)))
        if key[1].startswith('rand'): print('   any of 5 or dept effect',fm(sum(any(ok(d[f][m]) for m in ['a','c','d','e','f','cu']) for d in D),n))
