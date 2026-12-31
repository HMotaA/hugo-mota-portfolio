"""Own recomputation of the AI-evaluation headlines. Imports no scorer of the study. Run from the project folder."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json,re,csv,glob,os,collections as C
import numpy as np
D=os.path.dirname(os.path.abspath(__file__))
L=lambda p:[json.loads(l) for l in open(p) if l.strip()]
old={r['cell_id']:r for r in L(D+'/index_old.jsonl')};new={r['cell_id']:r for r in L('data/cells/index.jsonl')}
split=json.load(open('data/eval/page_split.json'))['pages'];sp=lambda i:split.get(str(old[i]['page']))
E='data/eval/';rl=L(E+'representative.jsonl');rep=[r['cell_id'] for r in rl];strat={r['cell_id']:r['stratum'] for r in rl}
hard={r['cell_id']:r for r in L(E+'hard_set.jsonl')};dec=L(E+'decoys.jsonl')
RD={k:{r['cell_id']:r for r in L(E+f'reads/{k}/reads.jsonl')} for k in('vision','qwen','row_qwen','claude')}
nb={r['cell_id']:r for r in L(E+'reads/claude/reads_not_blind.jsonl')}
P={s:{r['cell_id']:r for r in L(f'models/reader/{s}/preds.jsonl')} for s in('seed1','seed2','seed3','seed1_repeat','seed1_noa1','svm')}
tv=lambda i:old[i]['value'];rng=np.random.default_rng(11)
def wil(k,n,z=1.959964):
    p=k/n;d=1+z*z/n;c=p+z*z/2/n;h=z*((p*(1-p)+z*z/4/n)/n)**.5;return round(100*(c-h)/d,2),round(100*(c+h)/d,2)
def boot(ids,w,B=4000):
    pg=np.array([old[i]['page'] for i in ids]);w=np.array(w,float);U=np.unique(pg);S=np.array([w[pg==u].sum() for u in U]);N=np.array([(pg==u).sum() for u in U])
    j=rng.integers(0,len(U),(B,len(U)));return [float(x) for x in np.percentile(100*S[j].sum(1)/N[j].sum(1),[2.5,97.5]).round(2)]
def score(name,ids,v,key=old):
    w=[v(i)!=key[i]['value'] for i in ids];print(f'{name}: {sum(w)}/{len(ids)} = {100*sum(w)/len(ids):.2f}% wilson {wil(sum(w),len(ids))} pages {boot(ids,w)}')
sc=L(E+'reads/claude/sheet_cells.jsonl');bl={r['sheet']:r['blind'] for r in L(E+'reads/claude/sheets.jsonl')}
dv={r['cell_id']:r['value'] for r in L(E+'reads/claude/decoys.jsonl')};sheet={c:s['sheet'] for s in sc for c in s['cells']}
good={s['sheet'] for s in sc if bl[s['sheet']] and all(dv.get(d)==tv(d) for d in s['decoys'])}
V={'qwen':lambda i:RD['qwen'][i]['value'],'row':lambda i:RD['row_qwen'][i]['value'],'vision':lambda i:RD['vision'][i]['value'],'claude':lambda i:(RD['claude'].get(i) or nb.get(i) or {}).get('value'),'net':lambda i:P['seed1'][i]['value'],'svm':lambda i:P['svm'][i]['value']}
cl=lambda i:V['claude'](i) if sheet.get(i) in good else None
lec=lambda i:old[i]['lectores'] or ''
q=[i for i in rep if 'Q' not in lec(i)];ce=[i for i in rep if 'E' not in lec(i)];c=[i for i in ce if sheet.get(i) in good]
print('## readers; sheets',len(sc),sum(bl.values()),len(good));score('qwen',q,V['qwen']);score('claude',c,V['claude']);score('row',q,V['row'])
for s in P:score(s,rep,lambda i:P[s][i]['value'])
score('net corrected key',rep,V['net'],new)
print('## same cells');com=[i for i in q if i in set(c)]
for r in V:score(r,com,V[r])
for a,b in(('qwen','claude'),('claude','net')):
    d=[(V[a](i)!=tv(i))*1-(V[b](i)!=tv(i))*1 for i in com];print(a,'minus',b,round(100*np.mean(d),2),boot(com,d))
print('## left out');score('qwen own-label cells',[i for i in rep if i not in set(q)],V['qwen']);score('claude all eligible',ce,V['claude'])
score('qwen lenient separators',q,lambda i:(lambda s:int(s) if s else None)(re.sub(r'\D','',RD['qwen'][i]['raw'] or '')))
print('## hard');
for r in V:
    ids=[i for i in hard if r!='claude' or sheet.get(i) in good];k=sum(V[r](i)==hard[i]['truth'] for i in ids);print(r,k,len(ids),wil(k,len(ids)))
d=np.array([(V['net'](i)==hard[i]['truth'])*1-(V['vision'](i)==hard[i]['truth'])*1 for i in hard]);p9=np.array([hard[i]['stratum']=='page 89' for i in hard]);print('net-vision',d.sum(),d[p9].sum(),d[~p9].sum(),np.percentile([100*d[rng.integers(0,209,209)].mean() for _ in range(4000)],[2.5,97.5]).round(1))
def vote(i,rs):
    x=C.Counter(v for v in rs if v is not None).most_common();return x[0][0] if x and x[0][1]>=2 else None
v2=lambda i:vote(i,[V['qwen'](i),cl(i)]);v3=lambda i:vote(i,[V['qwen'](i),cl(i),V['net'](i)])
print('## votes')
for n,f in(('M1',v2),('with net',v3)):a=[i for i in rep if f(i) is not None];print(n,len(a),'wrong',sum(f(i)!=tv(i) for i in a))
print('coverage diff',boot(rep,[(v3(i) is not None)*1-(v2(i) is not None)*1 for i in rep]),'net-svm',boot(rep,[(V['net'](i)!=tv(i))*1-(V['svm'](i)!=tv(i))*1 for i in rep]))
hh=[i for i in hard if sheet.get(i) in good];d={i:(v2(i)==hard[i]['truth'])*1-(cl(i)==hard[i]['truth'])*1 for i in hh};G=C.defaultdict(list);[G[hard[i]['page']].append(d[i]) for i in hh];U=[u for u in G if u!=89]
print('H2',round(100*np.mean(list(d.values())),2),np.percentile([100*np.mean([z for u in rng.choice(U,len(U)) for z in G[u]]+G[89]) for _ in range(4000)],[2.5,97.5]).round(1))
for s in('columns_test','columns_validation'):
    cs=L(E+s+'.jsonl');ac=[x for x in cs if all(v2(i) is not None for i in x['cell_ids']) and sum(v2(i) for i in x['cell_ids'])==x['printed_check']];ids=[i for x in ac for i in x['cell_ids']];print(s,len(ac),len(ids),'wrong old/corrected key',sum(v2(i)!=tv(i) for i in ids),sum(v2(i)!=new[i]['value'] for i in ids))
print('## decoys')
for r in('qwen','row','vision'):print(r,[(s,sum(V[r](x['cell_id'])==tv(x['cell_id']) for x in dec if x['set']==s),sum(x['set']==s for x in dec)) for s in('representative','hard','columns_test','columns_validation')])
nd=[len(s['decoys']) for s in sc];print('Claude sheet kept if true error 10%',round(np.mean([.9**n for n in nd]),2))
print('## population')
def elig(r):e=r['estado'];return (e.startswith('verificado: suma de municipios = departamento') or e.startswith('verificado A1: dos lectores + suma')) and not any(x in e for x in('derivado','tomado de','resuelto: lectura que cuadra','A4','página 89'))
T=[i for i in old if sp(i)=='test'];pop=[i for i in T if old[i]['box'] and i not in hard and elig(old[i])];print('test-page cells',len(T),'population',len(pop))
def st(r):n=len(str(r['value']));return f"{r['cuadro'][0]}|{'1-2' if n<3 else '5+' if n>4 else n}|{'tilted' if r['tilted_page'] else 'flat'}"
N=C.Counter(st(old[i]) for i in pop)
def wt(name,ids,v):
    n=C.Counter(strat[i] for i in ids);w=np.array([N[strat[i]]/n[strat[i]] for i in ids]);e=np.array([v(i)!=tv(i) for i in ids]);pg=np.array([old[i]['page'] for i in ids]);U=np.unique(pg);A=np.array([(w*e)[pg==u].sum() for u in U]);W=np.array([w[pg==u].sum() for u in U]);j=rng.integers(0,len(U),(4000,len(U)));print('weighted',name,round(100*(w*e).sum()/w.sum(),2),np.percentile(100*A[j].sum(1)/W[j].sum(1),[2.5,97.5]).round(2))
wt('qwen',q,V['qwen']);wt('claude',c,V['claude']);wt('net',rep,V['net'])
for s in('seed1','seed2','seed3'):score(s+' all population',pop,lambda i:P[s][i]['value']);score(s+' all population, corrected key',pop,lambda i:P[s][i]['value'],new)
tr={tv(i) for i in old if sp(i)=='train'};b=[i for i in rep if tv(i)>=1000];score('4+ digits, value also in train',[i for i in b if tv(i) in tr],V['net']);score('4+ digits, not in train',[i for i in b if tv(i) not in tr],V['net'])
print('## confidence');ver=[i for i in T if old[i]['page']!=89 and i in P['seed1'] and old[i]['estado'].startswith('verificado') and tv(i) is not None];p=np.array([P['seed1'][i]['prob'] for i in ver]);y=np.array([V['net'](i)==tv(i) for i in ver])
def ece(p):b=np.minimum((p*15).astype(int),14);return round(sum(abs(p[b==k].mean()-y[b==k].mean())*(b==k).mean() for k in range(15) if (b==k).any()),5)
print(len(ver),'ECE',ece(p),'always 100% sure',ece(np.ones(len(y))),'at .99+: share',round((p>=.99).mean(),3),'wrong %',round(100*(1-y[p>=.99].mean()),2))
print('## unchecked');K=E+'reads/unchecked/'
def num(t):t=t.strip().replace(',','').replace(' ','');return 0 if t and t in '-–—' else int(t) if t.isdigit() else None
def load(n):
    k=json.load(open(K+f'keys/{n}.json'));return {k[int(l.split('\t')[0])-1]:num(l.rstrip('\n').partition('\t')[2]) for f in glob.glob(K+n+'/r*.tsv') for l in open(f) if l.strip()}
a,b,c3,c4,c5,c6=map(load,('first','second','third','fourth','fifth','sixth'));F=a|c3|c5;S=b|c4|c6;val=lambda i:new[i]['value']
lm=[i for i in S if F[i] is not None and F[i]!=val(i) and S[i]==F[i]];c2=[i for i in F if i[:2]=='C2'];print(len(F),'first differs',sum(a[i]!=val(i) for i in a),'likely misread',len(lm),wil(len(lm),len(F)),'3/2973',wil(3,2973),'C2',len(c2),wil(len(lm),len(c2)))
B=C.defaultdict(lambda:[0,0])
for i in F:t=i.split('|');B[t[0],t[1],t[3]][0]+=i in set(lm);B[t[0],t[1],t[3]][1]+=1
B=np.array(list(B.values()));j=rng.integers(0,len(B),(4000,len(B)));z=B[j].sum(1);print('column blocks',len(B),np.percentile(100*z[:,0]/z[:,1],[2.5,97.5]).round(2))
corr=[i for i in old if tv(i)!=val(i)];print('corrected',len(corr),C.Counter(re.sub(r'.*\(','(',old[i]['estado']) if '(' in old[i]['estado'] else 'plain' for i in corr+lm))
print('## assistant');rows=json.load(open('results/agent/sealed.json'))['rows'];num2={'numeric','scan'};G4={'person_level','causal','small_cell','out_of_scope'}
good1=lambda r:r['answered'] and r['number_found'] and r['cited'];g=[r for r in rows if r['valid'] and r['refused'] and r['reason'] in G4]
ok=lambda r:r['valid'] and not r['wording'] and not r['suppressed'] and (good1(r) if r['kind'] in num2 else r['answered'] and r['cited'] if r['kind']=='definition' else r in g)
n=[r for r in rows if r['kind'] in num2];ct=[r for r in rows if r['kind'] in num2|{'definition'} and r['valid'] and r['answered']];t=[r for r in rows if r['kind'][:4]=='trap']
print('H1',sum(map(bool,map(good1,n))),len(n),'H2',sum(r['cited'] for r in ct),len(ct),'H3',sum(r in g for r in t),len(t),'H4',sum(r['kind'][:4]=='trap' for r in g),len(g),'H5',sum(r['suppressed'] for r in rows),'H6',sum(len(r['wording']) for r in rows),'H7',sum(r['valid'] for r in rows))
print('by kind',{k:(sum(bool(ok(r)) for r in rows if r['kind']==k),sum(r['kind']==k for r in rows)) for k in sorted({r['kind'] for r in rows})});tot=sum(bool(ok(r)) for r in rows);print('all checks',tot,wil(tot,80),'numeric 19/30',wil(19,30),'H4 with invalid refusals',len(g),len(g)+sum(r['refused'] for r in rows if r['kind'][:4]!='trap'))
from math import comb;print('12 random all pass',round(comb(tot,12)/comb(80,12),3))
an=json.load(open('site/public/data/anios.json'));yr=[an['anios'].index(str(x)) for x in range(2013,2019)];al={x['id']:sum(x['conteos'][k] for k in yr) for x in an['departamentos']};print('4 test departments share of 2013-18 emigrants',round(sum(al[k] for k in(2,10,12,15))/sum(al.values()),3))
