"""Q10. Evolve search procedures against fresh traces, with locked controls."""
import json
from pathlib import Path
import random
import forge
import transfer
import league
import strategy
from check_sequence import independent

DOMAINS=('matrix','shuffled','cache','order','walk')


def traces(seed):
    rng=random.Random(seed)
    rows=rng.randint(10,20)
    cols=rng.choice([13,17,19,23,29,31,37,41,43,47,53])
    origin=rng.randint(2,40)
    matrix=[w*h+2*h-1 for w in range(origin,origin+rows) for h in range(2,cols+2)]
    shuffled=matrix[:]
    rng.shuffle(shuffled)
    n=rng.randrange(3,6)
    example=transfer.cases(seed,'order',rng.randint(1,7),rng.randint(1,8))[(n-3)*4+rng.randrange(4)]
    a=example['items']
    order=forge.schedule(a,example,'pair')
    w,h=rng.randint(9,17),rng.randint(10,21)
    walk=forge.grid(w,h,rng.randrange(4))[1]
    return dict(matrix=matrix,shuffled=shuffled,cache=a,
                order=[a[i] for i in order],walk=walk)


def compare(samples,programs):
    results={k:[] for k in programs}
    for seed,xs in samples:
        col=strategy.Column(xs)
        for name,method in programs.items():
            report=col.search(method,seed)
            assert len(set(report['tried']))==12
            if independent(col.blob(report['winner']))!=xs:
                raise ValueError('lossy result')
            results[name].append(report['size'])
    return results


def propose(rng,book,locked):
    parents=[locked,league.propose(rng,[])]
    if book['history']:
        parents.extend([book['history'][-1]['candidate'],book['history'][-1]['rival']])
    if book['incumbent']: parents.append(book['incumbent'])
    pool=[]
    for _ in range(100):
        p=league.propose(rng,parents)
        if p not in parents and p not in pool: pool.append(p)
        if len(pool)==6: return pool
    raise ValueError('no distinct methods')


def measure(results):
    return {k:sum(v) for k,v in results.items()}


def step(book,seed):
    locked=json.loads((league.FOLDER/'locked.json').read_text(encoding='utf8'))['policy']
    rng=random.Random(seed)
    pool=propose(rng,book,locked)
    # Allocate two extra development traces to the largest relative loss.
    challenge=book.get('challenge','matrix')
    dev=[]
    for j in range(4):
        examples=traces(seed+j)
        dev.extend((seed+j,x) for k,x in examples.items() if j<2 or k==challenge)
    trained=compare(dev,{str(i):x for i,x in enumerate(pool)})
    weights=[min(row) for row in zip(*trained.values())]
    def fitness(i):
        from fractions import Fraction
        return sum(Fraction(x,w) for x,w in zip(trained[str(i)],weights))
    rank=sorted(range(len(pool)),key=fitness)
    candidate=pool[rank[0]]
    rival=pool[rank[-1]]
    methods=dict(proposed=candidate,incumbent=book['incumbent'] or 'q7',
                 random='random',fixed='fixed',locked=locked)
    checks=[]
    for offset in (20,40):
        grouped={k:[] for k in DOMAINS}
        for j in range(5):
            test_seed=seed+offset+j
            for name,values in traces(test_seed).items():
                grouped[name].append((test_seed,values))
        test={k:measure(compare(samples,methods)) for k,samples in grouped.items()}
        checks.append(test)
    def beats(other,block):
        delta=[v[other]-v['proposed'] for v in block.values()]
        return sum(delta)>0 and sum(x>0 for x in delta)>len(delta)//2
    promoted=all(beats(name,b) for name in methods if name!='proposed' for b in checks)
    if promoted:
        book['incumbent']=candidate
        book['promotions']+=1
    def regret(k):
        y=sum(b[k]['proposed'] for b in checks)
        ref=sum(min(b[k].values()) for b in checks)
        return y/ref-1
    worst=max(DOMAINS,key=regret)
    if regret(worst)==0: worst=rng.choice(DOMAINS)
    entry=dict(seed=seed,challenge=challenge,parents=book['total'],pool=pool,development=trained,
               candidate=candidate,rival=rival,checks=checks,prior=methods['incumbent'],
               promoted=promoted,next=worst)
    book['total']+=1
    book['history']=(book['history']+[entry])[-12:]
    book['challenge']=worst
    return entry


def tick(state):
    book=state.setdefault('arena',dict(promotions=0,total=0,history=[],incumbent=None))
    entry=step(book,74000000+100*book['total'])
    entry['run']=state['evolution']['run']


def release(book,dest):
    policy=book['incumbent'] or book['history'][-1]['candidate']
    name='accepted_search.py' if book['incumbent'] else 'experimental_search.py'
    strategy.export(policy,dest/name)


def summary(book):
    last=book['history'][-1]
    rows=['## Q10 · 압축 규칙을 찾는 절차의 진화','',
          f"누적 {book['total']}회 · 연구용 교체 {book['promotions']}회 · 다음 집중 조건 {last['next']}",
          '다섯 합성 조건별 두 묶음에서 저장한 바이트 합계다. 작을수록 좋다. 074의 고정 시험 결과와 별도다.',
          '', '|조건|새 절차|기존|무작위|고정 간격|074 동결|','|---|---|---|---|---|---|']
    for k in DOMAINS:
        vals=[sum(b[k][a] for b in last['checks']) for a in ('proposed','incumbent','random','fixed','locked')]
        rows.append('|'+k+'|'+'|'.join(map(str,vals))+'|')
    return rows+['','']
