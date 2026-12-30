"""Local explanations for v6 chronological records. No input identifiers are displayed."""
import reduction as r
import witness
from cache_audit import reference


def pretty(p):
    if isinstance(p,str): return p
    op,x,y=p
    if op=='unless': return '('+pretty(x)+' 이고 '+pretty(y)+' 아님)'
    if op=='xor': return '('+pretty(x)+', '+pretty(y)+' 중 하나만)'
    token={'or':'또는','and':'그리고'}[op]
    return '('+pretty(x)+' '+token+' '+pretty(y)+')'


def meaning(c):
    return dict(recent=f'직전 {2*c}개에 등장',repeat=f'직전 {2*c}개에 두 번 이상 등장',
                dense=f'직전 {2*c}개에서 문서 종류가 {c}개 이하',
                near=f'직전 {max(1,c//2)}개에 등장',pair='바로 앞과 같은 문서',
                hot=f'직전 {4*c}개에 세 번 이상 등장',quiet=f'직전 {c}개에서 문서 종류가 {c}개 미만',
                burst=f'직전 {2*c}개에 세 번 이상 등장',crowd=f'직전 {2*c}개에서 문서 종류가 {c+1}개 초과',
                **{'return':f'직전 {4*c}개에 등장했지만 직전 {2*c}개에는 없음'})


def analysis(record,method):
    from trace_lab import split
    c=record['capacity']
    train,valid,test=split(record['groups'],c,record['fee'])
    p=record['rows'][method]['rule']
    task=witness.create(p,[train],85000000,c)
    safe=task['safe']
    for case in (train,valid,test):
        if reference(case['items'],c,p)!=reference(case['items'],c,safe):
            raise ValueError('입력 재검사 불일치')
    guess=task['guess']
    evidence=None
    if guess:
        evidence=r.challenge(p,guess,85000000,c)
        witness.incorporate(task,evidence)
        while not task.get('stop'): witness.advance(task)
    return dict(original=p,safe=safe,guess=guess,challenge=evidence,steps=task['steps'],stop=task.get('stop'))


def describe_rule(record,method):
    c=record['capacity']
    report=analysis(record,method)
    p,s,g=(report[k] for k in ('original','safe','guess'))
    lines=['규칙 검산  /  보관함이 찼고 요청 문서가 없을 때만 적용',
           f'연산 {r.size(p)}개 → {r.size(s)}개 · 신호 {len(r.ROWS)}가지 및 입력 세 구간에서 일치',
           '원래 식    '+pretty(p),'동등한 식    '+pretty(s)]
    labels=meaning(c)
    used=pretty(p)+' '+pretty(s)+' '+(pretty(g) if g else '')
    for k,v in labels.items():
        if k in used: lines.append(k+'    '+v)
    lines+=['','더 짧은 가설  /  내보내는 규칙에는 반영하지 않음']
    if not g:
        lines.append('찾아본 후보 중 학습 판단을 유지하는 더 짧은 가설이 없습니다.')
    else:
        lines+=['학습 구간에서만 맞춘 식    '+pretty(g)]
        tests=report['challenge']
        lines.append('각 32개 합성 입력 중 읽기 수 차이  ·  반복 구조 '+
                     str(tests['chain']['count'])+'건 / 균일 난수 '+str(tests['random']['count'])+'건')
        example=tests['chain']['first'] or tests['random']['first']
        if not example and report['steps']:
            example=report['steps'][0]['example']
        if example:
            seq=example['items']
            left=reference(seq,c,p)[1]
            right=reference(seq,c,g)[1]
            first=min(set(left)^set(right))
            lines.extend(['반례의 문서 번호    '+' '.join(map(str,seq)),
                          f'{first+1}번째 요청에서 처음으로 적중 여부가 달라집니다.',
                          f'전체 읽기 수    원래 식 {len(left)}회 / 더 짧은 가설 {len(right)}회'])
        else:
            lines.append('반례를 찾지 못했습니다. 모든 입력에서 같다고 판정할 수 없습니다.')
        lines+=['','발견한 반례를 반영한 후속 시험']
        if tests['chain']['first'] or tests['random']['first']:
            lines.append('앞에서 찾은 반례를 통과하지 못하는 가설을 제거했습니다.')
        for i,step in enumerate(report['steps']):
            lines.append(f"{i+1}차    {pretty(step['guess'])} · 32건 중 반례 {step['repeat']}건")
        lines.append(dict(exhausted='발견한 반례를 반영하니 남은 단축 후보가 없습니다.',
                          unresolved='추가 반례를 발견하지 못해 보류했습니다.',
                          limit='네 차례 시험 후 남은 후보는 보류했습니다.')[report['stop']])
    lines.append('연산 수 감소는 실행 시간 단축이나 새로운 자료의 이득을 보장하지 않습니다.')
    return '\n'.join(lines)
