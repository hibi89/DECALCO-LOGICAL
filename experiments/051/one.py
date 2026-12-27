from itertools import product,permutations
from pathlib import Path
from random import Random
from collections import Counter
import csv

def sim(init,req,marks=(),cap=None):
    limit=cap or len(init);cache=list(init)
    for x in marks:
        if x in cache:
            cache.remove(x);cache.append(x)
    cost=0
    for x in req:
        if x in cache:cache.remove(x)
        else:
            if len(cache)==limit:cache.pop(0)
            cost+=1
        cache.append(x)
    return cost,tuple(cache)
def write(name,rows):
    with open(name+'.csv','w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def exact():
    rows=[]
    for c in range(2,7):
        init=tuple(range(c))
        right=Counter();wrong=Counter();tests=folds=0
        for n in range(1,c+1):
            # Relative order of fresh identities is immaterial. Use canonical labels.
            for seq in permutations(range(c+n),n):
                fresh=tuple(x for x in seq if x>=c)
                if fresh!=tuple(range(c,c+len(fresh))):continue
                base=sim(init,seq)[0]
                first=next((x for x in seq if x in init),None)
                for x in init:
                    diff=base-sim(init,seq,[x])[0]
                    (right if x in seq else wrong)[diff]+=1
                    if first==x:assert diff>=0
                    tests+=1
        assert max(right)==1 and min(right)==-max(0,c-3)
        assert max(wrong)==0 and min(wrong)==1-c
        if c<=4:
            for n in range(1,7):
                for seq in product(range(c+1),repeat=n):
                    short=tuple(dict.fromkeys(seq))
                    if len(short)>c:continue
                    for mark in [(),*((x,) for x in init)]:
                        assert sim(init,seq,mark)[0]==sim(init,short,mark)[0]
                        folds+=1
        rows.append(dict(cap=c,tests=tests,repetitions=folds,right_best=max(right),right_worst=min(right),
                         wrong_best=max(wrong),wrong_worst=min(wrong)))
        print(rows[-1],flush=True)
    write('exact',rows)
def construct():
    rows=[]
    for c in range(2,257):
        init=tuple(range(c));mark=[0]
        good=(c,0)
        bad=(c,*range(1,c-1),0) if c>3 else (0,)
        false=(c,*range(1,c))
        def delta(q):return sim(init,q)[0]-sim(init,q,mark)[0]
        a,b,d=map(delta,[good,bad,false])
        assert (a,b,d)==(1,-max(0,c-3),1-c)
        rows.append(dict(cap=c,right_best=a,right_worst=b,wrong_worst=d))
    write('construct',rows)
def dataset():
    edges=list(csv.reader(open('../049/edges.csv',encoding='utf8')))[1:]
    rows=[]
    for seed in [0,*range(58000,58100)]:
        a=edges.copy()
        if seed:Random(seed).shuffle(a)
        seq=[x for pair in a for x in pair]
        state=()
        for pos in range(0,len(seq),8):
            req=seq[pos:pos+8]
            hot=list(dict.fromkeys(x for x in req if x in state))
            unused=[x for x in state if x not in req]
            base,end=sim(state,req,cap=8)
            vals={}
            for m,marks in [('first',hot[:1]),('last',hot[-1:]),('all',hot),('wrong',unused[:1])]:
                cost,after=sim(state,req,marks,8)
                vals[m]=base-cost
                if m=='all':assert after==end
            assert vals['first']>=0 and vals['all']>=max(vals.values()) and vals['wrong']<=0
            rows.append(dict(seed=seed,start=pos+1,hot=len(hot),unused=len(unused),base=base,**vals))
            state=end
    summary=[]
    for seed in [0,*range(58000,58100)]:
        group=[r for r in rows if r['seed']==seed]
        for m in ['first','last','all','wrong']:
            ds=[r[m] for r in group if r['unused' if m=='wrong' else 'hot']]
            summary.append(dict(seed=seed,method=m,eligible=len(ds),win=sum(d>0 for d in ds),tie=ds.count(0),
                                loss=sum(d<0 for d in ds),gain=sum(ds),worst=min(ds),best=max(ds)))
    write('observed',summary)
    for m in ['first','last','all','wrong']:
        for original in [True,False]:
            g=[r for r in summary if r['method']==m and (r['seed']==0)==original]
            print(m,original,[sum(r[k] for r in g) for k in ['eligible','win','tie','loss','gain']],min(r['worst'] for r in g))
if __name__=='__main__':
    exact();construct();dataset()
