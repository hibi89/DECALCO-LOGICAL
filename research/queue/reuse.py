"""Q18. Exact, per-input cache admission reuse and bounded reinvestment."""
import random
import online


class Index:
    """Each bit refers to one request, irrespective of the simulated cache state."""
    def __init__(self,data):
        self.data=data
        self.masks={}
        self.scores={}
        self.denied=0
        for i,(_,admit,bits) in enumerate(data[1]):
            if not admit:
                flag=1<<i
                self.denied|=flag
                self.masks[bits]=self.masks.get(bits,0)|flag
        self.patterns={}

    def matching(self,test):
        mask,value=test
        key=mask,value
        if key not in self.patterns:
            self.patterns[key]=sum(v for b,v in self.masks.items() if b&mask==value)
        return self.patterns[key]

    def key(self,p):
        starts=self.matching(p['start'])
        gap=p['gap']
        if not gap or not starts: return starts,0,0
        ends=(starts<<gap)&self.matching(p['end'])
        # Keep overlapping ends whenever a distinct end is possible. An overlap
        # can suppress a new timer which itself could have changed a later miss.
        if not ends & ~starts: return starts,0,0
        return starts,ends,gap


def score(data,options,limit):
    indexes=[Index(d) for d in data]
    scores=[]
    count=0
    for p in options:
        keys=[idx.key(p) for idx in indexes]
        need=sum(key not in idx.scores for key,idx in zip(keys,indexes))
        if count+need>limit: break
        count+=need
        row=[]
        for key,idx in zip(keys,indexes):
            if key not in idx.scores:
                idx.scores[key]=online.simulate(idx.data,p).reads
            row.append(idx.scores[key])
        scores.append(row)
    return scores,count


def choose(scores):
    return min(range(len(scores)),key=lambda i:sum(scores[i]))


def raw(data,options):
    return [[online.simulate(d,p).reads for d in data] for p in options]


def training(q,model):
    seed=model['seed']
    cases=online.inputs(seed+2,model['env'])+online.inputs(seed+3,model['env'])
    if model['prior']: cases.append(model['prior'])
    return [online.prepare(c,q['rule']) for c in cases]


def options(q,model,method):
    seed=82000000+100*q['n']
    parents=online.pools(q,model['seed'])[0]['linked']
    yield from parents
    if method=='fixed': return
    if method not in ('random','extend'): raise ValueError(method)
    c,rows=online.prepare(q['case'],q['rule'])
    rng=random.Random(seed)
    for i in range(64):
        parent=parents[i%len(parents)]
        p=parent.copy()
        keys=('start','end')
        target=rng.randrange(2) if method=='extend' else None
        for j,key in enumerate(keys):
            if target is None:
                mask=sum(1<<b for b in rng.sample(range(10),2))
            elif target==j:
                mask=parent[key][0]
                mask|=1<<rng.choice([b for b in range(10) if not mask&(1<<b)])
            else: continue
            p[key]=[mask,rows[q['positions'][j]][2]&mask]
        yield p


def search(q,model,data,method):
    seq=[]
    def generate():
        for p in options(q,model,method):
            seq.append(p)
            yield p
    scores,count=score(data,generate(),online.WIDTH*len(data))
    best=choose(scores)
    return dict(pattern=seq[best],index=best,training=sum(scores[best]),tested=len(scores),replays=count)


METHODS=('fixed','random','extend')
NAMES=('lru','original',*METHODS)


def assess(rule,env,n,policies):
    design=dict(seed=82000000+100*n,env=env)
    stats={}
    worst=None
    for name,seed,j,case in online.trials(design):
        v=stats.setdefault(name,dict(costs=dict.fromkeys(NAMES,0),count=0,losses=0))
        data=online.prepare(case,rule)
        costs={k:online.simulate(data,policies[k]['pattern']).reads+case['fee'] for k in METHODS}
        costs['lru']=online.simulate(data,always=True).reads
        costs['original']=online.simulate(data).reads+case['fee']
        for k,value in costs.items(): v['costs'][k]+=value
        v['count']+=1
        loss=costs['extend']-costs['lru']
        if loss>0:
            v['losses']+=1
            if not worst or loss>worst['loss']:
                worst=dict(name=name,seed=seed,index=j,loss=loss,costs=costs)
    passed=not worst and all(v['costs']['extend']<min(v['costs'][k] for k in NAMES[:-1])
                             for v in stats.values())
    return dict(stats=stats,worst=worst,passed=passed)


def experiment(q,model):
    data=training(q,model)
    policies={k:search(q,model,data,k) for k in METHODS}
    if policies['fixed']['pattern']!=model['models']['linked']:
        raise ValueError('Q17 winner differs')
    test=assess(q['rule'],model['env'],q['n'],policies)
    return dict(question=q,env=model['env'],prior=model['prior'],budget=online.WIDTH*len(data),
                policies=policies,**test)


def tick(state):
    book=state.setdefault('reuse',dict(total=0,passed=0,history=[],saved=0,budget=0))
    book['ready']=state['online']['ready']
    if not book['ready']: return
    row=experiment(state['pairs']['pending'],state['online']['history'][-1]['model'])
    book['total']+=1
    book['budget']+=row['budget']
    book['saved']+=row['budget']-row['policies']['fixed']['replays']
    book['passed']+=int(row['passed'])
    book['history']=(book['history']+[row])[-6:]


def summary(book):
    lines=['## Q18 · 중복 계산을 줄여 후보 더 보기','',
           f"시험 {book['total']}회 · 통과 {book['passed']}회 · 원래 연결 후보의 재생 {book['budget']}건 중 {book['saved']}건 절약"]
    if book['ready']:
        r=book['history'][-1]
        lines.append(f"질문 {r['question']['n']}번 · 학습 재생 한도 {r['budget']}건")
        for label,k in zip(('기존','무작위 확장','조건 추가'),METHODS):
            p=r['policies'][k]
            lines.append(f"- {label} · 후보 {p['tested']}개 · 재생 {p['replays']}건")
        for name,v in r['stats'].items():
            lines.append(f"- {name} · LRU / Q4 / 기존 / 무작위 확장 / 조건 추가 → "+
                         ' / '.join(str(v['costs'][k]) for k in NAMES))
        lines.append('후속 검토' if r['passed'] else '조건 추가 보류')
    else: lines.append('이번 회차에는 학습할 쌍이 없음')
    return lines+['[절약과 새 입력 검증](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/082)','']
