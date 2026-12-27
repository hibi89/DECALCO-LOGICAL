"""Replay the deterministic measurements without rewriting the timing samples."""
import csv,re
from followup import lookup,fast
from run import tasks,fold,prepare,metrics,ordered,schedule,search,parse,raw
def read(name):
    with open(name+'.csv',encoding='utf8') as f:return list(csv.DictReader(f))
def check(row,expected):
    assert all(str(v)==row[k] for k,v in expected.items()),(row,expected)
def groups(seed):
    return [([x for x in tasks if fold[x[0]]!=i],
             ordered([x for x in tasks if fold[x[0]]==i],seed)) for i in range(5)]
sc=[prepare(False),prepare(True)]
assert len(tasks)==155 and len(raw)==28
for train,test in groups(0):
    assert not {x[0] for x in train}&{x[0] for x in test}
for r in read('search'):
    seed=int(r['seed'])
    check(r,metrics(search(groups(seed),sc[int(r['masked'])],r['method'],seed)))
for r in read('jobs'):
    seed=int(r['seed'])
    check(r,schedule(ordered(tasks,seed),r['method'],int(r['capacity']),seed)[0])
for r in read('followup'):
    seed,n=int(r['seed']),int(r['n'])
    check(r,metrics(lookup(groups(seed),sc[0],n)))
    jobs=ordered(tasks,seed)
    reads,order=fast(jobs,n)
    check(r,dict(reads=reads))
    if n in (-1,0,3):
        assert order==schedule(jobs,{-1:'input',0:'history',3:'three'}[n],4,seed)[1]
for n in (-1,0,3):
    res=lookup(groups(0),sc[0],n)
    for numbered in (True,False):
        subset=[t for t in res if bool(re.search(r'(?<!\d)\d{3}(?!\d)',t[3]))==numbered]
        print(n,numbered,len(subset),metrics(subset))
for k in raw:
    for s,q,d in parse(k)[1]:
        assert s==k and d in raw
print('OK: 310 searches, 651 schedules, 217 follow-ups')
