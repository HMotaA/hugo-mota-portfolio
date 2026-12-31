"""Read the search for boosting. Run: python boost.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import json,glob,numpy as np
from read import S,ok
print('==== boosting, World B: frozen run, then changed')
for v,b in (('normz0 line','line:0'),('both line','line:1')):
    A={j['i']:j for f in glob.glob('ab2_?.jsonl') for j in map(json.loads,open(f)) if j['c']==v}
    x=np.array([[S[('B',b)][i]['v']['d'][0],j['v']['d'][0],ok(S[('B',b)][i]['v']['d']),ok(j['v']['d'])] for i,j in A.items()]); n=len(x)
    print(v,'n',n,'gain %.2f -> %.2f ± %.2f; passes %.0f%% -> %.0f%%'%(x[:,0].mean(),x[:,1].mean(),x[:,1].std()/n**.5,100*x[:,2].mean(),100*x[:,3].mean()))
