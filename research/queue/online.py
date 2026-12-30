"""Q17. Learn a timed pair of observable conditions, never absolute request indices."""
import json
import random
import forge

NAMES=('lru','original','random','first','linked')
WIDTH=16


def features(history,x,c,rule):
    flags=forge.signals(history,x,c)
    return forge.truth(rule,flags),sum(int(flags[t])<<i for i,t in enumerate(forge.ATOMS))


def matches(bits,test):
    mask,value=test
    return bits & mask == value


class Cache:
    """Streaming policy. A fired second condition cannot start another timer on that step."""
    def __init__(self,c,rule,pattern=None):
        if type(c)!=int or not 1<=c<=32: raise ValueError('capacity')
        if rule is not None and not forge.valid(rule): raise ValueError('rule')
        if pattern is not None:
            gap=pattern['gap']
            if type(gap)!=int or not 0<=gap<=127: raise ValueError('gap')
            for key in ('start','end'):
                mask,v=pattern[key]
                if type(mask)!=int or type(v)!=int or not 0<=v<=mask<1024 or v&mask!=v:
                    raise ValueError('condition')
        self.c=c
        self.rule=rule
        self.pattern=pattern
        self.history=[]
        self.resident=[]
        self.pending=set()
        self.time=self.reads=self.starts=self.ends=0
        self.overlap=0

    def request(self,x):
        if type(x) not in (str,int) or len(str(x))>64: raise ValueError('item')
        admit,bits=features(self.history,x,self.c,self.rule) if self.rule is not None else (True,0)
        self.history.append(x)
        if len(self.history)>4*self.c: self.history.pop(0)
        return self._step(x,admit,bits)

    def _step(self,x,admit,bits,disable=False):
        t=self.time
        self.time+=1
        due=t in self.pending
        self.pending.discard(t)
        box=self.resident
        if x in box:
            box.remove(x)
            box.append(x)
            return 'hit'
        self.reads+=1
        action='store'
        if len(box)==self.c:
            if not admit:
                p=self.pattern
                if not p or disable: return 'skip'
                if due and matches(bits,p['end']):
                    action='end'
                    self.ends+=1
                    self.overlap+=int(matches(bits,p['start']))
                elif matches(bits,p['start']):
                    action='start'
                    self.starts+=1
                    if p['gap']: self.pending.add(t+p['gap'])
                else: return 'skip'
            box.pop(0)
        box.append(x)
        return action


def prepare(case,rule):
    forge.validate(case)
    if case['domain']!='cache': raise ValueError('cache only')
    c=case['capacity']
    a=case['items']
    return c,[(x,*features(a[max(0,i-4*c):i],x,c,rule)) for i,x in enumerate(a)]


def simulate(data,p=None,always=False):
    c,rows=data
    sim=Cache(c,None,p)
    for x,admit,bits in rows: sim._step(x,always or admit,bits)
    return sim


def pools(q,seed):
    data=prepare(q['case'],q['rule'])
    c,rows=data
    sim=Cache(c,None)
    skip=[i for i,row in enumerate(rows) if sim._step(*row)=='skip']
    pos=q['positions']
    if not pos or not pos[0]<pos[1] or not all(i in skip for i in pos): raise ValueError('source pair')
    random_pos=sorted(random.Random(seed+1).sample(skip,2))
    rng=random.Random(seed)
    masks=[sum(1<<i for i in rng.sample(range(len(forge.ATOMS)),2)) for _ in range(2*WIDTH)]
    def make(pair):
        i,j=pair
        return [dict(start=[m,rows[i][2]&m],end=[n,rows[j][2]&n],gap=j-i)
                for m,n in zip(masks[::2],masks[1::2])]
    linked=make(pos)
    return dict(random=make(random_pos),first=[dict(p,gap=0) for p in linked],linked=linked),random_pos


def inputs(seed,env):
    import transfer
    return transfer.cases(seed,'cache',*env)


def fit(q,env,prior=None):
    seed=81000000+100*q['n']
    choices,control=pools(q,seed)
    training=inputs(seed+2,env)+inputs(seed+3,env)
    if prior: training.append(prior)
    data=[prepare(case,q['rule']) for case in training]
    models={}
    for name,options in choices.items():
        if name=='linked':
            import reuse
            rows,_=reuse.score(data,options,len(data)*len(options))
            models[name]=options[reuse.choose(rows)]
            continue
        scores=[sum(simulate(d,p).reads for d in data) for p in options]
        models[name]=options[scores.index(min(scores))]
    return dict(n=q['n'],seed=seed,env=env,rule=q['rule'],positions=q['positions'],
                random_positions=control,models=models,prior=prior)


def trials(model,offset_extra=0):
    s,k=model['env']
    for name,offset,env in [('same',10,[s,k]),('shift',20,[1+s%8,1+k%10])]:
        for i in range(4):
            seed=model['seed']+offset+offset_extra+i
            for j,case in enumerate(inputs(seed,env)):
                yield name,seed,j,case


def compare(case,model,diagnosis=None):
    data=prepare(case,model['rule'])
    sims={k:simulate(data,model['models'].get(k),k=='lru') for k in NAMES}
    costs={k:s.reads+(case['fee'] if k!='lru' else 0) for k,s in sims.items()}
    if diagnosis is not None:
        off=simulate(data,dict(model['models']['linked'],gap=0))
        diagnosis['overlap']+=sims['linked'].overlap
        diagnosis['timer_gain']+=off.reads-sims['linked'].reads
        diagnosis['improved']+=int(off.reads>sims['linked'].reads)
        diagnosis['regressed']+=int(off.reads<sims['linked'].reads)
    return costs,sims['linked'].starts,sims['linked'].ends


def evaluate(model):
    records={}
    worst=0
    loss=None
    for name,seed,j,case in trials(model):
        out=records.setdefault(name,dict(costs=dict.fromkeys(NAMES,0),starts=0,ends=0,
                                          losses=0,count=0,worst=0,overlap=0,timer_gain=0,
                                          improved=0,regressed=0))
        costs,a,b=compare(case,model,out)
        for k in costs: out['costs'][k]+=costs[k]
        out['count']+=1
        out['starts']+=a
        out['ends']+=b
        delta=costs['linked']-costs['lru']
        out['losses']+=int(delta>0)
        out['worst']=max(out['worst'],delta)
        if delta>worst:
            worst=delta
            loss=dict(seed=seed,index=j,case=case,costs=costs)
    passed=all(not v['losses'] and all(v['costs']['linked']<v['costs'][k] for k in NAMES[:-1])
               for v in records.values())
    return dict(version=1,model=model,records=records,passed=passed,loss=loss)


def refine(result):
    """Synthesize one extra observable condition from the largest measured loss."""
    if not result['loss']: return None
    m=result['model']
    c,rows=prepare(result['loss']['case'],m['rule'])
    p=m['models']['linked']
    def run(pattern,skip=-1):
        cache=Cache(c,None,pattern)
        actions=[cache._step(x,a,b,i==skip) for i,(x,a,b) in enumerate(rows)]
        return cache.reads,actions
    base,actions=run(p)
    best=None
    for key in ('start','end'):
        mask,value=p[key]
        changes=[(rows[i][2],base-run(p,i)[0]) for i,a in enumerate(actions) if a==key]
        for i,signal in enumerate(forge.ATOMS):
            bit=1<<i
            if bit&mask: continue
            for flag in (False,True):
                removed=[gain for b,gain in changes if bool(b&bit)!=flag]
                if not any(g>0 for g in removed): continue
                candidate=dict(p,**{key:[mask|bit,value|(bit if flag else 0)]})
                gain=base-run(candidate)[0]
                if gain<=0: continue
                if best and (gain,sum(removed))<=(best['gain'],best['local']): continue
                best=dict(key=key,signal=signal,flag=flag,gain=gain,local=sum(removed),
                          candidate=candidate,model=m)
    return best


def retest(q):
    m=q['model']
    totals={}
    for name,seed,j,case in trials(m,30):
        t=totals.setdefault(name,dict(costs=dict.fromkeys((*NAMES,'revised'),0),losses=0))
        costs,_,_=compare(case,m)
        costs['revised']=simulate(prepare(case,m['rule']),q['candidate']).reads+case['fee']
        for key,value in costs.items(): t['costs'][key]+=value
        t['losses']+=int(costs['revised']>costs['lru'])
    passed=all(not t['losses'] and all(t['costs']['revised']<t['costs'][k] for k in NAMES)
               for t in totals.values())
    return dict(question=q,records=totals,passed=passed)


def tick(state):
    book=state.setdefault('online',dict(total=0,skipped=0,passed=0,history=[]))
    q=state['pairs'].get('pending')
    pending=book.pop('pending',None)
    if pending:
        book['last']=retest(pending)
        book['retests']=book.get('retests',0)+1
    book['ready']=bool(q and q['positions'])
    if not book['ready']:
        book['skipped']+=1
        return
    env=state['transfer']['history'][-1]['task']['env']
    model=fit(q,env,book.get('prior'))
    result=evaluate(model)
    book['pending']=refine(result)
    book['prior']=(result['loss'] or {}).get('case')
    book['total']+=1
    book['passed']+=int(result['passed'])
    book['history']=(book['history']+[result])[-6:]


def summary(book):
    lines=['## Q17 · 과거 요청만 보고 두 결정을 연결하기','',
           f"검사 {book['total']}회 · 통과 {book['passed']}회 · 학습할 쌍 없음 {book['skipped']}회"]
    if book['ready']:
        r=book['history'][-1]
        lines.append(f"질문 {r['model']['n']}번 · LRU / 기존 / 임의 쌍 / 첫 조건 / 연결 순으로 준비비 포함")
        for name,v in r['records'].items():
            lines.append(f"- {name} · "+' / '.join(str(v['costs'][k]) for k in NAMES)+
                         f" · 후속 발동 {v['ends']}회 중 중복 {v['overlap']}회 · 시간 조건 절감 {v['timer_gain']}회 · LRU 대비 손실 {v['losses']}/{v['count']}")
        lines.append('다음 검증 후보' if r['passed'] else '보류 · LRU 유지')
    if book.get('last'):
        last=book['last']
        lines.append(f"최근 수정안 {last['question']['model']['n']}번 · "+('후속 검토' if last['passed'] else '보류'))
        for name,v in last['records'].items():
            lines.append(f"- {name} · 수정 전 {v['costs']['linked']} → 수정 후 {v['costs']['revised']} · LRU {v['costs']['lru']}")
    if book.get('pending'):
        q=book['pending']
        lines.append(f"다음 질문 · {q['key']}에 {q['signal']}={q['flag']}를 추가하면 실패 입력에서 줄어든 {q['gain']}회가 새 입력에서도 줄어들까?")
    return lines+['[검사 기준과 재생](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/081)','']


def release(book,dest):
    if book['ready']:
        (dest/'online-replay.json').write_text(json.dumps(book['history'][-1]),encoding='utf8')


def replay(result):
    if result.get('version')!=1: raise ValueError('version')
    m=result['model']
    if not forge.valid(m['rule']) or set(m['models'])!=set(NAMES[2:]): raise ValueError('model')
    s,k=m['env']
    if not (type(s)==type(k)==int and 1<=s<=11 and 1<=k<=10): raise ValueError('env')
    if m['seed']!=81000000+100*m['n'] or result!=evaluate(m): raise ValueError('replay mismatch')
    return m


if __name__=='__main__':
    import argparse
    from pathlib import Path
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('replay',type=Path)
    cli.add_argument('--case',type=Path)
    args=cli.parse_args()
    def read(path):
        if path.stat().st_size>3000000: raise ValueError('input too large')
        return json.loads(path.read_text(encoding='utf-8-sig'))
    result=read(args.replay)
    model=replay(result)
    report=dict(n=model['n'],reproduced=True,passed=result['passed'],default='LRU')
    if args.case:
        case=read(args.case)
        costs,starts,ends=compare(case,model)
        report.update(costs=costs,starts=starts,ends=ends)
    print(json.dumps(report))
