"""Q3: bounded, reproducible feedback search over document admission policies."""
import random
import q2

GENERATIONS = 4
WIDTH = 12
KEEP = 16
# Maximum distinct IDs, minimum overlap, exit loss, cooldown, entry gain, streak.
BOUNDS = ((5,16),(0,5),(1,6),(0,6),(0,4),(1,5))
LABEL = {'switch':'급변 직전 진입 손해', 'stable':'고정 문서 이득 부족',
         'uniform':'균등 요청 오진입', 'pairs':'연속 요청 손해','moving':'교체 구간 손해'}
AXES = {'switch':(2,5,4), 'stable':(0,1,4,5), 'uniform':(0,1,3),
        'pairs':(0,4,5), 'moving':(2,3,1)}
DIRECTION = {'switch':(-1,1,1), 'stable':(1,-1,-1,-1), 'uniform':(-1,1,1),
             'pairs':(-1,1,1), 'moving':(-1,1,1)}


def weakness(rows):
    # Penalize inactivity on stable streams; otherwise a never-switch rule wins.
    return min(((v['avg']-(8 if k=='stable' else 0),v['worst'],k,r['shift'],r['scan'])
                for r in rows for k,v in r['scores'].items()))


def utility(rows):
    return (weakness(rows)[0],min(v['worst'] for r in rows for v in r['scores'].values()),
            sum(v['avg'] for r in rows for v in r['scores'].values()))


def bootstrap(q):
    def history(k):
        return [dict(shift=r['shift'],scan=r['scan'],scores=r['scores'][k]) for r in q['checks']]
    if not q.get('frozen') or not q['checks']:
        raise ValueError('Q2 checks missing')
    k = max(q['frozen'],key=lambda key:utility(history(key)))
    return dict(source='Q2-'+k,params=list(q2.GRID[int(k)]),rows=history(k))


def propose(parent,number):
    margin,worst,kind,shift,scan = weakness(parent['rows'])
    rng = random.Random(870000+number)
    axes = AXES[kind]
    seen = {tuple(parent['params'])}
    arms = {'guided':[], 'random':[]}
    for arm,items in arms.items():
        for attempt in range(2000):
            if len(items)==WIDTH:
                break
            if arm=='guided' and attempt<300:
                v = parent['params'][:]
                for j in rng.sample(range(len(axes)),rng.randint(1,len(axes))):
                    i = axes[j]
                    sign = DIRECTION[kind][j] if attempt<60 else rng.choice((-1,1))
                    lo,hi = BOUNDS[i]
                    v[i] = min(hi,max(lo,v[i]+sign*rng.randint(1,3)))
            else:
                v = [rng.randint(a,b) for a,b in BOUNDS]
            if tuple(v) not in seen:
                seen.add(tuple(v))
                items.append(v)
        if len(items)!=WIDTH:
            raise ValueError('candidate pool incomplete')
    # Leave a normal reference in every generation, vary one stress condition.
    extra = rng.choice([(s,n) for s in range(1,12) for n in range(1,10)
                        if (s,n) not in {(shift,scan),(6,4)}])
    return dict(number=number,source=parent['source'],parent=parent['params'],
                target=kind,margin=margin,worst=worst,seed=10000+number*1000,
                environments=[list(x) for x in dict.fromkeys([(shift,scan),(6,4),extra])],
                arms=arms)


def assess(data,params):
    rows = []
    for shift,scan,seed,samples in data:
        values = {}
        for kind,streams in samples.items():
            net,used,changes = zip(*(q2.score(x,params) for x in streams))
            values[kind] = dict(avg=sum(net)/len(net),worst=min(net),
                                worst_seed=seed+net.index(min(net)),active=sum(used),
                                switches=sum(changes),losses=sum(x<0 for x in net))
        rows.append(dict(shift=shift,scan=scan,seed=seed,scores=values))
    return rows


def generation(task,series,compare):
    def prepare(offset):
        return [(s,n,task['seed']+offset+100*i,
                 q2.prepare(series,compare,task['seed']+offset+100*i,s,n))
                for i,(s,n) in enumerate(task['environments'])]
    train = prepare(0)
    selected = {'parent':task['parent']}
    rankings = {}
    for arm,candidates in task['arms'].items():
        scores = [utility(assess(train,c)) for c in candidates]
        rankings[arm] = [list(x) for x in scores]
        selected[arm] = candidates[scores.index(max(scores))]
    test = prepare(500)
    checks = {name:assess(test,c) for name,c in selected.items()}
    # Ties preserve the parent. These checks feed later generations, not deployment.
    winner = max(checks,key=lambda name:utility(checks[name]))
    n = task['number']
    return dict(task=task,training=rankings,checks=checks,winner=winner,
                child=dict(source=f'G{n}-{winner}',params=selected[winner],rows=checks[winner]))


def tick(state,series,compare,run_id,sequence,sha):
    book = state.setdefault('evolution',{'history':[], 'total':0,
                            'wins':dict(parent=0,guided=0,random=0)})
    if sequence<=book.get('sequence',-1) or run_id==book.get('run'):
        return False
    if not book['history']:
        book['next'] = propose(bootstrap(state['q2']),1)
    for _ in range(GENERATIONS):
        task = book['next']
        if task['number']!=book['total']+1:
            raise ValueError('generation gap')
        result = generation(task,series,compare)
        result.update(run=run_id,sha=sha)
        book['history'] = (book['history']+[result])[-KEEP:]
        book['total'] += 1
        book['wins'][result['winner']] += 1
        book['next'] = propose(result['child'],book['total']+1)
    book.update(sequence=sequence,run=run_id)
    return True


def summary(book):
    nxt = book['next']
    wins = book['wins']
    rows = ['# DECALCO · 자율 연구 현황','',
            f"누적 {book['total']}세대 · 부모 유지 {wins['parent']} · 실패 기반 {wins['guided']} · 무작위 {wins['random']}",
            f"다음 {nxt['number']}세대 · {LABEL[nxt['target']]} · 교체 시작 / 훑기 길이 {nxt['environments'][0]} · 후보 {2*WIDTH}개 준비",
            f"[최근 실행](https://github.com/hibi89/DECALCO-LOGICAL/actions/runs/{book['run']}) · {book['utc']} · [재생 정보](state.json) · [방법](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/research/queue)",
            '', '새 합성 입력에서 측정한 최저 평균 여유(읽기 횟수). 고정 조건은 8회를 차감한다. 동점이면 최악의 단일 손실과 평균 합을 차례로 비교한다. 자동 도입은 하지 않는다.',
            '', '|세대|이전 약점|부모|실패 기반|무작위|다음 부모|','|---|---|---|---|---|---|']
    for r in reversed(book['history']):
        values='|'.join(str(utility(r['checks'][a])[0]) for a in ('parent','guided','random'))
        rows.append(f"|{r['task']['number']}|{LABEL[r['task']['target']]}|{values}|{r['winner']}|")
    return rows+['','---','']
