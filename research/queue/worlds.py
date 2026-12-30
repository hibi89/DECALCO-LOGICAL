"""Q13. Co-evolve test inputs and lexicographic scheduling rules."""
import random
from pathlib import Path
import forge
import planner

SOURCES=('walk','pins','scan','bursts')
OPS=('lag','flip','page','interleave','pair','delta','reuse','stride')
N=8


def source(name,rng,n):
    if name in ('walk','pins'):
        w,h=rng.randint(8,15),rng.randint(8,15)
        seq=forge.grid(w,h)[int(name=='pins')]
        start=rng.randrange(len(seq)-n+1)
        return seq[start:start+n]
    if name=='scan':
        return [rng.randrange(5) if i%8<6 else 100+i for i in range(n)]
    return [rng.randrange(5)+4*(i//11) for i in range(n)]


def make(spec,seed):
    rng=random.Random(seed)
    n=36
    seq=source(spec['source'],rng,n)
    columns=[seq]
    for op,k in spec['steps']:
        a=columns[-1]
        if op=='lag': b=a[-k:]+a[:-k]
        elif op=='flip': b=[x for i in range(0,n,k) for x in reversed(a[i:i+k])]
        elif op=='page': b=[x//k for x in a]
        elif op=='interleave':
            b=source(rng.choice(SOURCES),rng,n)
            b=[x if i%k else b[i] for i,x in enumerate(a)]
        elif op=='delta': b=[abs(x-a[i-k]) for i,x in enumerate(a)]
        elif op=='stride': b=[a[(i*k)%n] for i in range(n)]
        elif op=='pair': b=[a[i-i%k] for i in range(n)]
        elif op=='reuse': b=[x%k for x in a]
        else: raise ValueError('unknown transform')
        columns.append(b)
    tasks=[list(row) for row in zip(*(columns[i] for i in spec['use']))]
    deps=[[i,i+rng.randint(1,min(4,n-i-1))] for i in range(n-1) if rng.randrange(5)<spec['links']]
    data=dict(tasks=tasks,deps=deps,capacity=spec['capacity'],window=spec['window'],fee=1)
    planner.validate(data)
    return data


def compose(rng,old):
    def instruction(): return [rng.choice(OPS),rng.randint(2,6)]
    if old:
        spec=dict(old,steps=old['steps'][:])
        spec['steps'][rng.randrange(len(spec['steps']))]=instruction()
        if rng.randrange(2): spec['source']=rng.choice(SOURCES)
        return spec
    depth=rng.randint(2,5)
    return dict(source=rng.choice(SOURCES),steps=[instruction() for _ in range(depth)],
                use=[depth]+rng.sample(range(depth),rng.randint(1,2)),
                capacity=rng.randint(2,6),window=rng.choice([4,6,9]),links=rng.randrange(3))


def rules(rng,parent):
    out=[]
    while len(out)<N:
        if parent:
            x=parent[:]
            del x[rng.randrange(len(x))]
            k=rng.choice([v for v in planner.FIELDS if v not in [op.lstrip('-') for op in x]])
            x.insert(rng.randrange(len(x)+1),rng.choice(['','-'])+k)
        else:
            x=[rng.choice(['','-'])+k for k in rng.sample(planner.FIELDS,4)]
        if x not in out and x!=parent: out.append(x)
    return out


def choose_problem(book,seed,parent):
    rng=random.Random(seed)
    old=book.get('next')
    candidates=[]
    for i in range(10):
        spec=compose(rng,old if i<5 else None)
        data=make(spec,seed+1)
        result=planner.decide(data,parent)
        c=result['costs']
        gap=c['original']-min(c.values())
        # Prefer tasks with room to improve, on which the current solution loses.
        quality=(gap>0,-result['net'],gap)
        candidates.append(dict(spec=spec,score=list(quality),costs=c))
    return max(candidates,key=lambda x:x['score'])['spec'],candidates


def evaluate(cases,policies):
    return {name:[planner.plan(case,rule)['reads'] for case in cases]
            for name,rule in policies.items()}


def fingerprint(data):
    # IDs are labels. Renaming all labels leaves the scheduling problem unchanged.
    ids={}
    tasks=tuple(tuple(ids.setdefault(x,len(ids)) for x in task) for task in data['tasks'])
    return tasks,tuple(map(tuple,data['deps'])),data['capacity'],data['window']


def distinct(spec,seed,n,seen):
    cases,seeds=[],[]
    for j in range(24):
        s=seed+j
        data=make(spec,s)
        key=fingerprint(data)
        if key in seen: continue
        seen.add(key)
        cases.append(data)
        seeds.append(s)
        if len(cases)==n: break
    return cases,seeds


def assess(spec,seed,policies,seen):
    cases,seeds=distinct(spec,seed,4,seen)
    if not cases: return None
    results=evaluate(cases,policies)
    ref=[min(results[k][i] for k in planner.BASES) for i in range(len(cases))]
    for k in ('guided','random','parent'):
        results[k]=[x+1 for x in results[k]]
    savings=[a-b for a,b in zip(ref,results['guided'])]
    return dict(seed=seed,seeds=seeds,spec=spec,costs=results,net=savings,
                worst=min(savings),total=sum(savings),
                passed=len(cases)==4 and min(savings)>=0 and sum(savings)>0 and
                sum(results['guided'])<min(sum(results[k]) for k in ('random','parent')))


def step(book,seed):
    rng=random.Random(seed+2)
    parent=book.get('parent',['hits','join','kept','early'])
    spec,questions=choose_problem(book,seed,parent)
    seen={fingerprint(make(q['spec'],seed+1)) for q in questions}
    train,training_seeds=distinct(spec,seed+10,3,seen)
    if len(train)<3:
        spec=dict(spec,links=2)
        train,training_seeds=distinct(spec,seed+10,3,seen)
    if len(train)<3: raise ValueError('insufficient distinct training data')
    candidates={}
    policies=dict(planner.BASES,parent=parent)
    for k,base in [('guided',parent),('random',None)]:
        pool=rules(rng,base)
        scores=evaluate(train,{str(i):v for i,v in enumerate(pool)})
        best=min(range(len(pool)),key=lambda i:sum(scores[str(i)]))
        candidates[k]=dict(pool=pool,reads=scores)
        policies[k]=pool[best]
    # A change of source is compulsory on the second block.
    other=compose(rng,spec)
    other['source']=rng.choice([s for s in SOURCES if s!=spec['source']])
    blocks=[assess(spec,seed+40,policies,seen),assess(other,seed+70,policies,seen)]
    for j,block in enumerate(blocks):
        if not block or len(block['seeds'])<4:
            return dict(seed=seed,questions=questions,spec=spec,candidates=candidates,policies=policies,
                        training_seeds=training_seeds,blocks=[],passed=False,winner='parent',
                        next=dict((spec,other)[j],links=2),retry=None)
    hardest=min(blocks,key=lambda b:(b['worst'],b['total']))
    winner=min(('parent','guided','random'),key=lambda k:sum(sum(b['costs'][k]) for b in blocks))
    return dict(seed=seed,questions=questions,spec=spec,candidates=candidates,policies=policies,
                blocks=blocks,passed=all(b['passed'] for b in blocks),winner=winner,
                training_seeds=training_seeds,next=hardest['spec'],
                retry=hardest['seeds'][hardest['net'].index(hardest['worst'])])


def tick(state):
    book=state.setdefault('worlds',dict(history=[],total=0,passes=0))
    r=step(book,7710000+book['total']*100)
    r['run']=state['evolution']['run']
    book['history']=(book['history']+[r])[-6:]
    book['total']+=1
    book['passes']+=int(r['passed'])
    book['next']=r['next']
    book['parent']=r['policies'][r['winner']]
    return r


def export(rule,path):
    src=Path(planner.__file__).read_text(encoding='utf8')
    with path.open('x',encoding='utf8') as f:
        f.write(src.replace('FIXED = None  # frozen policy','FIXED = '+repr(rule)))


def release(book,dest):
    import json
    r=book['history'][-1]
    if r['retry'] is None: return
    case=make(r['next'],r['retry'])
    result=planner.decide(case,r['policies']['guided'])
    (dest/'plan-replay.json').write_text(json.dumps(dict(case=case,result=result)),encoding='utf8')
    if r['passed']: export(r['policies']['guided'],dest/'task_planner.py')


def summary(book):
    r=book['history'][-1]
    spec=r['next']
    if not r['blocks']:
        return ['## Q13 · 독립된 시험 입력 부족으로 보류','']
    return ['## Q13 · 문제와 해법을 함께 변형하기','',
            f"누적 {book['total']}회 · 두 묶음 모두 통과 {book['passes']}회 · 다음 규칙의 부모 {r.get('parent_override',r['winner'])}",
            '다음 문제의 재료 '+spec['source']+' → '+' → '.join(f'{k}({n})' for k,n in spec['steps']),
            '단순 대조군 중 사례별 최저 읽기 비용 대비 순절감이다. 후보는 사례마다 비용 1을 더 낸다.',
            '새 입력 '+str(r['blocks'][0]['net'])+' · 원천 변경 '+str(r['blocks'][1]['net']),
            '[조건과 재생](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/077)','']
