"""084. Replay a chronological request stream locally. No network or automatic saves."""
import argparse
import json
from pathlib import Path
import random
import allocator
import cache_scores
import forge
from cache_audit import reference

FROZEN=('or','or','free','free','and','switch','or','switch')
METHODS=(*allocator.POLICIES,'atom')


def read(path):
    if path.stat().st_size>4000000: raise ValueError('파일 한도 4 MB')
    return path.read_text(encoding='utf-8-sig')


def numbered(lines):
    ids={}
    groups=[]
    for line in lines:
        if not line.strip(): continue
        groups.append([ids.setdefault(line,len(ids))])
        if len(groups)>20000: raise ValueError('최대 20,000개 요청')
    return groups


def split(groups,capacity,fee,reverse=False):
    if (not isinstance(groups,list) or not 4<=len(groups)<=20000 or
        any(not isinstance(g,list) or not g for g in groups) or
        sum(map(len,groups))>20000 or
        any(type(x)!=int or not 0<=x<20000 for g in groups for x in g)):
        raise ValueError('4개 이상 묶음, 총 20,000건 이내의 번호 요청이 필요합니다.')
    n=len(groups)
    cuts=(0,n//2,n//2+(n-n//2)//2,n)
    data=[]
    for i,j in zip(cuts,cuts[1:]):
        items=[x for g in groups[i:j] for x in (reversed(g) if reverse else g)]
        case=dict(domain='cache',capacity=capacity,fee=fee,items=items)
        forge.validate(case)
        data.append(case)
    return data


def pools():
    result={k:[] for k in METHODS}
    for i,choice in enumerate(FROZEN):
        seed=84000000+100*i
        opts={k:allocator.candidates(seed,k) for k in allocator.ARMS}
        arm=random.Random(seed+5).choice(allocator.ARMS)
        for key in allocator.POLICIES:
            result[key].extend(opts[{'learn':choice,'uniform':arm}.get(key,key)])
    result['atom']=list(forge.ATOMS)
    return result


def measure(case,expr):
    proof=forge.compare(forge.prepare(case),expr,True)
    base=reference(case['items'],case['capacity'],None)[0]
    value=reference(case['items'],case['capacity'],expr)[0]
    if (base,value)!=(proof['base'],proof['trial']): raise ValueError('independent replay disagreement')
    return base-value-case['fee']


def research(groups,capacity,fee):
    train,validation,test=split(groups,capacity,fee)
    opts=pools()
    programs=[p for values in opts.values() for p in values]
    scores,count=cache_scores.column(forge.prepare(train),programs)
    rows={}
    index=0
    for key,choices in opts.items():
        values=scores[index:index+len(choices)]
        best=max(range(len(values)),key=lambda i:values[i])
        index+=len(values)
        rule=choices[best]
        if measure(train,rule)!=values[best]: raise ValueError('training disagreement')
        rows[key]=dict(rule=rule,index=best,unique=len(set(map(allocator.behavior,choices))),train=values[best])
    for r in rows.values():
        r['validation']=measure(validation,r['rule'])
        r['keep']=min(r['train'],r['validation'])>0
    for r in rows.values():
        r['test']=measure(test,r['rule'])
        r['accepted']=r['keep'] and r['test']>0
        r['realized']=r['test'] if r['accepted'] else 0
    return dict(version=1,groups=groups,capacity=capacity,fee=fee,rows=rows,replays=count,
                lengths=[len(c['items']) for c in (train,validation,test)],
                baseline=[forge.prepare(c)[2] for c in (train,validation,test)])


def verify(record):
    expected=research(record['groups'],record['capacity'],record['fee'])
    if json.dumps(expected,sort_keys=True)!=json.dumps(record,sort_keys=True):
        raise ValueError('기록과 재계산이 일치하지 않습니다.')
    return expected


def describe(record):
    lines=[f"요청 수 {record['lengths']} · LRU {record['baseline']}",
           '각 숫자는 학습 / 검증 / 마지막 시험의 순절감입니다.']
    for key,r in record['rows'].items():
        name={'learn':'학습 선택','uniform':'균등 추첨','free':'자유 조합','and':'교집합',
              'or':'합집합','switch':'혼잡 분기','atom':'단일 신호'}[key]
        lines.append(f"{name}   {r['train']:+} / {r['validation']:+} / {r['test']:+}   "+
                     ('연구 후보' if r['accepted'] else 'LRU 유지'))
    lines.append('한 기록을 구간별로 나눠 다시 계산한 결과입니다. 실시간 성능을 보장하지 않습니다.')
    return '\n'.join(lines)


def export(record,method,target):
    row=verify(record)['rows'][method]
    if not row['accepted']: raise ValueError('기준 미통과 · 도구를 저장하지 않았습니다.')
    root=Path(__file__).resolve().parent
    helper=(root/'cache_audit.py').read_text(encoding='utf8').replace('import forge','ATOMS='+repr(forge.ATOMS)).replace('forge.ATOMS','ATOMS')
    template=(root/'trace_tool.tpl').read_text(encoding='utf8')
    from reduction import reduce_rule
    reduced=reduce_rule(row['rule'])
    for case in split(record['groups'],record['capacity'],record['fee']):
        args=case['items'],case['capacity']
        if reference(*args,row['rule'])!=reference(*args,reduced):
            raise ValueError('단축 식의 읽기 위치가 다릅니다.')
    payload=(record['capacity'],record['fee'],reduced)
    source=helper+'\n'+template.replace('__POLICY__',repr(payload))
    compile(source,str(target),'exec')
    with Path(target).open('x',encoding='utf8') as f: f.write(source)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('--capacity',type=int,default=4)
    p.add_argument('--fee',type=int,default=1)
    p.add_argument('--record',type=Path)
    p.add_argument('--replay',action='store_true')
    p.add_argument('--method',choices=METHODS,default='learn')
    p.add_argument('--export',type=Path)
    p.add_argument('--explain',action='store_true')
    args=p.parse_args()
    raw=read(args.input)
    if args.replay: result=verify(json.loads(raw))
    else: result=research(numbered(raw.splitlines()),args.capacity,args.fee)
    print(describe(result))
    if args.explain:
        from explain_rule import describe_rule
        print(describe_rule(result,args.method))
    if args.record:
        with args.record.open('x',encoding='utf8') as f: json.dump(result,f)
    if args.export: export(result,args.method,args.export)
