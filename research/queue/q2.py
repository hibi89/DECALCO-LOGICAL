"""Q2. Can recent document overlap distinguish stable and changing hot sets?"""
from itertools import product

KINDS = ('stable','moving','uniform','pairs','switch')
GRID = list(product((5,7,9,20),(0,2,3,4),(1,3,5),(0,2,4),(0,1,2,3),(1,2)))
CHUNK = 96
CHECKS = [(6,4),(3,3),(7,5),(9,7)]
assert len(GRID)==1152 and len(set(GRID))==1152


def prepare(series,compare,start,shift,scan):
    data = {}
    for kind in KINDS:
        rows = []
        for seed in range(start,start+100):
            blocks = series(kind,seed,shift,scan)
            ids = [set(block) for block in blocks]
            rows.append([(delta,len(ids[i]),len(ids[i]&ids[i-1]) if i else 0)
                         for i,delta in enumerate(compare(blocks))])
        data[kind] = rows
    return data


def score(row,params):
    limit,overlap,loss,cooldown,threshold,streak = params
    active = False
    net = used = switches = wait = good = 0
    for i,(delta,n,shared) in enumerate(row):
        if active:
            net += delta
            used += 1
        if i+1 == len(row):
            break
        if active:
            if delta <= -loss:
                active = False
                switches += 1
                wait = cooldown
        elif wait:
            wait -= 1
        else:
            good = good+1 if delta>threshold and n<=limit and shared>=overlap else 0
            if good>=streak:
                active = True
                switches += 1
                good = 0
    return net-4*switches,used,switches


def evaluate(data,idx):
    out = {}
    for kind,rows in data.items():
        net,used,switches = zip(*(score(row,GRID[idx]) for row in rows))
        out[kind] = dict(avg=sum(net)/len(net),worst=min(net),offset=net.index(min(net)),
                         active=sum(used),switches=sum(switches),losses=sum(x<0 for x in net))
    return out


def eligible(x):
    return x['stable']['avg']>0 and all(v['avg']>=0 for v in x.values())


def finalists(scores):
    ids = [k for k,x in scores.items() if eligible(x)]
    def rank(k):
        vals = scores[k].values()
        return min(x['worst'] for x in vals),sum(x['avg'] for x in vals),-int(k)
    return sorted(ids,key=rank,reverse=True)[:5]


def step(q,series,compare):
    scores = q.setdefault('scores',{})
    batches = q.setdefault('batches',[])
    checks = q.setdefault('checks',[])
    if len(scores)<len(GRID):
        start = len(scores)
        data = prepare(series,compare,3000,6,4)
        for idx in range(start,start+CHUNK):
            scores[str(idx)] = evaluate(data,idx)
        batch = dict(first=start,count=CHUNK)
        batches.append(batch)
        if len(scores)==len(GRID):
            q['frozen'] = finalists(scores)
        return batch
    if len(checks)>=len(CHECKS) or not q['frozen']:
        return None
    shift,scan = CHECKS[len(checks)]
    first = 3100+100*len(checks)
    data = prepare(series,compare,first,shift,scan)
    check = dict(seed=first,shift=shift,scan=scan,
                 scores={k:evaluate(data,int(k)) for k in q['frozen']})
    checks.append(check)
    return check


def summary(q):
    n = len(q['scores'])
    done = n==len(GRID) and (not q.get('frozen') or len(q['checks'])==len(CHECKS))
    last = (q['checks'] or q['batches'])[-1]
    rows = ['','## Q2 · 문서 종류 수와 이전 구간 중복도',
            f"탐색 {n}/{len(GRID)} · 탐색 기준 충족 {sum(eligible(v) for v in q['scores'].values())}개 · 후속 시험 {len(q['checks'])}/4",
            f"마지막 계산 {last['utc']} · 실행 {last['run']}",
            '대기열 소진 · 보충 필요' if done else '진행 중',
            '', '각 칸은 기존 LRU 대비 평균 순절감이다. ID는 GRID의 0부터 시작하는 위치다.']
    if q.get('frozen'):
        rows += ['','|시드 시작|ID|고정|교체|균등|쌍|급변|최악|','|---|---|---|---|---|---|---|---|']
        for test in [dict(seed=3000,scores=q['scores'])]+q['checks']:
            for k in q['frozen']:
                x = test['scores'][k]
                values = '|'.join(str(x[t]['avg']) for t in KINDS)
                rows.append(f"|{test['seed']}|{k}|{values}|{min(v['worst'] for v in x.values())}|")
    rows += ['','## Q1 · 진입과 이탈']
    return rows
