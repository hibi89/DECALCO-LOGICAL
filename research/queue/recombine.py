"""Q14. Can a losing Q13 rule help as a fragment on fresh inputs?"""
import json
import splice
import worlds


def assess(row):
    if not row['blocks']: return None
    seen={worlds.fingerprint(worlds.make(q['spec'],row['seed']+1)) for q in row['questions']}
    for group in [dict(spec=row['spec'],seeds=row['training_seeds'])]+row['blocks']:
        seen.update(worlds.fingerprint(worlds.make(group['spec'],s)) for s in group['seeds'])
    blocks=[]
    for i,b in enumerate(row['blocks']):
        scores=[]
        cases,seeds=worlds.distinct(b['spec'],row['seed']+4000000+i*30,4,seen)
        if len(cases)!=4: return None
        for case,seed in zip(cases,seeds):
            guided=splice.compare(case,row['policies']['guided'])
            control=splice.compare(case,row['policies']['random'])
            scores.append(dict(seed=seed,fixed=guided['costs']['fixed'],simple=guided['simple']['reads'],
                               guided=guided['combined']['reads'],random=control['combined']['reads'],
                               net=guided['contribution'],pruned=guided['combined']['pruned'],
                               single=guided['costs']['fixed']-guided['standalone_reads']-case['fee']))
        passed=(all(r['net']>=0 for r in scores) and sum(r['net'] for r in scores)>0 and
                sum(r['random']-r['guided'] for r in scores)>0)
        blocks.append(dict(spec=b['spec'],scores=scores,passed=passed))
    return dict(seed=row['seed'],run=row['run'],policy=row['policies']['guided'],blocks=blocks,
                standalone_passed=row['passed'],passed=all(b['passed'] for b in blocks))


def tick(state):
    book=state.setdefault('recombine',dict(history=[],total=0,passes=0))
    r=assess(state['worlds']['history'][-1])
    book['latest']=bool(r)
    if not r: return
    book['history']=(book['history']+[r])[-6:]
    book['total']+=1
    book['passes']+=int(r['passed'])
    if r['passed']:
        # Supply a different research parent only after both independent source checks.
        state['worlds']['parent']=r['policy']
        state['worlds']['history'][-1]['parent_override']='Q14'


def release(book,dest):
    if not book['latest']: return
    r=book['history'][-1]
    if not r['passed']: return
    splice.export(r['policy'],dest/'window_planner.py')
    b=r['blocks'][1]
    seed=min(b['scores'],key=lambda s:s['net'])['seed']
    case=worlds.make(b['spec'],seed)
    log=dict(case=case,result=splice.compare(case,r['policy']))
    (dest/'window_plan.json').write_text(json.dumps(log),encoding='utf8')


def summary(book):
    if not book['latest']: return ['## Q14 · 문제 생성 보류','']
    r=book['history'][-1]
    scores=[s for b in r['blocks'] for s in b['scores']]
    return ['## Q14 · 탈락한 규칙을 구간별로 재사용하면','',
            f"누적 {book['total']}회 · 두 원천에서 모두 통과 {book['passes']}회",
            '단독 순절감 '+str([s['single'] for s in scores]),
            '대조군만 섞은 경우 대비 추가 순절감 '+str([s['net'] for s in scores]),
            '[비교 기준](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/078)','']
