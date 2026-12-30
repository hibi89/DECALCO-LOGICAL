"""Q4. Compare generators with matched budgets, then transplant one frozen rule."""
import json
import random
import forge

METHODS = ('mutate','cross','random')
WIDTH = 12


def cases(seed,domain,shift=4,scan=4):
    rng = random.Random(seed)
    if domain=='grid':
        return [dict(domain=domain,w=w,h=h,omit=omit,capacity=c,fee=0)
                for w,h,omit,c in [(13,17,0,4),(17,13,1,8),(11,11,0,6),
                                    (9+rng.randrange(6),15+rng.randrange(5),0,12)]]
    out = []
    for c in [3,4,5]:
        for mode in ('steady','shift','uniform','pairs'):
            items = []
            for i in range(8):
                if mode=='uniform':
                    items += [rng.randrange(4*c) for _ in range(12)]
                elif mode=='pairs':
                    items += [x for _ in range(6) for x in [rng.randrange(4*c)]*2]
                else:
                    items += [rng.randrange(c)+(c*i if mode=='shift' and i>=shift else 0)
                              for _ in range(12-scan)]
                    items += [1000+i*20+j for j in range(scan)]
            case = dict(domain=domain,capacity=c,fee=1,items=items)
            if domain=='order':
                case['deps'] = [[i,i+1] for i in range(0,len(items)-1,5)]
            out.append(case)
    return out


def measure(inputs,expr):
    values = [forge.compare(p,expr) for p in inputs]
    return dict(net=sum(values),worst=min(values),wins=sum(x>0 for x in values),
                losses=sum(x<0 for x in values),values=values)


def merit(score):
    return score['net']+2*score['worst'],score['wins'],-score['losses']


def question(book,target):
    # Target Q3's observed weak environment. Give the previous winning method
    # extra descendants, kept out of equal-budget comparisons.
    previous = book['history'][-1] if book['history'] else None
    n = book['total']+1
    seed = 4000000+100*n
    parents = ['recent','near','hot','quiet','repeat','dense']
    if previous:
        parents += [previous['expr'],previous['rival']]
    methods = {m:forge.generate(seed+i,parents,m,WIDTH) for i,m in enumerate(METHODS)}
    if previous:
        favored = max(METHODS,key=lambda m:book['credit'][m])
        methods['bonus'] = forge.generate(seed+3,parents,favored,WIDTH//2)
    else:
        favored = None
    return dict(n=n,seed=seed,env=target['environments'][0],weakness=target['target'],
                pools=methods,bonus_method=favored)


def advance(book,target):
    task = book.get('next') or question(book,target)
    seed = task['seed']
    shift,scan = task['env']
    train = cases(seed,'cache',shift,scan)
    if book['history']:
        failed = book['history'][-1]['failure']
        if failed: train.append(failed)
    problems = [forge.prepare(c) for c in train]
    training,finalists = {},{}
    for method,pool in task['pools'].items():
        results = [measure(problems,expr) for expr in pool]
        training[method] = results
        finalists[method] = pool[max(range(len(pool)),key=lambda j:merit(results[j]))]
    # Freeze before any cross-domain observation.
    validation = [forge.prepare(c) for c in cases(seed+10,'cache',shift,scan)]
    contest = {m:measure(validation,expr) for m,expr in finalists.items()}
    best = max(contest,key=lambda m:merit(contest[m]))
    expr = finalists[best]
    for m in METHODS:
        points = sum((merit(contest[m])>merit(contest[r]))-
                     (merit(contest[m])<merit(contest[r])) for r in METHODS)
        book['credit'][m] = round(.8*book['credit'][m]+points,4)
    tests = {}
    failure = None
    for i,domain in enumerate(forge.DOMAINS):
        inputs = [forge.prepare(c) for c in cases(seed+20+i,domain,shift,scan)]
        tests[domain] = measure(inputs,expr)
        if domain=='cache' and tests[domain]['worst']<0:
            bad = inputs[tests[domain]['values'].index(tests[domain]['worst'])][0]
            # First seek a loss that persists without the fixed overhead.
            raw = dict(bad,fee=0)
            failure = forge.shrink(raw if forge.compare(forge.prepare(raw),expr)<0 else bad,expr)
    rival = min(METHODS,key=lambda m:merit(contest[m]))
    result = dict(task=task,training=training,contest=contest,expr=expr,
                  rival=finalists[rival],winner=best,tests=tests,failure=failure)
    book['history'] = (book['history']+[result])[-8:]
    book['total'] += 1
    book['next'] = question(book,target)
    return result


def tick(state):
    book = state.setdefault('transfer',dict(total=0,history=[],credit=dict.fromkeys(METHODS,0)))
    answer = advance(book,state['evolution']['next'])
    answer.update(run=state['evolution']['run'],sha=state['evolution']['history'][-1]['sha'])
    return answer


def summary(book):
    last = book['history'][-1]
    rows = ['## Q4 · 규칙 합성과 다른 문제로의 이식','',
            '최근 규칙 `'+json.dumps(last['expr'])+'`',
            '', '문서 보관에서 정한 규칙을 바꾸지 않고 작업 순서와 격자 방문 기록에 적용했다. 아래는 기존 방식 복귀 전 순절감 합계다. 문서와 격자는 읽기, 작업은 준비 횟수다. 서로 다른 열은 합산하지 않는다.',
            '', '|실험|선정 방식|문서 12건|작업 12건|격자 4건|이번 추가 탐색|',
            '|---|---|---|---|---|---|']
    for r in reversed(book['history']):
        v = '|'.join(str(r['tests'][d]['net']) for d in forge.DOMAINS)
        bonus = r['task']['bonus_method'] or '없음'
        rows.append(f"|{r['task']['n']}|{r['winner']}|{v}|{bonus}|")
    rows += ['',f"다음 추가 탐색은 {book['next']['bonus_method']} · [도구와 사용법](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/research/queue) · 실사용 전 새 목록으로 확인 필요",'']
    return rows
