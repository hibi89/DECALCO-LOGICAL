"""Q11. Generate paired repair experiments from Q4's worst cache losses."""
import json
import forge
import transfer


def from_loss(last):
    task=last['task']
    cases=transfer.cases(task['seed']+20,'cache',*task['env'])
    expr=last['expr']
    scores=[forge.compare(forge.prepare(c),expr) for c in cases]
    if scores!=last['tests']['cache']['values']:
        raise ValueError('Q4 replay mismatch')
    case=dict(cases[scores.index(min(scores))],fee=0)
    result=forge.compare(forge.prepare(case),expr,True)
    if result['saving']>=0:
        return None
    proof=dict(version=1,case=case,program=expr,result=result,
               counterexample=forge.shrink(case,expr))
    forge.replay(proof)
    return dict(lab='lab-1',domain='cache',evidence=proof)


def features(problem):
    head=problem[0]['items'][:24]
    return (len(set(head)),sum(a==b for a,b in zip(head,head[1:])))


def condition(train,old,ctrl):
    # An offline gate sees only the first 24 requests, never their outcomes.
    choices=[]
    for i in (0,1):
        for sign in (1,-1):
            limit=max(sign*features(c)[i] for c in old)
            gate=(i,sign,limit)
            score=gated(train,ctrl,gate)
            if score['used']>=3 and score['net']>0:
                choices.append((score['net'],score['worst'],score['used'],gate))
    return max(choices)[-1] if choices else None


def gated(block,expr,gate):
    i,sign,limit=gate
    used=[c for c in block if sign*features(c)[i]>limit]
    values=[forge.compare(c,expr) for c in used]+[0]*(len(block)-len(used))
    return dict(used=len(used),net=sum(values),worst=min(values))


def trial(last,prior):
    task=last['task']
    proof=prior['evidence']
    forge.replay(proof)
    seed=75000000+100*task['n']
    train=[forge.prepare(dict(c,fee=0)) for c in transfer.cases(seed,'cache',*task['env'])]
    old=[forge.prepare(proof[k]) for k in ('case','counterexample')]
    pool=[expr for group in task['pools'].values() for expr in group]+list(forge.ATOMS)
    scores=[dict(expr=e,train=transfer.merit(transfer.measure(train,e)),
                 old=[forge.compare(c,e) for c in old]) for e in pool]
    ctrl=max(scores,key=lambda r:r['train'])
    safe=[r for r in scores if min(r['old'])>=0]
    new=max(safe,key=lambda r:r['train']) if safe else None
    row=dict(n=task['n'],seed=seed,env=task['env'],count=len(pool),safe=len(safe),
             control=ctrl,repair=new,passed=False)
    if new is None:
        gate=condition(train,old,ctrl['expr'])
        if not gate: return row
        new=dict(expr=ctrl['expr'],gate=gate)
    new=row['repair']=dict(new)
    for r in (ctrl,new):
        r['blocks']=[]
    for offset in (10,20):
        block=[forge.prepare(c) for c in transfer.cases(seed+offset,'cache',*task['env'])]
        for r in (ctrl,new):
            r['blocks'].append(gated(block,r['expr'],r['gate']) if 'gate' in r
                               else transfer.measure(block,r['expr']))
    row['passed']=all(b.get('used',12)>=3 and b['net']>max(0,a['net']) and b['worst']>=a['worst']
                      for a,b in zip(ctrl['blocks'],new['blocks']))
    return row


def tick(state):
    book=state.setdefault('repair',dict(history=[],passed=0,total=0,skipped=0))
    last=state['transfer']['history'][-1]
    prior=book.get('next')
    if prior:
        row=trial(last,prior)
        row['source']=book['source']
        book['history']=(book['history']+[row])[-8:]
        book['total']+=1
        book['passed']+=int(row['passed'])
    fresh=from_loss(last)
    if fresh:
        book.update(next=fresh,source=last['task']['n'])
    else:
        book['skipped']+=1


def release(book,dest):
    if book.get('next'):
        (dest/'loss-record.json').write_text(json.dumps(book['next']),encoding='utf8')


def summary(book):
    rows=['## Q11 · 실패를 고친 규칙의 새 입력 시험','',
          f"누적 {book['total']}회 · 두 묶음 모두 개선 {book['passed']}회 · 비용 제외 후 새 손실 없음 {book['skipped']}회",
          '다음 재시험은 Q4 '+str(book.get('source','대기'))+'번의 원본과 축소 반례를 쓴다. 추가 비용을 뺀 손실이 없으면 직전 반례를 유지한다.',
          '', '|Q4 회차|반례 출처|손실 없는 후보/전체|일반 선택|반례 조건부 선택|통과|',
          '|---|---|---|---|---|---|']
    for r in reversed(book['history']):
        def totals(k):
            return ' / '.join(str(b['net'])+(f" ({b['used']}건 적용)" if 'used' in b else '')
                              for b in (r[k] or {}).get('blocks',[])) or '보류'
        rows.append(f"|{r['n']}|{r['source']}|{r['safe']}/{r['count']}|{totals('control')}|{totals('repair')}|{r['passed']}|")
    return rows+['','새 묶음당 12건의 순절감 합계다. 음수는 손해다. [설계와 한계](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/075)','']
