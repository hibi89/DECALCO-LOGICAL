"""Three-way coverage on a physical grid. Sealed purposes on small logic circuits."""
import random,itertools,json,statistics,operator
from statistics import mean
R=random.Random
def cover(marks):
    g=[0]*25
    seen=set()
    x=y=d=0
    for t in range(1,35):
        if t==6:
            for p,v in marks:g[p]=v
        p=y*5+x;seen.add(p)
        if len(seen)==25:return t
        d=(d+(0,1,-1,0)[g[p]])%4
        g[p]=(g[p]+1)%4
        x=(x+(0,1,0,-1)[d])%5
        y=(y+(1,0,-1,0)[d])%5
    return 35

def triples(r,method):
    if method=='random':return [tuple(r.randrange(5) for _ in range(3)) for _ in range(125)]
    a=list(itertools.product(range(5),repeat=3));r.shuffle(a)
    return a
# Three distinct cells from a known motif. Each axis has five position/state options.
options=[[(4,2),(4,1),(4,3),(3,1),(3,2)],
         [(23,2),(23,1),(23,3),(22,1),(22,2)],
         [(24,2),(24,1),(24,3),(19,1),(19,2)]]
good=set()
for t in itertools.product(range(5),repeat=3):
    parts=[v[i] for i,v in zip(t,options)]
    if cover(parts)<34 and all(cover([p])>=34 for p in parts):good.add(t)
def first(seq):return next((i for i,x in enumerate(seq,1) if x in good),126)
runs=[[first(triples(R(11000+i),m)) for m in ('random','cover')] for i in range(500)]
print('11',len(good),[(mean(col),sum(n<=125 for n in col)) for col in zip(*runs)])
# 5 source wires, 5 choices of binary operation at each of two junctions.
wires=[sum(x[j]<<i for i,x in enumerate(itertools.product([0,1],repeat=5))) for j in range(5)]
def op(a,b,k):return (a&b,a|b,a^b,a&~b,b&~a)[k]
def circuit(p):
    x,y,z,u,v=p
    return op(op(wires[x],wires[y],u),wires[z],v)
def purposes(t):
    # All 32 possible inputs, exact truth tables only.
    x,y,z=t
    return [op(op(wires[x],wires[y],k),wires[z],k) for k in range(3)]+[wires[x]&~wires[y],wires[z]&~wires[x]]
def judge(pool,goals,target):
    hits={circuit(p) for p in pool}
    return [int(goals[target] in hits),sum(g in hits for j,g in enumerate(goals) if j!=target),len(hits)]
def pool(r,mode):
    # A polynomial array over five symbols covers each 3-column projection once.
    if mode=='uniform':return [tuple(r.randrange(5) for _ in range(5)) for _ in range(125)]
    if mode=='distinct':return [(*r.sample(range(5),3),r.randrange(5),r.randrange(5)) for _ in range(125)]
    shifts=[r.sample(range(5),5) for _ in range(5)]
    arr=[tuple(shifts[i][(a+b*i+c*i*i)%5] for i in range(5)) for a,b,c in triples(r,'cover')]
    for idx in itertools.combinations(range(5),3):
        assert len({tuple(p[k] for k in idx) for p in arr})==125
    return arr
def episode(i):
    hidden=R(32000+i)
    order=hidden.sample(range(5),3)
    target=hidden.randrange(5)
    blind=[pool(R(i+40000),m) for m in ['uniform','cover','distinct']]
    # Reveal the target to the guided arm: confine inputs to its source wires.
    relevant=order if target<3 else (order[:2] if target==3 else order[::2])
    r=R(i+40000)
    guided=[(*r.choices(relevant,k=3),r.randrange(5),r.randrange(5)) for _ in range(125)]
    goals=purposes(order)
    return [order,target,[judge(p,goals,target) for p in blind+[guided]]]
episodes=[episode(i) for i in range(400)]
learn=episodes[:100];test=episodes[100:]
winner=max(range(3),key=lambda m:sum(row[2][m][1] for row in learn))
for part in [learn,test]:
    print('20',winner,[[sum(c) for c in zip(*[row[2][j] for row in part])] for j in range(4)])
json.dump({'11':runs,'synergies':sorted(good),'20':episodes,'selected':winner},open('design.json','w'))
# Additional comparison after the first 400 rounds. New seeds; no reselection.
def retest(i):
    order,target,rows=episode(i)
    r=R(47000+i)
    choices=list(itertools.product(range(5),repeat=5))
    extra=judge(r.sample(choices,125),purposes(order),target)
    return [rows[0],rows[winner],extra,rows[3]]
series=[retest(i) for i in range(1000,2200)]
print('additional 1200',[[sum(x) for x in zip(*col)] for col in zip(*series)])
print('blocks', [sum(v[1][1]-v[0][1] for v in series[i:i+300]) for i in range(0,1200,300)])
json.dump(series,open('repeat.json','w'))
