"""Peter Bichsel • Python 3.11 • no dependencies."""
import json, random, statistics, itertools, collections, hashlib
from pathlib import Path
R=random.Random
mean=statistics.mean
out={}
def save(name,data):
    Path(name).write_bytes(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode())
def draw(r,n=12):
    return (r.sample(range(n),3),r.choices(range(3),k=8))
def logical():
    # forward unless blocked or revisiting; alternate fallback turns
    for bit,side,avoid,flip in itertools.product([1,2,4,5,6,7,8,9],(1,2),range(2),range(2)):
        table=[]
        for wall,old,x in itertools.product(range(2),repeat=3):
            turn=3-side if flip and x else side
            table.append(turn if wall or (old and avoid and x) else 0)
        yield ([0,3,bit],table)
A=list(logical())
def batch(seed,n=12):
    r=R(seed)
    return [draw(r,n) for _ in range(64)]
B,C,D=batch(21),batch(22,6),batch(23)
save('sealed.json',dict(A=A,B=B,C=C,D=D))
print('sealed',hashlib.sha256(Path('sealed.json').read_bytes()).hexdigest(),flush=True)
dirs=(-20,1,20,-1)
shapes=set()
def room(seed):
    r=R(seed)
    k=seed%4
    for attempt in range(5000):
        w,h=sorted(r.sample(range(5,19),2)) if not k else (18,18)
        cells={20*y+x for x in range(1,w+1) for y in range(1,h+1)}
        if k==1: cells-=set(r.sample(sorted(cells),62))
        if k==2:
            for y in range(3,18,3):
                gap=r.randint(1,18)
                cells-={20*y+x for x in range(1,19) if x!=gap}
        if k==3:
            gap=r.randint(1,18)
            cells-={20*y+rwall for rwall in [r.randint(2,17)] for y in range(1,19) if y!=gap}
        todo=[min(cells)]; seen=set(todo)
        for p in todo:
            for d in dirs:
                if p+d in cells and p+d not in seen:
                    seen.add(p+d); todo.append(p+d)
        if len(seen)!=len(cells): continue
        variants=[]
        for i in range(8):
            variants.append(tuple(sorted(((-1 if i&1 else 1)*x,(-1 if i&2 else 1)*y) for p in cells for x,y in [divmod(p,20)[::(-1 if i&4 else 1)]])))
        key=min(tuple((x-minx,y-miny) for x,y in z) for z in variants for minx,miny in [(min(x for x,y in z),min(y for x,y in z))])
        if key not in shapes: shapes.add(key);break
    else: raise RuntimeError(seed)
    start=r.choice(sorted(cells)); heading=r.randrange(4)
    goal=max(sorted(cells),key=lambda p:abs(p//20-start//20)+abs(p%20-start%20))
    coins=[r.randrange(2) for _ in range(600)]
    noise=[(t%7>=5,r.randrange(6)>=4,t%60>30,'3' in str(t),t>=2 and coins[t-1]==coins[t-2],t%11>=7) for t in range(600)]
    return seed,cells,start,heading,goal,noise
def walk(bot,m,swap=None,forget=0,trace=None,override=None,log=None):
    seed,cells,p,h,goal,noise=m
    s=p; visited={p}; mem={p:1}; hit=False; crashes=0; exitstep=601; back=False
    rng=R(seed+900)
    if trace!=None: trace.append(p)
    for t,z in enumerate(noise):
        if forget and rng.random()<forget: mem.clear()
        a,tab=swap if swap and t//50%2 else bot
        q=p+dirs[h]
        bits=(q not in cells,p+dirs[h-1] not in cells,p+dirs[(h+1)%4] not in cells,q in mem,mem.get(p,0)>1,hit)+z
        if override:
            j,seq=override
            bits=bits[:j]+(seq[t],)+bits[j+1:]
        move=tab[4*bits[a[0]]+2*bits[a[1]]+bits[a[2]]]
        if log is not None: log.append((bits,move))
        hit=not move and bits[0]
        if move: h=(h+(1 if move==2 else -1))%4
        elif hit: crashes+=1
        else:
            p=q; visited.add(p);mem[p]=mem.get(p,0)+1
            if p==goal: exitstep=min(exitstep,t+1)
            if p==s and t>=exitstep: back=True
        if trace!=None:trace.append(p)
    return [100*len(visited)/len(cells),crashes,int(exitstep<=600),int(back)]
def group(seed,n):
    if seed!=200: shapes.clear()
    return [room(seed+i) for i in range(n)]
def test(name,bots,maps,**kw):
    rows=[[walk(bot,m,**kw) for m in maps] for bot in bots]
    out[name]=[bots,[m[0] for m in maps],rows]
    return [[mean(col) for col in zip(*row)] for row in rows]
def best(scores,i=0):
    return max(range(len(scores)),key=lambda j:(scores[j][i],-scores[j][1]))
def report(name,scores):
    print(name,len(scores),[round(x[0],3) for x in scores] if len(scores)<10 else [round(f(x[0] for x in scores),3) for f in (min,statistics.median,max)],flush=True)
train=group(100,32)
winners=[]
for name,pool in zip('ABC',[A,B,C]):
    scores=test(name,pool,train)
    report(name,scores)
    i=best(scores); winners.append(pool[i]);print(i,pool[i],flush=True)
final=group(200,64)
a,b,c=winners
report('final',test('final',winners,final))
gallery=[]
for m in final:
    paths=[[],[]]
    for bot,path in zip([a,b],paths): walk(bot,m,trace=path)
    gallery.append([m[0],sorted(m[1]),*paths])
save('paths.json',gallery)
for j in b[0]:
    if j<6:continue
    for v in range(3):
        vals=[]
        for m in final:
            seq=[z[j-6] for z in m[-1]]
            if v==2:R(m[0]).shuffle(seq)
            else:seq=[v]*600
            vals.append(walk(b,m,override=(j,seq))[0])
        out[f'cut{j}-{v}']=vals
        print('cut',j,v,mean(vals))


fresh=group(400,24)
report('002',test('solo',[a,b],fresh)+test('pair',[a],fresh,swap=b))
for name,pool in [('purpose',A),('blind',D)]:
    fit=test(name,pool,train)
    picks=[pool[best(fit,j)] for j in [0,2,3]]
    print(name,test(name+'3',picks,fresh),flush=True)
r=R(888)
def mutate(bot):
    s,t=map(list,bot)
    j=r.randrange(8); t[j]=(t[j]+r.choice([1,2]))%3
    return s,t
def cross(x,y):
    return x[0],[r.choice(z) for z in zip(x[1],y[1])]
def trial(name,pool):
    fit=test(name,pool,train[:12])
    win=pool[best(fit)]
    report(name,fit)
    report(name+' check',test(name+'check',[win],fresh))
    return win
trial('004',[mutate(a) for _ in range(32)])
# majority vote, parity bit, Rule 30, equality detector
pools=[lambda x,y,z:int(x+y+z>=2),lambda x,y,z:2*((x+y+z)%2),lambda x,y,z:int(x^(y or z)),lambda x,y,z:0 if x==y==z else 1+z]
trial('005',[(r.sample(range(12),3),[fn(*v) for v in itertools.product(range(2),repeat=3)]) for fn in pools for _ in range(8)])
for prob in [0,.01,.1,.5,1]:
    report('forget'+str(prob),test('forget'+str(prob),[a],fresh,forget=prob))
dead=[bot for bot,rows in zip(B+C,out['B'][2]+out['C'][2]) if all(round(x[0]*len(m[1])/100)==1 for x,m in zip(rows,train))]
print('dead',len(dead))
families=[]
for _ in range(32):
    x,y=r.sample(dead,2)
    families.append([x,y,cross(x,y)])
child=trial('007',[z for x,y,z in families])
x,y,_=next(f for f in families if f[2]==child)
print('family',x,y,child)
report('parents',test('parents',[x,y],fresh))
save('families.json',families)
pop=B[:16]
for gen in range(6):
    fit=test('008-'+str(gen),pop,train[:12])
    parents=[pop[i] for i in sorted(range(16),key=lambda i:-fit[i][0])[:4]]
    report('gen'+str(gen),test('g'+str(gen),parents[:1],fresh))
    pop=parents+[mutate(cross(*r.sample(parents,2))) for _ in range(12)]

save('runs.json',out)
logs=[]
for m in train[:4]:walk(b,m,log=logs)
def index(bits,s):return 4*bits[s[0]]+2*bits[s[1]]+bits[s[2]]
def infer(s):
    counts=[collections.Counter() for _ in range(8)]
    for bits,move in logs:counts[index(bits,s)][move]+=1
    return sum(max(c.values(),default=0) for c in counts),s,[max(range(3),key=lambda i:c[i]) for c in counts]
score,s,t=max(map(infer,itertools.combinations(range(12),3)))
new=[]
for m in fresh:walk(b,m,log=new)
print('009',score,s,t,mean(t[index(bits,s)]==move for bits,move in new))
worlds=[]
for i in range(24):
    rng=R(500+i); rule=rng.choices([-1,0,1,2],k=4)
    board=[0]*6561;x=y=40;h=0;states=set()
    for step in range(10000):
        j=y*81+x;states.add(j);h=(h+rule[board[j]])%4
        board[j]=(board[j]+1)%4
        x=(x+[0,1,0,-1][h])%81;y=(y+[-1,0,1,0][h])%81
    worlds.append([rule,len(states),''.join(map(str,board))])
print('010',[w[:2] for w in worlds])
save('worlds.json',worlds)


