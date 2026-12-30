"""Q15. Extract an operation from a winning expression and reuse it with a new argument."""
import json
import random
import planner
import worlds

N=12
TERMS=tuple(x for x in planner.FIELDS if x!='early')


def bind(tree,x):
    if isinstance(tree,str): return x if tree=='?' else tree
    return [tree[0],bind(tree[1],x),bind(tree[2],x)]


def extract(tree):
    op,left,b=tree
    inner,_,a=left
    return [op,[inner,'?',a],b]


def propose(rng):
    a,b=rng.sample(TERMS,2)
    return [rng.choice(planner.ARITH),[rng.choice(planner.ARITH),'?',a],b]


def pools(seed,operator):
    rng=random.Random(seed)
    fixed=propose(rng)
    while fixed==operator: fixed=propose(rng)
    out={'reuse':[],'fixed':[],'fresh':[]}
    seen=set()
    for _ in range(800):
        x,y=rng.sample(TERMS,2)
        op=rng.choice(planner.ARITH)
        new=propose(rng)
        if new in (operator,fixed): continue
        # Same outer operation, arguments, number of nodes and tie breakers.
        candidates=[[op,bind(f,x),y] for f in (operator,fixed,new)]
        if any(str(t) in seen or not planner.valid_term(t) for t in candidates): continue
        for k,t in zip(out,candidates):
            seen.add(str(t))
            out[k].append([t,'hits','kept'])
        if len(out['fresh'])==N: return out
    raise ValueError('insufficient pairs')


def examples(row,seed):
    seen={worlds.fingerprint(worlds.make(q['spec'],row['seed']+1)) for q in row['questions']}
    for b in [dict(spec=row['spec'],seeds=row['training_seeds'])]+row['blocks']:
        seen.update(worlds.fingerprint(worlds.make(b['spec'],s)) for s in b['seeds'])
    groups=[]
    for offset,b in enumerate(row['blocks']):
        cases,seeds=worlds.distinct(b['spec'],seed+offset*30,8,seen)
        if len(cases)<8: return []
        groups.append(dict(spec=b['spec'],seeds=seeds,cases=cases))
    return groups


def run(row,seed,previous=None):
    if len(row['blocks'])!=2: return None
    groups=examples(row,seed)
    if len(groups)!=2: return None
    operator=previous or propose(random.Random(seed+71))
    train=[data for g in groups for data in g['cases'][:3]]
    winners={}
    training={}
    for name,items in pools(seed+70,operator).items():
        costs=worlds.evaluate(train,{str(i):x for i,x in enumerate(items)})
        idx=min(range(N),key=lambda i:(sum(costs[str(i)]),max(costs[str(i)])))
        winners[name]=items[idx]
        training[name]=dict(index=idx,reads=costs)
    policies=dict(planner.BASES,prior=row['policies'][row['winner']],**winners)
    blocks=[]
    for g in groups:
        scores=worlds.evaluate(g['cases'][3:],policies)
        ref=[min(scores[k][i] for k in (*planner.BASES,'prior')) for i in range(5)]
        net=[r-c-1 for r,c in zip(ref,scores['reuse'])]
        advantage=sum(scores['fresh'])-sum(scores['reuse'])
        matched=sum(scores['fixed'])-sum(scores['reuse'])
        blocks.append(dict(spec=g['spec'],seeds=g['seeds'],reads=scores,net=net,matched=matched,
                           advantage=advantage,passed=min(net)>=0 and sum(net)>0 and min(advantage,matched)>0))
    gain=sum(b['advantage'] for b in blocks)
    pick=min(('fresh','fixed','reuse'),key=lambda arm:sum(sum(b['reads'][arm]) for b in blocks))
    return dict(seed=seed,source=row['seed'],operator=operator,inherited=previous is not None,
                training=training,winners=winners,blocks=blocks,advantage=gain,pick=pick,
                matched=sum(b['matched'] for b in blocks),
                next=extract(winners[pick][0]),passed=previous is not None and all(b['passed'] for b in blocks))


def tick(state):
    book=state.setdefault('operators',dict(total=0,history=[],passes=0,skipped=0,wins=[0,0,0],matched=[0,0,0]))
    row=state['worlds']['history'][-1]
    r=run(row,79000000+100*state['worlds']['total'],book.get('next'))
    book['ready']=r is not None
    if r is None:
        book['skipped']+=1
        return
    r['run']=state['evolution']['run']
    book['total']+=1
    book['passes']+=int(r['passed'])
    if r['inherited']:
        book['wins'][0 if r['advantage']>0 else 1 if not r['advantage'] else 2]+=1
        book['matched'][0 if r['matched']>0 else 1 if not r['matched'] else 2]+=1
    book['history']=(book['history']+[r])[-8:]
    book['next']=r['next']
    return r


def release(book,dest):
    if not book['ready']: return
    r=book['history'][-1]
    b=min(r['blocks'],key=lambda x:min(x['net']))
    idx=b['net'].index(min(b['net']))
    data=worlds.make(b['spec'],b['seeds'][idx+3])
    result=planner.decide(data,r['winners']['reuse'])
    if b['reads']['reuse'][idx]+1!=result['costs']['generated']: raise ValueError('replay')
    log=dict(case=data,result=result)
    (dest/'operation-replay.json').write_text(json.dumps(log),encoding='utf8')
    if r['passed']: worlds.export(r['winners']['reuse'],dest/'learned_priority.py')


def summary(book):
    lines=['## Q15 · 지난 식에서 뽑은 연산을 다음 문제에 쓰기','',
           f"누적 {book['total']}회 · 입력 부족 {book['skipped']}회 · 새 연산 12개 대비 승/무/패 {book['wins']} · 무작위 연산 1개 대비 {book['matched']} · 검토 후보 {book['passes']}회"]
    if book['ready']:
        r=book['history'][-1]
        lines+=['다음 연산의 ?에 새 신호를 넣는다. '+json.dumps(r['next']),
                '새로 뽑은 식 대비 절감 '+str([b['advantage'] for b in r['blocks']])+
                ('회' if r['inherited'] else '회 (초기화, 승패에서 제외)')]
    return lines+['[설계와 비교 기준](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/079)','']
