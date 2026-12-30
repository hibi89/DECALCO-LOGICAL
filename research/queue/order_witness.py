"""Q22. Isolate the first disagreement of two precedence-respecting schedules."""
import json
import random
import forge
from cache_audit import interpret


def independent(case,expr):
    """Rebuild ready jobs using remaining predecessor counts and ordered indices."""
    types,c=case['items'],case['capacity']
    inbound=[0]*len(types)
    after=[[] for _ in types]
    for i,j in case.get('deps',[]):
        after[i].append(j)
        inbound[j]+=1
    result=[]
    done=set()
    past=[]
    setups=0
    for t in range(len(types)):
        start=t//c*c
        ready=[i for i in range(start,min(start+c,len(types))) if not inbound[i] and i not in done]
        if not ready: raise ValueError('no eligible job')
        choice=ready[0]
        if expr is not None:
            tail=past[-2*c:]
            for i in ready:
                x=types[i]
                n=tail.count(x)
                flags=[n>0,n>=2,len(set(tail))<=c,x in tail[-max(1,c//2):],
                       bool(tail and x==tail[-1]),past.count(x)>=3,len(set(past[-c:]))<c,
                       x in past and n==0,n>=3,len(set(tail))>c+1]
                if interpret(expr,dict(zip(forge.ATOMS,flags))):
                    choice=i
                    break
        done.add(choice)
        result.append(choice)
        for j in after[choice]: inbound[j]-=1
        setups+=int(not past or types[choice]!=past[-1])
        past=(past+[types[choice]])[-4*c:]
    return setups,result


def run(case,expr):
    forge.validate(case)
    if case['domain']!='order' or (expr is not None and not forge.valid(expr)):
        raise ValueError('order rule required')
    result=forge.execute(case,case['items'],expr)
    if result!=independent(case,expr): raise ValueError('independent schedule mismatch')
    return result


def isolate(case,p,q,plans=None):
    if plans is None: plans=[run(case,e) for e in (p,q)]
    a,b=[v[1] for v in plans]
    d=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),None)
    if d is None: return None
    x,y=a[d],b[d]
    if case['items'][x]==case['items'][y]: raise ValueError('unstable tie breaking')
    ids=sorted(a[:d]+[x,y])
    new={v:i for i,v in enumerate(ids)}
    edges=[]
    for i,j in case.get('deps',[]):
        if j in new:
            if i not in new: raise ValueError('dropped predecessor')
            edges.append([new[i],new[j]])
    short=dict(domain='order',items=[case['items'][i] for i in ids],
               deps=edges,capacity=case['capacity'],fee=0)
    expected=[[new[v] for v in a[:d]+tail] for tail in ([x,y],[y,x])]
    def check():
        costs=[]
        for expr,order in zip((p,q),expected):
            count,actual=run(short,expr)
            if order!=actual: raise ValueError('changed fork')
            costs.append(count)
        return costs
    costs=check()
    added=costs[0]==costs[1]
    if added:
        end=len(ids)
        short['items'].append(case['items'][x])
        edges.extend([[new[x],end],[new[y],end]])
        for order in expected: order.append(end)
        costs=check()
    if abs(costs[0]-costs[1])!=1: raise ValueError('failed to distinguish')
    return dict(fork=d,choices=[x,y],source_ids=ids,added=added,case=short,
                costs=costs,orders=expected,original_costs=[v[0] for v in plans])


def inputs(seed):
    rng=random.Random(seed)
    for i in range(32):
        c=2+i%6
        n=3*c+rng.randrange(c)
        items=[rng.randrange(c+1) for _ in range(n)]
        deps=[[j,rng.randrange(j+1,n)] for j in range(n-1) if rng.random()<.35]
        yield dict(domain='order',items=items,capacity=c,fee=0,deps=deps)


def experiment(p,q,seed):
    total=dict(count=0,fork=0,raw=0,trimmed=0,extra=0,final=0)
    examples={}
    for i,case in enumerate(inputs(seed)):
        plans=[run(case,expr) for expr in (p,q)]
        total['count']+=1
        total['raw']+=int(plans[0][0]!=plans[1][0])
        w=isolate(case,p,q,plans)
        if not w: continue
        total['fork']+=1
        total['extra' if w['added'] else 'trimmed']+=1
        total['final']+=int(abs(w['costs'][0]-w['costs'][1])==1)
        key='added' if w['added'] else 'trimmed'
        if key not in examples: examples[key]=dict(i=i,source=case,witness=w)
    return dict(seed=seed,original=p,alternative=q,totals=total,examples=examples)


def tick(state):
    book=state.setdefault('order_witness',dict(total=0,history=[],counts={}))
    row=state['reduction']['history'][-1]
    book['ready']=bool(row['guess'])
    if not book['ready']: return
    trial=experiment(row['original'],row['guess'],97000000+book['total'])
    trial['source']=row['source']
    book['total']+=1
    for k,v in trial['totals'].items(): book['counts'][k]=book['counts'].get(k,0)+v
    book['history']=(book['history']+[trial])[-6:]


def summary(book):
    c=book['counts']
    lines=['## Q22 · 작업 순서의 첫 갈림','']
    if c:
        lines.append(f"누적 {book['total']}쌍 · 합성 목록 {c['count']}개 · 순서 차이 {c['fork']}개 · 원래 준비 횟수 차이 {c['raw']}개")
        lines.append(f"갈림만 남겨 구별 {c['trimmed']}개 · 한 작업 추가 {c['extra']}개 · 최종 구별 {c['final']}개")
    if not book['ready']: lines.append('이번 회차에 이식할 추가 가설이 없습니다.')
    return lines+['[작업 변경은 합성 검사 전용](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/087)','']


def release(book,dest):
    if book['ready']:
        (dest/'order-witness.json').write_text(json.dumps(book['history'][-1]),encoding='utf8')
