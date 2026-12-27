"""Paired toy rooms. Integers 0,1,2 denote forward, right, left."""
import json, random, statistics, itertools
from statistics import mean
R=random.Random
dirs=(-16,1,16,-1)
floor={16*y+x for x in range(1,15) for y in range(1,15)}
def room(r):
    # Odd lattice corridors stay connected. Walls occupy only even/even positions.
    return frozenset(floor-set(r.sample(sorted(p for p in floor if p%2==0 and (p//16)%2==0),r.randint(5,42))))
def change(m,r):
    return frozenset(set(m)^{r.randrange(1,8)*32+r.randrange(1,8)*2})
def bot(r):
    return tuple(r.randrange(3) for _ in range(16))
def mutate(b,r):
    i=r.randrange(16)
    return b[:i]+((b[i]+r.randrange(1,3))%3,)+b[i+1:]
def walk(b,m,steps=600):
    p=17;d=1;hit=turn=0;seen={p};target=False;back=False
    for t in range(steps):
        q=p+dirs[d]
        v=b[8*(q not in m)+4*(q in seen)+2*(p+dirs[d-1] not in m)+int(t%7==0)]
        if v:
            d=(d+(1 if v==1 else -1))%4
            turn+=1
        elif q in m:
            p=q
            seen.add(p)
            target|=p==221
            back|=target and p==17
        else:hit+=1
    return seen,hit,turn,target,back
def score(b,ms):
    return mean(len(walk(b,m)[0])/len(m) for m in ms)
def train7(seed,evolve):
    r=R(seed); wall=R(seed+3456)
    maps=[room(wall) for _ in range(4)]
    champs=[bot(r) for _ in maps]
    for gen in range(7):
        new=[]
        for i,m in enumerate(maps):
            choices=[champs[i],champs[i-1]]+[mutate(champs[i],r) for _ in range(5)]
            new.append(max(choices,key=lambda b:len(walk(b,m)[0])))
        champs=new
        if evolve:
            for i,m in enumerate(maps):
                # Pick the more challenging of two nearby rooms.
                maps[i]=min((change(m,wall),change(m,wall)),key=lambda u:score(champs[i],[u]))
        else:
            for i,m in enumerate(maps):score(champs[i],[m]);score(champs[i],[m])
    return max(champs,key=lambda b:score(b,maps))
def pair(b,c,ms):
    return mean(len(walk(b,m,300)[0]|walk(c,m,300)[0])/len(m) for m in ms)
def novel(seed,kind):
    r=R(seed);mr=R(seed+42)
    env=[room(mr) for _ in range(2)]
    pop=[bot(r) for _ in range(16)]
    archive=[]
    for gen in range(5):
        feats=[[walk(b,m)[0] for m in env] for b in pop]
        def value(i):
            if kind=='score':return sum(map(len,feats[i]))
            return min(sum(len(a^b) for a,b in zip(feats[i],z)) for z in archive+feats[:i]+feats[i+1:])
        keep=sorted(range(16),key=value,reverse=True)[:4]
        archive.extend(feats[i] for i in keep)
        pop=[mutate(pop[i],r) for _ in range(4) for i in keep]
    return pop
def tasks(pop,ms):
    counts=[0]*3
    for b in pop:
        z=[walk(b,m) for m in ms]
        counts[0]+=mean(len(v[0])/len(m) for v,m in zip(z,ms))>=.35
        counts[1]+=mean(v[3] for v in z)>=.3
        counts[2]+=mean(v[4] for v in z)>=.1
    return counts
out={str(i):[] for i in [7,8,9,10,16]}
for rep in range(16):
    seed=10700+rep
    r=R(seed+987)
    train=[room(r) for _ in range(4)]
    tests=[room(r) for _ in range(10)]
    out['7'].append([score(train7(seed,e),tests) for e in [False,True]])
    pop=[bot(r) for _ in range(40)]
    records={b:[walk(b,m,300) for m in train] for b in pop}
    pop.sort(key=lambda b:sum(len(z[0]) for z in records[b]),reverse=True)
    complement=max(pop[-10:],key=lambda b:pair(pop[0],b,train))
    out['8'].append([pair(pop[0],b,tests) for b in [pop[1],complement]])
    buckets={}
    for b in pop:
        z=records[b]
        key=(sum(v[1] for v in z)//150,sum(v[2] for v in z)//150,sum(len(v[0]) for v in z)//70)
        buckets.setdefault(key,b)
    diverse=list(buckets.values())[:8]
    assert len(diverse)>=2
    pairs=[r.sample(range(len(diverse)),2) for _ in range(24)]
    masks=[r.randrange(65536) for _ in pairs]
    def breed(pool):
        perf=[score(b,tests[:4]) for b in pool]
        ret=[]
        for (i,j),mask in zip(pairs,masks):
            child=tuple(pool[i if mask>>k&1 else j][k] for k in range(16))
            ret.append(score(child,tests[:4])-max(perf[i],perf[j]))
        return ret
    out['9'].append([breed(pop[:len(diverse)]),breed(diverse)])
    out['10'].append([tasks(novel(seed+500,k),tests) for k in ['score','novel']])
def mirror(p):return (p//16)*16+15-p%16
def path(m,commands,bug=0,reflected=False):
    p=30 if reflected else 17
    d=3 if reflected else 1
    path=[]
    for cmd in commands:
        if cmd:
            if bug==1 and cmd==-1:cmd=1
            d=(d+cmd)%4
        else:
            q=p+dirs[d]
            if bug==2 and d==1:q+=16
            if bug==3 and q%16==5:q=p
            if bug==4 and d in [1,3]:q=p-dirs[d]
            if q in m:p=q
        path.append(p)
    return path
for k in range(150):
    r=R(16000+k);m=room(r)
    cmds=r.choices([-1,0,1],[1,4,1],k=150)
    out['16'].append([int([mirror(x) for x in path(m,cmds,f)]!=path(set(map(mirror,m)),[-x for x in cmds],f,True)) for f in range(5)])
for k,rows in out.items():
    if k=='10':print(k,[[sum(v) for v in zip(*col)] for col in zip(*rows)])
    elif k=='9':print(k,[sum(y>0 for x in col for y in x) for col in zip(*rows)])
    else:print(k,[mean(col) for col in zip(*rows)])
json.dump(out,open('robots.json','w'))
