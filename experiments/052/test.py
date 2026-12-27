from minimum import minimum_marks
from pathlib import Path
import sys,csv
from random import Random
from itertools import combinations,permutations
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'051'))
from one import sim,write

def exact():
    rows=[]
    for c in range(2,6):
        a=tuple(range(c));cases=subsets=0
        for n in range(1,c+1):
            for q in permutations(range(c+n),n):
                fresh=tuple(x for x in q if x>=c)
                if fresh!=tuple(range(c,c+len(fresh))):continue
                hot=tuple(x for x in a if x in q)
                m=set(minimum_marks(a,q,c))
                goal=sim(a,q,hot)
                cases+=1
                for k in range(len(hot)+1):
                    for selected in combinations(hot,k):
                        subsets+=1
                        works=sim(a,q,selected)==goal
                        assert works==(m<=set(selected)),(a,q,m,selected)
        rows.append(dict(capacity=c,cases=cases,subsets=subsets))
        print(rows[-1])
    write('subsets',rows)
    for c in range(2,257):
        q=[c,*range(1,c-1),0]
        init=list(range(c))
        assert minimum_marks(init,q,c)==init[:-1]
        assert sim(init,q)[0]==2 and sim(init,q,init[:-1])[0]==1

def dataset():
    edges=list(csv.reader(open('../049/edges.csv',encoding='utf8')))[1:]
    rows=[]
    for seed in [0,*range(59000,59100)]:
        jobs=edges.copy()
        if seed:Random(seed).shuffle(jobs)
        seq=[k for edge in jobs for k in edge]
        for c in [4,8,16,32]:
            cache=();base=cost=full=marks=extra=longest=0
            for i in range(0,len(seq),c):
                block=seq[i:i+c]
                m=minimum_marks(cache,block,c)
                hot=set(block)&set(cache)
                old,end=sim(cache,block,cap=c)
                new,final=sim(cache,block,m,c)
                assert final==end and new==len(set(block)-set(cache))
                assert new<=old and old-new<=len(m)<=len(hot)
                base+=old;cost+=new;marks+=len(m);full+=len(hot)
                extra+=len(m)-(old-new);longest=max(longest,len(m))
                cache=end
            rows.append(dict(seed=seed,C=c,base=base,protected=cost,gain=base-cost,
                             full=full,minimum=marks,extra=extra,max_batch=longest))
    write('results',rows)
    for c in [4,8,16,32]:
        group=[r for r in rows if r['C']==c]
        print(group[0])
        print({k:sum(r[k] for r in group[1:])/100 for k in group[0] if k not in ('C','seed')})
def check():
    for a,q,c in [([],[],1),([1,2],[3,1,1],4),([1],[1],1),([1,2],[2,3,2],2)]:
        m=minimum_marks(a,q,c)
        assert sim(a,q,m,c)==sim(a,q,set(q)&set(a),c)
    for a,q,c in [([1,1],[],2),([1,2],[],1),([],[1,2,3],2),([],[],0)]:
        try:minimum_marks(a,q,c)
        except ValueError:continue
        raise AssertionError()
if __name__=='__main__':
    check();exact();dataset()
