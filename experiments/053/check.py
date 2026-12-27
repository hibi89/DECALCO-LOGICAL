from itertools import permutations,combinations
from pathlib import Path
from random import Random
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'051'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'052'))
from one import sim,write
from minimum import minimum_marks
from cold import demotions

def cold_run(init,q,marks,c):
    a=list(init)
    for x in marks:
        a.remove(x);a.insert(0,x)
    return sim(a,q,cap=c)
def test():
    rows=[]
    for c in range(2,6):
        a=tuple(range(c));cases=trials=damaged=0
        for n in range(1,c+1):
            for q in permutations(range(c+n),n):
                fresh=[x for x in q if x>=c]
                if fresh!=list(range(c,c+len(fresh))):continue
                cases+=1
                unused=[x for x in a if x not in q]
                goal=(len(fresh),sim(a,q)[1])
                marks=demotions(a,q,c)
                assert cold_run(a,q,marks,c)==goal

                for i in range(len(unused)+1):
                    for picked in combinations(unused,i):
                        trials+=1
                        v,end=cold_run(a,q,picked,c)
                        if v==goal[0]:
                            assert i>=len(marks)
                            damaged+=int(end!=goal[1])
        rows.append(dict(cap=c,cases=cases,subsets=trials,optimal_cost_different_state=damaged))
        print(rows[-1])
    write('checks',rows)
    for c in range(2,257):
        a=list(range(c));q=[c,*range(c-1)]
        m=demotions(a,q,c)
        assert m==[c-1] and sim(a,q)[0]==c and cold_run(a,q,m,c)==(1,sim(a,q)[1])
    for a,q,c in [([],[],1),(['A'],['A','B'],2),(['a','b','c'],['x','y','a','a'],4)]:
        assert cold_run(a,q,demotions(a,q,c),c)==(len(set(q)-set(a)),sim(a,q,cap=c)[1])
def data():
    edges=list(csv.reader(open('../049/edges.csv',encoding='utf8')))[1:]
    rows=[];best=0
    for seed in [0,*range(60000,60100)]:
        e=edges.copy()
        if seed:Random(seed).shuffle(e)
        seq=[x for pair in e for x in pair]
        for c in (4,8,16,32):
            a=();base=protected=cold=hot=one=ones=cheaper=0
            for i in range(0,len(seq),c):
                q=seq[i:i+c]
                b,end=sim(a,q,cap=c)
                m=demotions(a,q,c);h=minimum_marks(a,q,c)
                t,ef=cold_run(a,q,m,c)
                assert ef==end and t==len(set(q)-set(a))
                v,ev=cold_run(a,q,m[:1],c)
                assert ev==end and t<=v<=b
                if b-v>best:
                    best=b-v;example=(seed,c,i+1,a,q,m[:1],b,v)
                cheaper+=min(len(m),len(h));base+=b;protected+=t;hot+=len(h);cold+=len(m);one+=v;ones+=bool(m)
                a=end
            rows.append(dict(seed=seed,cap=c,base=base,minimum_reads=protected,
                saved=base-protected,hot_marks=hot,cold_marks=cold,cold_net=base-protected-cold,
                single_reads=one,single_marks=ones,single_net=base-one-ones,cheaper=cheaper,net=base-protected-cheaper))
    print('example',example)
    for c in (4,8,16,32):
        g=[r for r in rows if r['cap']==c]
        print(g[0])
        print([sum(r[k] for r in g[1:])/100 for k in g[0]])
    write('results',rows)
if __name__=='__main__':test();data()
