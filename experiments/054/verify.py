from optimize import sim,profits,solve,write
from itertools import permutations,combinations,product

def subset_check():
    rows=[]
    for c in range(2,6):
        cases=tests=0
        init=tuple(range(c))
        for n in range(1,c+1):
            for q in permutations(range(c+n),n):
                fresh=[x for x in q if x>=c]
                if fresh!=list(range(c,c+len(fresh))):continue
                cases+=1
                single,best=list(profits(init,q,c))[-1]
                old,end=sim(init,q)
                actual=(0,0);once=0
                for k in range(c+1):
                    for keys in combinations(init,k):
                        tests+=1
                        order=[x for x in keys if x not in q]+[x for x in init if x not in keys]+[x for x in keys if x in q]
                        new,state=sim(order,q)
                        if state!=end:continue
                        actual=max(actual,(old-new-k,-k))
                        if k==1:once=max(once,old-new-k)
                assert actual==best and once==single,(init,q,actual,best,once,single)
        rows.append(dict(C=c,cases=cases,tests=tests))
        print(rows[-1],flush=True)
    write('subset',rows)
def partition_check():
    # Independently enumerate all cuts and all initial changes, including mixed ones.
    from functools import lru_cache
    @lru_cache(None)
    def visit(c,cache,seq):
        if not seq:return 0
        answer=10**6
        for size in range(1,min(len(seq),c)+1):
            prefix=seq[:size]
            _,end=sim(cache,prefix,cap=c)
            for bits in product([0,1],repeat=len(cache)):
                use=[x for x,y in zip(cache,bits) if y]
                start=[x for x in use if x not in prefix]+[x for x in cache if x not in use]+[x for x in use if x in prefix]
                reads,final=sim(start,prefix,cap=c)
                if end==final:answer=min(answer,reads+sum(bits)+visit(c,end,seq[size:]))
        return answer
    cases=0
    for n in range(1,8):
        for s in product(range(3),repeat=n):
            r,_,_=solve(s,2)
            assert r['base']-r['net']==visit(2,(),s)
            cases+=1
    from random import Random
    rng=Random(61555)
    for c in [3,4]:
        for _ in range(500):
            s=tuple(rng.choices(range(c+2),k=14))
            r,_,_=solve(s,c)
            assert r['base']-r['net']==visit(c,(),s)
            cases+=1
    print(cases,flush=True)
if __name__=='__main__':subset_check();partition_check()
