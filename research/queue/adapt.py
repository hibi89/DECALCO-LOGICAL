"""Q6. Learn when to use an imported rule on independent ready tasks."""
import random
import forge
import transfer


def variants(expr):
    # Working source may already be at the grammar depth cap. Test only valid combinations.
    nodes = [expr]
    for op in forge.OPS:
        for leaf in ('pair','near','recent','repeat','quiet'):
            for a,b in ((leaf,expr),(expr,leaf)):
                rule = [op,a,b]
                if forge.valid(rule): nodes.append(rule)
    return nodes


def dataset(seed,shift,scan,extra=False):
    items = transfer.cases(seed,'order',shift,scan)
    if extra:
        rng = random.Random(seed)
        for case in items:
            case['capacity'] += 2
            case['deps'] = [[i,rng.randint(i+1,min(i+4,len(case['items'])-1))]
                            for i in range(len(case['items'])-1) if rng.random()<.45]
    return [forge.prepare(case) for case in items]


def guard(results):
    candidate,ref = results['adapted'],results['pair']
    return (candidate['net']>max(0,ref['net']) and
            candidate['worst']>=ref['worst'] and candidate['losses']<=ref['losses'])


def assess(source,seed,shift,scan):
    train = dataset(seed,shift,scan)
    candidates = variants(source)
    stats = [transfer.measure(train,r) for r in candidates]
    idx = max(range(len(stats)),key=lambda i:transfer.merit(stats[i]))
    chosen = candidates[idx]
    arms = dict(direct=source,adapted=chosen,pair='pair')
    checks = []
    for j in (1,2):
        test = dataset(seed+j,shift,scan,j==2)
        values = {key:transfer.measure(test,expr) for key,expr in arms.items()}
        checks.append(values)
    return dict(seed=seed,shift=shift,scan=scan,source=source,selected=chosen,
                count=len(candidates),training=stats,checks=checks,
                passed=all(guard(values) for values in checks))


def tick(state):
    book = state.setdefault('adapt',dict(history=[],passes=0,total=0))
    source = state['transfer']['history'][-1]
    shift,scan = source['task']['env']
    result = assess(source['expr'],12000000+10*source['task']['n'],shift,scan)
    result.update(run=source['run'],sha=source['sha'])
    book['total'] += 1
    book['passes'] += int(result['passed'])
    book['history'] = (book['history']+[result])[-8:]


def summary(book):
    r = book['history'][-1]
    lines = ['## Q6 · 작업 순서로 옮긴 규칙과 단순한 방법의 비교','',
             f"누적 {book['total']}회 중 {book['passes']}회 통과. 이번 회차는 "+
             ('검토 후보' if r['passed'] else '보류')+'다.',
             '입력 순서 대비 준비 횟수 순절감 합계다. 각 방식에 사례당 추가 비용 1회를 부과했다.',
             '', '|검증 12건씩|그대로 이식|작업용 변형|같은 유형 우선|',
             '|---|---|---|---|']
    for name,v in zip(('새 시드','묶음 확대와 선행 조건 변경'),r['checks']):
        lines.append('|'+name+'|'+'|'.join(str(v[k]['net']) for k in ('direct','adapted','pair'))+'|')
    return lines+['','']
