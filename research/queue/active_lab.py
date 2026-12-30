"""Q12. Ask which cost assumptions change the winning route and where to measure next."""
import csv
import random
import sys
from pathlib import Path
from collections import Counter
from functools import lru_cache
import choice
import partition

ROOT=Path(__file__).resolve().parents[2]/'experiments'
sys.path.insert(0,str(ROOT/'040'))
from compare import trace, design, vertical
from routes import run, faster_plan

ACTIONS=('up','east','sparse','direct')
BUDGET=8


@lru_cache(maxsize=256)
def measure(w,h):
    """Use observed coverage. No closed form is used to label an action."""
    a,b=sorted((w,h))
    marks=vertical(a,b) if a==2 else design(a,b,3)
    if w>h: marks={(y,-x%h):s for (x,y),s in marks.items()}
    direct=faster_plan(w,h)
    direct_visits=run(w,h,direct)[0]
    if direct_visits!=trace(w,h,False,direct): raise ValueError('coverage disagreement')
    return (trace(w,h,False,{}),trace(w,h,True,{}),trace(w,h,w>h,marks),
            len(marks),direct_visits,len(direct))


def costs(point,obs,price,turn):
    w,h=point
    up,east,sparse,count,direct,writes=obs
    return dict(up=4*up,east=4*east+turn,
                sparse=4*sparse+price*count+turn*(w>h),direct=4*direct+price*writes)


def reference(w,h,price,turn):
    # Independent accounting from the published results of 038 and 040.
    area=w*h
    short=min(w,h)
    n=1 if short==2 else 3
    return dict(up=4*(area+2*h-1),east=4*(area+2*w-1)+turn,
                sparse=4*(area+2*short-2)+(price-4)*n+(turn if w>h else 0),
                direct=4*(area+1)+price*min(2*h-2,2*w-3))


def inspect_model(model,pair):
    worst=misses=extra=0
    failure=None
    for w in range(2,101):
        for h in range(2,101):
            c=reference(w,h,*pair)
            action=choice.choose(model,w,h)
            delta=c[action]-min(c.values())
            extra+=delta
            misses+=int(delta>0)
            if delta>worst:
                worst=delta
                failure=dict(point=[w,h],cost=c,action=action)
    if failure:
        p=tuple(failure['point'])
        if costs(p,measure(*p),*pair)!=failure['cost']:
            raise ValueError('recheck of counterexample disagrees with formula')
    return dict(total=extra,worst=worst,misses=misses,failure=failure)


def archive():
    with (ROOT/'040/compare.csv').open(encoding='utf8') as f:
        rows={(int(r['width']),int(r['height'])):r for r in csv.DictReader(f)}
    with (ROOT/'038/construct.csv').open(encoding='utf8') as f:
        other={(int(r['W']),int(r['H'])):r for r in csv.DictReader(f)}
    data={}
    for p in sorted(rows.keys() & other.keys()):
        r,s=rows[p],other[p]
        k=int(r['sparse_writes'])
        data[p]=(int(r['up']),int(r['east']),int(r['sparse_total'])-k,k,
                 int(s['visits']),int(s['min_writes']))
    return data,set(rows)|set(other)


def best(points):
    return min(ACTIONS,key=lambda a:sum(c[a] for c in points))


def ask(data,book,rng):
    # Mutate the cost of the previous hardest decision, or try unrelated prices.
    old=book.get('next',[4,0])
    seen={tuple(r['price_pair']) for r in book['history']}
    proposals=set()
    for j in range(80):
        price,turn=(rng.randrange(1,13),rng.randrange(81)) if j%2 else (
            old[0]+rng.randint(-2,2),old[1]+rng.randint(-9,9))
        if 1<=price<=12 and 0<=turn<=80 and (price,turn) not in seen:
            proposals.add((price,turn))
        if len(proposals)==16:break
    sample=rng.sample(sorted(data),96)
    def spread(pair):
        rows=[costs(p,data[p],*pair) for p in sample]
        counts=Counter(min(r,key=r.get) for r in rows)
        return len(counts),len(rows)-max(counts.values())
    return max(sorted(proposals),key=spread)


def fit(rows):
    """One split, two actions. Fit each leaf on the sum of observed costs."""
    scores=[]
    base=best(list(rows.values()))
    scores.append((sum(c[base] for c in rows.values()),dict(when=[0,0],yes=base,no=base)))
    for axis in range(5):
        values=sorted({(w-h,min(w,h),w,h,h-w)[axis] for w,h in rows})
        for k in values[:-1]:
            left,right=[],[]
            for p,c in rows.items():
                (left if choice.active(*p,(axis,k)) else right).append(c)
            a,b=best(left),best(right)
            if a==b: continue
            loss=sum(c[a] for c in left)+sum(c[b] for c in right)
            scores.append((loss,dict(when=[axis,k],yes=a,no=b)))
    scores.sort(key=lambda r:r[0])
    return [m for _,m in scores[:8]]


def learn(start,pool,pair,guided):
    rows=start.copy()
    pending=pool[:]
    log=[]
    for _ in range(BUDGET):
        models=fit(rows)
        def disagreement(p):
            votes=Counter(choice.choose(m,*p) for m in models)
            return len(models)**2-sum(n*n for n in votes.values())
        p=max(pending,key=disagreement) if guided else pending[0]
        pending.remove(p)
        pred=choice.choose(models[0],*p)
        c=rows[p]=costs(p,measure(*p),*pair)
        log.append(dict(point=list(p),votes=disagreement(p),pred=pred,cost=c,
                        regret=c[pred]-min(c.values())))
    return fit(rows)[0],best(list(rows.values())),log,rows


def score(rows,model):
    errors=[]
    for p,c in rows.items():
        a=choice.choose(model,*p)
        loss=c[a]-min(c.values())
        errors.append((loss,p,a,c))
    loss,p,a,c=max(errors)
    return dict(total=sum(e[0] for e in errors),worst=loss,misses=sum(e[0]>0 for e in errors),
                failure=dict(point=list(p),action=a,cost=c) if loss else None)


def step(book,seed):
    data,known=archive()
    rng=random.Random(seed)
    pair=ask(data,book,rng)
    start={p:costs(p,data[p],*pair) for p in rng.sample(sorted(data),16)}
    # Never split a shape and its transpose between development and validation.
    forbidden={tuple(sorted(p)) for p in known}
    if book.get('failure'):
        p=tuple(book['failure']['point'])
        start[p]=costs(p,measure(*p),*pair)
        forbidden.add(tuple(sorted(p)))
    points=[]
    while len(points)<128:
        w=rng.randrange(41,101)
        h=rng.randrange(2,101) if len(points)%2 else w+rng.randint(-9,9)
        k=tuple(sorted((w,h)))
        if k in forbidden or not 2<=h<=100: continue
        forbidden.add(k)
        points.append((w,h) if rng.randrange(2) else (h,w))
    pool=points[:96]
    candidate,constant,active,rows=learn(start,pool,pair,True)
    control,_,random_log,_=learn(start,pool,pair,False)
    models=dict(guided=candidate,random=control,
                fixed=dict(when=[0,0],yes=constant,no=constant))
    blocks=[]
    for group in (points[96:112],points[112:]):
        test={p:costs(p,measure(*p),*pair) for p in group}
        blocks.append(dict(points=[list(p) for p in group],
                           results={k:score(test,m) for k,m in models.items()}))
    trial_passed=all(b['results']['guided']['worst']==0 and
               b['results']['fixed']['total']>0 for b in blocks)
    for p in set(rows)|{tuple(x['point']) for x in random_log}|set(points[96:]):
        if costs(p,measure(*p),*pair)!=reference(*p,*pair):
            raise ValueError('fresh observations contradict the reference')
    checks={k:inspect_model(m,pair) for k,m in models.items()}
    model=candidate
    audit=checks['guided']
    repairs=[]
    # The comparison above is frozen. This separate stage explicitly uses the oracle.
    for _ in range(6):
        if not audit['failure']: break
        p=tuple(audit['failure']['point'])
        if p in rows: break
        rows[p]=costs(p,measure(*p),*pair)
        next_model=fit(rows)[0]
        if next_model==model: break
        model=next_model
        audit=inspect_model(model,pair)
        repairs.append(dict(point=list(p),model=model,audit=audit))
    tree,baseline=partition.distill(reference,pair,ACTIONS)
    if audit['misses']:
        scan=inspect_model(tree,pair)
        if (scan['misses'],scan['total'])<(audit['misses'],audit['total']):
            repairs.append(dict(source='full reference',model=tree,audit=scan))
            model,audit=tree,scan
    passed=audit['misses']==0 and baseline>0
    return dict(seed=seed,price_pair=list(pair),price=pair[0],turn=pair[1],model=model,
                models=models,active=active,random=random_log,blocks=blocks,passed=passed,
                previous=book.get('failure'),failure=audit['failure'],trial_passed=trial_passed,
                checks=checks,repairs=repairs,audit=audit,best_constant_regret=baseline)


def tick(state):
    book=state.setdefault('active',dict(total=0,passed=0,history=[],wins=[0,0,0]))
    r=step(book,7610000+book['total'])
    r['run']=state['evolution']['run']
    book['total']+=1
    book['passed']+=int(r['passed'])
    x,y=[sum(b['results'][m]['total'] for b in r['blocks']) for m in ('guided','random')]
    book['wins'][0 if x<y else 1 if x==y else 2]+=1
    book['history']=(book['history']+[r])[-8:]
    book['failure']=r['failure'] or r['checks']['guided']['failure']
    book['next']=r['price_pair'] if book['failure'] else [4,0]
    return r


def release(book,dest):
    r=book['history'][-1]
    if not r['passed']: return
    keys=('model','price','turn','passed')
    snapshot={k:r[k] for k in keys}
    src=Path(choice.__file__).read_text(encoding='utf8')
    (dest/'route_adviser.py').write_text(src.replace('FIXED = None  # frozen experiment',
                                           'FIXED = '+repr(snapshot)),encoding='utf8')


def summary(book):
    lines=['## Q12 · 예측이 갈리는 곳을 먼저 시험하면 유리할까','',
           f"누적 {book['total']}회 · 조건부 후보 {book['passed']}회 · 무작위 대비 승/무/패 {book['wins']}",
           '두 묶음에서 최저 비용보다 더 쓴 총량이다. 단위는 방문 ¼회다. [조건과 해석](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/076)','',
           '|시드|표시 비용|방향 비용|의견 차이 우선|무작위|고정 경로|전수 오답 수 전→후|최악 반례|',
           '|---|---|---|---|---|---|---|---|']
    for r in reversed(book['history']):
        sums=[sum(b['results'][k]['total'] for b in r['blocks']) for k in ('guided','random','fixed')]
        point=(r['failure'] or {}).get('point','없음')
        change=f"{r['checks']['guided']['misses']}→{r['audit']['misses']}"
        lines.append('|'+ '|'.join(map(str,[r['seed'],*r['price_pair'],*sums,change,point]))+'|')
    return lines+['','']
