"""Reproducible local sessions. Only bounded data, no code, is read from old sessions."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import operators
import planner
import worlds
import recombine

VERSION='DL-session-3'


def snapshot(state):
    w=state.get('worlds',{})
    return dict(version=VERSION,total=w.get('total',0),parent=w.get('parent'),
                spec=w.get('next'),operator=state.get('operators',{}).get('next'))


def restore(data):
    if data.get('version')!=VERSION: raise ValueError('세션 판본이 다릅니다.')
    n,p,s,op=[data[k] for k in ('total','parent','spec','operator')]
    out={'evolution':{'run':'offline'}}
    if type(n)!=int or n<0: raise ValueError('회차 오류')
    if not n:
        if snapshot(out)!=data: raise ValueError('잘못된 시작 기록')
        return out
    if not (type(p)==list and len(p)==4 and all(type(x)==str and planner.valid_term(x) for x in p)):
        raise ValueError('이전 우선순위 오류')
    if not (set(s)=={'source','capacity','window','steps','links','use'} and s['source'] in worlds.SOURCES
            and type(s['steps'])==list and 2<=len(s['steps'])<=5
            and all(type(a)==list and len(a)==2 and a[0] in worlds.OPS and type(a[1])==int
                    and 2<=a[1]<=6 for a in s['steps'])
            and type(s['use'])==list and 2<=len(s['use'])<=3
            and all(type(v)==int and 0<=v<=len(s['steps']) for v in s['use'])
            and all(type(s[k])==int for k in ('capacity','window','links'))
            and s['capacity'] in range(2,7) and s['window'] in (4,6,9) and s['links'] in range(3)):
        raise ValueError('이전 문제 오류')
    out['worlds']=dict(total=n,history=[],passes=0,parent=p,next=s)
    if op is not None:
        if not (type(op)==list and len(op)==3 and op[0] in planner.ARITH and op[2] in operators.TERMS
                and type(op[1])==list and len(op[1])==3 and op[1][0] in planner.ARITH
                and op[1][1]=='?' and op[1][2] in operators.TERMS):
            raise ValueError('연산 기록 오류')
        out['operators']=dict(total=0,history=[],passes=0,skipped=0,wins=[0]*3,matched=[0]*3,next=op)
    return out


def step(state):
    question=worlds.tick(state)
    recombine.tick(state)
    operation=operators.tick(state)
    fragments=state['recombine']
    return dict(question=question,fragments=fragments['history'][-1] if fragments['latest'] else None,
                operation=operation)


def load(path):
    if path.stat().st_size>500000: raise ValueError('기록 파일 크기 오류')
    return json.loads(path.read_text(encoding='utf8'))


def resume(folder):
    nums=[int(d.name) for d in folder.iterdir() if d.name.isascii() and d.name.isdigit()]
    if not nums: raise ValueError('완료한 회차가 없습니다. 새 연구를 선택하세요.')
    n=max(nums)
    if n!=len(nums) or min(nums)<1: raise ValueError('회차 누락을 확인하세요.')
    d=folder/str(n)
    saved=load(d/'checkpoint.json')
    if saved['before']['total']!=n-1: raise ValueError('기록 번호 오류')
    if n>1 and load(folder/str(n-1)/'checkpoint.json')['after']!=saved['before']:
        raise ValueError('직전 회차와 연결되지 않습니다.')
    state=restore(saved['before'])
    records=step(state)
    for k,x in records.items():
        if x!=load(d/(k+'.json')): raise ValueError('직전 회차 재현 불일치 '+k)
    if snapshot(state)!=saved['after']: raise ValueError('인계 기록 불일치')
    return restore(saved['after'])


def run(folder,rounds,continuing=False,progress=None,stop=None):
    if not 1<=rounds<=100: raise ValueError('한 번에 1~100회까지 실행하세요.')
    if continuing: state=resume(folder)
    else:
        folder.mkdir(exist_ok=False)
        state=restore(snapshot({}))
    for _ in range(rounds):
        if stop and stop.is_set(): break
        before=snapshot(state)
        records=step(state)
        after=snapshot(state)
        dest=folder/str(after['total'])
        if dest.exists(): raise ValueError('이미 저장된 회차입니다.')
        with TemporaryDirectory(dir=folder,prefix='.pending-') as tmp:
            d=Path(tmp)
            for k,obj in dict(records,checkpoint=dict(before=before,after=after)).items():
                (d/(k+'.json')).write_text(json.dumps(obj,indent=1),encoding='utf8')
            for key,module in [('worlds',worlds),('recombine',recombine),('operators',operators)]:
                module.release(state[key],d)
            text=describe(records,after['total'])
            (d/'result.md').write_text(text,encoding='utf8')
            d.rename(dest)
        if progress: progress(after['total'],text)
    return state


def describe(records,n):
    q=records['question']
    f=records['fragments']
    r=records['operation']
    lines=[f"제{n}회 · 시드 {q['seed']}",'',
           '다음 문제  '+' → '.join([q['next']['source']]+[f'{k}({a})' for k,a in q['next']['steps']]),
           '다음 규칙의 부모  '+q.get('parent_override',q['winner'])]
    if f:
        lines.append('구간 조합의 추가 순절감  '+str(sum(s['net'] for b in f['blocks'] for s in b['scores']))+'회')
    if r:
        if r['inherited']:
            lines.extend(['','이전 연산을 재사용했을 때 읽기 절감량',
                          f"무작위 연산 1개 대비  {r['matched']:+d}회",
                          f"새 연산 12개 대비  {r['advantage']:+d}회",
                          '음수는 더 읽었다는 뜻입니다.'])
        else: lines.append('첫 연산을 만들었습니다. 다음 회차부터 비교합니다.')
        lines.extend(['','다음 연산의 ?에 새 입력을 넣습니다.',json.dumps(r['next'])])
    else: lines.append('중복을 제외한 평가 자료 부족으로 연산 검사를 보류했습니다.')
    passed=[name for name,row in zip(('순서','조합','연산'),(q,f,r)) if row and row['passed']]
    lines.extend(['','도구 후보  '+(', '.join(passed) if passed else '없음 · 기존 방식 유지')])
    return '\n'.join(lines)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    p.add_argument('--rounds',type=int,default=2)
    p.add_argument('--resume',action='store_true')
    args=p.parse_args()
    run(args.output,args.rounds,args.resume,lambda n,text:print(text,flush=True))
