"""Q19. Learn where to spend the next six program trials. Standard library only."""
import random
import json
import forge
import cache_scores
import transfer

ARMS=('free','and','or','switch')
POLICIES=('learn','uniform',*ARMS)
WIDTH=6
MEMORY=('recent','repeat','hot','return','burst')
BITS={k:sum(1<<j for j,f in enumerate(forge.PROBES) if f[k]) for k in forge.ATOMS}
FULL=(1<<len(forge.PROBES))-1


def behavior(expr):
    if isinstance(expr,str): return BITS[expr]
    op,x,y=expr
    a,b=behavior(x),behavior(y)
    return {'or':a|b,'and':a&b,'unless':a&~b,'xor':a^b}[op]


def candidates(seed,arm):
    rng=random.Random(seed+10+ARMS.index(arm))
    seen={0,FULL,*BITS.values()}
    out=[]
    for _ in range(512):
        if arm=='free':
            expr=forge.branch(rng,3)
        elif arm=='switch':
            a,b=rng.sample(forge.ATOMS,2)
            expr=['or',['and','crowd',a],['unless',b,'crowd']]
        else:
            expr=[arm,rng.choice(MEMORY),forge.branch(rng,2)]
        key=behavior(expr)
        if key in seen: continue
        out.append(expr)
        seen.add(key)
        if len(out)==WIDTH: return out
    raise ValueError('not enough distinct policies')


def new():
    return {k:[1,1] for k in ARMS}


def question(start,t,belief):
    if t not in range(48): raise ValueError('round')
    seed=start+100*t
    rng=random.Random(seed)
    env=[rng.randint(1,8),rng.randint(1,10)]
    if t<32:
        sample=random.Random(seed+4)
        chosen=max(ARMS,key=lambda k:sample.betavariate(*belief[k]))
    else:
        chosen=max(ARMS,key=lambda k:belief[k][0]/sum(belief[k]))
    return dict(t=t,seed=seed,env=env,learn=chosen,uniform=random.Random(seed+5).choice(ARMS))


def cases(q,index):
    a,b=q['env']
    if index==3: a,b=1+a%8,1+b%10
    return transfer.cases(q['seed']+index,'cache',a,b)


def evaluate(inputs,programs):
    pool=[*forge.ATOMS,*programs]
    columns=[cache_scores.column(forge.prepare(c),pool)[0] for c in inputs]
    values=list(zip(*columns))
    limit=max(0,max(map(sum,values[:len(forge.ATOMS)])))
    return limit,values[len(forge.ATOMS):]


def experiment(q):
    pools={k:candidates(q['seed'],k) for k in ARMS}
    limit,scores=evaluate(cases(q,1),[p for k in ARMS for p in pools[k]])
    rows={}
    for j,k in enumerate(ARMS):
        group=scores[j*WIDTH:(j+1)*WIDTH]
        best=max(range(WIDTH),key=lambda i:(sum(group[i]),min(group[i]),-len(str(pools[k][i]))))
        p=pools[k][best]
        rows[k]=dict(program=p,signature=str(behavior(p)),gain=[sum(group[best])],
                     worst=[min(group[best])],margin=[sum(group[best])-limit])
    for index in (2,3):
        limit,tests=evaluate(cases(q,index),[rows[k]['program'] for k in ARMS])
        for k,values in zip(ARMS,tests):
            rows[k]['gain'].append(sum(values))
            rows[k]['worst'].append(min(values))
            rows[k]['margin'].append(sum(values)-limit)
    for r in rows.values():
        r['success']=min(r['margin'])>0
        r['eligible']=r['success'] and min(r['worst'][1:])>=0
    return dict(question=q,arms=rows)


def learn(belief,q,selected):
    if q['t']<32: belief[q['learn']][0 if selected['success'] else 1]+=1


def blank():
    return dict(count=0,success=dict.fromkeys(POLICIES,0),eligible=dict.fromkeys(POLICIES,0),
                signatures={k:[] for k in POLICIES})


def add(summary,row):
    summary['count']+=1
    for k in POLICIES:
        a=row['arms'][row['question'].get(k,k)]
        summary['success'][k]+=int(a['success'])
        summary['eligible'][k]+=int(a['eligible'])
        if a['success'] and a['signature'] not in summary['signatures'][k]:
            summary['signatures'][k].append(a['signature'])


def tick(state):
    book=state.setdefault('allocator',dict(total=0,belief=new(),blind=blank(),history=[],blocks=[]))
    block,t=divmod(book['total'],48)
    start=93000000+100000*block
    q=question(start,t,book['belief'])
    if book.get('next',q)!=q: raise ValueError('pending choice changed')
    row=experiment(q)
    learn(book['belief'],q,row['arms'][q['learn']])
    if t>=32: add(book['blind'],row)
    book['history']=(book['history']+[row])[-8:]
    book['total']+=1
    if t==47:
        completed=dict(block=block,belief=book['belief'],blind=book['blind'],chosen=q['learn'])
        book['blocks']=(book['blocks']+[completed])[-8:]
        book.update(belief=new(),blind=blank())
        start+=100000
    book['next']=question(start,(t+1)%48,book['belief'])


def summary(book):
    row=book['history'][-1]
    q=row['question']
    a=row['arms'][q['learn']]
    phase='학습' if q['t']<32 else '고정 평가'
    lines=['## Q19 · 어떤 생성기에 다음 실험을 맡길까','',
           f"누적 {book['total']}회 · {phase} · 이번 선택 {q['learn']} · 다음 선택 {book['next']['learn']}",
           f"기준 대비 여유 (훈련 / 새 입력 / 바꾼 설정) {a['margin']} · "+
           ('모든 묶음 우세' if a['success'] else '보류')]
    if book['blocks']:
        v=book['blocks'][-1]['blind']['success']
        lines.append(f"최근 고정 평가 16회 · 학습 {v['learn']} / 균등 추첨 {v['uniform']} / 최고 고정 {max(v[k] for k in ARMS)}")
    return lines+['[시험 설계와 결과](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/083)','']


def release(book,dest):
    row=book['history'][-1]
    (dest/'allocation.json').write_text(json.dumps(row),encoding='utf8')
    candidate=row['arms'][row['question']['learn']]
    if candidate['eligible']: forge.export(candidate['program'],dest/'research_candidate.py')
