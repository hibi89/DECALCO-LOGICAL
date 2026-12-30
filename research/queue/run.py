"""Run one bounded experiment batch. No network and no writes to the input ledger."""
import json
import os
import sys
import time
from pathlib import Path
from statistics import mean
from datetime import datetime, timezone
import plan
import cadence

CARDS = plan.build()
KINDS = plan.kinds
# (first moving block, distinct scan length). Keep the original distribution first.
TESTS = [(6, 4)] + [(s, n) for s in (2, 4, 6, 8, 10) for n in (2, 4, 6)
                    if (s, n) != (6, 4)]


def series(kind, seed, shift, scan):
    if kind in ('uniform', 'pairs') or (shift, scan) == (6, 4):
        return list(plan.engine['stream'](kind, seed))
    rng = plan.random.Random(seed)
    blocks = []
    for i in range(12):
        offset = 4*i if kind == 'moving' or (kind == 'switch' and i >= shift) else 0
        blocks.append([offset+rng.randrange(4) for _ in range(20-scan)]
                      + [f'x{i}-{j}' for j in range(scan)])
    return blocks


def measure(deltas, card):
    # Record switches independently of the ring-buffer implementation in plan.py.
    start = ready = count = total = used = 0
    active = False
    for i, v in enumerate(deltas):
        if active:
            used += 1
            total += v
        if i == len(deltas)-1:
            break
        if active and v <= -card['exit_loss']:
            active = False
            start = i+1
            ready = start+card['cooldown']
            count += 1
        elif (not active and i >= ready and sum(deltas[max(start,i+1-card['window']):i+1]) > card['threshold']
              and all(i >= j and deltas[i-j] >= card['floor'] for j in range(card.get('streak',0)))):
            active = True
            count += 1
    net = total-4*count
    if (net,used) != plan.simulate(deltas,card):
        raise ValueError('simulation mismatch')
    return net, used, count


def evaluate(cards, stage):
    shift, scan = TESTS[max(0, stage-1)]
    first = 1000+100*stage
    result = {'stage':stage, 'shift':shift, 'scan':scan, 'first_seed':first,
              'prior':{}, 'scores':{c['id']:{} for c in cards}}
    for kind in KINDS:
        data = [list(plan.engine['compare'](series(kind,s,shift,scan)))
                for s in range(first,first+100)]
        # EXP-068 baseline switches after positive blocks and charges 4 per change.
        baseline = []
        for row in data:
            flags = [False]+[v>0 for v in row[:-1]]
            baseline.append(sum(v for v,f in zip(row,flags) if f)
                            -4*sum(a!=b for a,b in zip(flags,flags[1:])))
        if (shift,scan)==(6,4) and baseline[0]!=plan.engine['evaluate'](kind,first)[2]:
            raise ValueError('control mismatch')
        result['prior'][kind] = mean(baseline)
        for c in cards:
            net, used, switches = zip(*(measure(d,c) for d in data))
            result['scores'][c['id']][kind] = dict(avg=mean(net), worst=min(net),
                worst_seed=first+net.index(min(net)), active=sum(used), switches=sum(switches),
                wins=sum(v>0 for v in net), losses=sum(v<0 for v in net))
    return result


def eligible(x):
    return x['stable']['avg']>0 and min(x[k]['avg'] for k in ('switch','uniform'))>=0


def rank(x):
    return (min(v['worst'] for v in x.values()), -sum(v['switches'] for v in x.values()))


def freeze(scores):
    passing = sorted(k for k,x in scores.items() if eligible(x))
    if passing:
        return sorted(passing,key=lambda k:rank(scores[k]),reverse=True)[:3], '검증 후보'
    # Diagnostics only, never promote these to winners.
    active = sorted(k for k,x in scores.items() if x['stable']['avg']>0)
    return sorted(active,key=lambda k:sum(v['avg'] for v in scores[k].values()),reverse=True)[:3], '기각 원인 조사용'


def offspring(parents):
    rng = plan.random.Random(87069)
    children = []
    for parent in parents:
        directed = [(2,2),(2,3)]
        other = [(s,f) for s in (1,2,3,4) for f in (1,2,3,4) if (s,f) not in directed]
        for group,settings in [('D',directed),('R',rng.sample(other,2))]:
            for n,(streak,floor) in enumerate(settings):
                children.append(dict(parent,id=parent['id']+'-'+group+str(n+1),
                                     streak=streak,floor=floor))
    return children


def advance(state, mode):
    runs = state['runs']
    scores = {k:v for r in runs if r['stage']==0 for k,v in r['scores'].items()}
    candidates = CARDS[:5] if mode=='pilot' else CARDS
    todo = [c for c in candidates if c['id'] not in scores]
    if mode=='pilot' and not todo:
        check = evaluate(candidates,0)['scores']
        if any(check[k]!=scores[k] for k in check):
            raise ValueError('replay mismatch')
        print('REPLAY PASS: five results identical; no new records')
        return None
    stage = 0
    if not todo:
        stage = 1+sum(r['stage']>0 for r in runs)
        if stage>len(TESTS):
            return None
        todo = [c for c in CARDS if c['id'] in state['frozen']]
        if 'variants' not in state:
            state['variants'] = offspring(todo)
        todo += state['variants']
    result = evaluate(todo,stage)
    if not stage:
        scores.update(result['scores'])
        if len(scores)==len(CARDS):
            state['frozen'],state['role'] = freeze(scores)
            if not state['frozen']:
                raise ValueError('no active diagnostic')
    return result


def status(state):
    runs = state['runs']
    last = runs[-1]
    n = sum(len(r['scores']) for r in runs if not r['stage'])
    left = len(TESTS)-sum(r['stage']>0 for r in runs)
    rows = ['# DECALCO · Q1 연구 현황','',
            f"기록 시각 {last['utc']} · [실행 {last['run']}](https://github.com/hibi89/DECALCO-LOGICAL/actions/runs/{last['run']}) · 코드 {last['sha'][:8]}",
            '',f'탐색 {n}/120 · 남은 탐색 후보 {120-n}개 · 남은 후속 시험 {left}묶음',
            '보충 필요' if left<=2 else '대기열 진행 중','',
            state.get('role','탐색 중')+' '+', '.join(state.get('frozen',[])),
            '', '합성 입력 100개씩 다섯 조건. LRU 대비 평균 순절감 횟수이며 음수는 손해다. 전환당 4회 차감, 계산 시간과 메모리는 미반영. 자동 채택 없음.',
            '', 'D는 연속 이득을 요구한 변형, R은 무작위 대조군이다. [전체 결과](state.json) · [코드와 운영 설명](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/research/queue)','','|단계|시드 시작|교체 시작 / 훑기 길이|후보|고정|교체|균등|쌍|급변|최악|','|---|---|---|---|---|---|---|---|---|---|']
    for r in runs:
        for k,x in r['scores'].items():
            if not r['stage'] and n==120 and k not in state['frozen']:
                continue
            values = '|'.join(str(x[t]['avg']) for t in KINDS)
            rows.append(f"|{r['stage']}|{r['first_seed']}|{r['shift']} / {r['scan']}|{k}|{values}|{rank(x)[0]}|")
    if 'q2' in state:
        import q2
        rows[0] = '# DECALCO · Q1 / Q2 연구 현황'
        rows[5:6] = q2.summary(state['q2'])
    if 'evolution' in state:
        import evolve
        rows = evolve.summary(state['evolution'])+rows
    if 'transfer' in state:
        import transfer
        rows[5:5] = transfer.summary(state['transfer'])
    if 'invent' in state:
        import invent
        rows[5:5] = invent.summary(state['invent'])
    if 'adapt' in state:
        import adapt
        rows[5:5] = adapt.summary(state['adapt'])
    if 'mine' in state:
        import mine
        rows[5:5] = mine.summary(state['mine'])
    if 'tables' in state:
        import tables
        rows[5:5] = tables.summary(state['tables'])
    if 'codec' in state:
        import codec_lab
        rows[5:5] = codec_lab.summary(state['codec'])
    if 'arena' in state:
        import arena
        rows[5:5] = arena.summary(state['arena'])
    if 'repair' in state:
        import repair
        rows[5:5] = repair.summary(state['repair'])
    if 'active' in state:
        import active_lab
        rows[5:5] = active_lab.summary(state['active'])
    if 'worlds' in state:
        import worlds
        rows[5:5] = worlds.summary(state['worlds'])
    if 'recombine' in state:
        import recombine
        rows[5:5] = recombine.summary(state['recombine'])
    if 'operators' in state:
        import operators
        rows[5:5] = operators.summary(state['operators'])
    if 'cadence' in state:
        rows[5:5] = cadence.summary(state['cadence'])
    return '\n'.join(rows)+'\n'


def drain(state,mode,budget=480):
    import q2
    start = time.monotonic()
    changed = False
    while time.monotonic()-start < budget:
        tick = time.monotonic()
        result = advance(state,mode)
        if result is not None:
            state['runs'].append(result)
        elif mode=='next':
            result = q2.step(state.setdefault('q2',{}),series,plan.engine['compare'])
        if result is None:
            break
        result.update(sha=os.getenv('GITHUB_SHA','local'),run=os.getenv('GITHUB_RUN_ID','local'),
                      utc=datetime.now(timezone.utc).isoformat(),seconds=round(time.monotonic()-tick,3))
        changed = True
        if mode=='pilot':
            break
    return changed


def main(ledger,mode):
    path = Path(ledger)/'state.json'
    state = json.loads(path.read_text(encoding='utf8')) if path.exists() else dict(version=1,cards=CARDS,runs=[])
    if state['version']!=1 or state['cards']!=CARDS or mode not in ('pilot','next'):
        raise ValueError('queue version or mode mismatch')
    event=os.getenv('GITHUB_EVENT_NAME','local')
    hour=os.getenv('BATCH_HOUR') or cadence.slot(datetime.now(timezone.utc))
    if not cadence.due(state,event,hour): return
    changed = drain(state,mode)
    if mode=='next' and len(state.get('q2',{}).get('checks',[]))==4:
        import evolve
        if evolve.tick(state,series,plan.engine['compare'],os.getenv('GITHUB_RUN_ID','local'),
                       int(os.getenv('GITHUB_RUN_NUMBER','0')),os.getenv('GITHUB_SHA','local')):
            state['evolution']['utc'] = datetime.now(timezone.utc).isoformat()
            import transfer
            transfer.tick(state)
            import repair
            repair.tick(state)
            import invent
            invent.tick(state)
            import adapt
            adapt.tick(state)
            import mine
            mine.tick(state)
            import tables
            tables.tick(state)
            import codec_lab
            codec_lab.tick(state)
            import arena
            arena.tick(state)
            import active_lab
            active_lab.tick(state)
            import worlds
            worlds.tick(state)
            import recombine
            recombine.tick(state)
            import operators
            operators.tick(state)
            cadence.record(state,event,hour)
            changed = True
    if not changed:
        print('No pending work')
        return
    root = Path('report')
    root.mkdir(exist_ok=False)
    if 'transfer' in state:
        import forge
        release = Path('trial')
        release.mkdir(exist_ok=False)
        probe = state['transfer']['history'][-1]
        if 'operators' in state:
            import operators
            operators.release(state['operators'],release)
        if 'recombine' in state:
            import recombine
            recombine.release(state['recombine'],release)
        if 'worlds' in state:
            import worlds
            worlds.release(state['worlds'],release)
        if 'active' in state:
            import active_lab
            active_lab.release(state['active'],release)
        if 'repair' in state:
            import repair
            repair.release(state['repair'],release)
        if 'arena' in state:
            import arena
            arena.release(state['arena'],release)
        if 'codec' in state:
            import codec_lab
            codec_lab.release(state['codec'],release)
        if 'mine' in state:
            import mine
            mine.release(state['mine'],release)
        forge.export(probe['expr'],release/'rule.py')
        if state.get('adapt',{}).get('history') and state['adapt']['history'][-1]['passed']:
            forge.export(state['adapt']['history'][-1]['selected'],release/'order_candidate.py')
        if probe['failure']:
            (release/'counterexample.json').write_text(json.dumps(probe['failure']),encoding='utf8')
    (root/'state.json').write_text(json.dumps(state,ensure_ascii=False,indent=1),encoding='utf8')
    (root/'STATUS.md').write_text(status(state),encoding='utf8')
    print(status(state)[:650])


if __name__=='__main__':
    main(*sys.argv[1:])
