"""EXP080. Independent last-use audit for every single change and pair."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import forge
import interactions
from check_forge import interpret

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'experiments/080'


def audit(case,rule,record):
    a=case['items']
    c=case['capacity']
    allow=[]
    for i,x in enumerate(a):
        tail=a[max(0,i-2*c):i]
        full=a[max(0,i-4*c):i]
        n=tail.count(x)
        flags=dict(recent=n>0,repeat=n>1,dense=len(set(tail))<=c,
                   near=x in tail[-max(1,c//2):],pair=bool(i and a[i-1]==x),hot=full.count(x)>=3,
                   quiet=len(set(tail[-c:]))<c,burst=n>2,crowd=len(set(tail))>c+1)
        flags['return']=x in full and n==0
        allow.append(interpret(rule,flags))
    def execute(force):
        seen={}
        misses=0
        refused=[]
        admitted=[]
        for pos,item in enumerate(a):
            if item not in seen:
                misses+=1
                if len(seen)==c:
                    if not allow[pos]:
                        if pos not in force:
                            refused.append(pos)
                            continue
                        admitted.append(pos)
                    del seen[min(seen,key=seen.get)]
            seen[item]=pos
        return misses,refused,admitted
    base,skip,_=execute([])
    assert base==record['reads'] and len(skip)==record['skips']
    assert record['lru']==sum(x not in list(dict.fromkeys(reversed(a[:i])))[:c] for i,x in enumerate(a))
    single={i:base-execute([i])[0] for i in skip}
    assert max(single.values(),default=0)==record['singles']
    pairs=0
    hits=[]
    for k,i in enumerate(skip):
        for j in skip[k+1:]:
            reads,_,used=execute([i,j])
            if used!=[i,j]: continue
            pairs+=1
            if reads<base and single[i]<=0 and single[j]<=0:
                hits.append(dict(positions=[i,j],alone=[single[i],single[j]],gain=base-reads,linked=True))
    assert record['pairs']==pairs and record['linked']==len(hits)
    assert record['first']==(hits[0] if hits else None)
    return hits


def baseline():
    if '--freeze' in sys.argv:
        raw=subprocess.check_output(['git','show','604d1f8:state.json'],cwd=ROOT)
        source=[dict(expr=r['expr'],task={k:r['task'][k] for k in ('seed','n','env')},
                     tests=dict(cache=dict(values=r['tests']['cache']['values'])))
                for r in json.loads(raw)['transfer']['history']]
        with (OUT/'input.json').open('x',encoding='utf8') as f: json.dump(source,f,indent=1)
    rows=[]
    source=json.loads((OUT/'input.json').read_bytes())
    assert len(source)==8
    state=dict(evolution=dict(run='test'),transfer=dict(history=source[:2]))
    interactions.tick(state)
    q=state['pairs']['pending']
    assert q['positions']==[37,38] and state['pairs']['history'][0]['original']['lru']==69
    state['transfer']['history']=source[:3]
    interactions.tick(state)
    last=state['pairs']['last']
    assert last['question']==q and last==interactions.follow(q)
    assert [t['capacity'] for t in last['checks']]==[q['case']['capacity']+d for d in (-1,1)]
    assert interactions.summary(state['pairs'])
    for row in source:
        result=interactions.experiment(row)
        if not result:
            print(row['task']['n'],'no raw loss')
            continue
        cases=interactions.sample(row)
        fixed=(result['original']['first'] or {}).get('positions')
        for case,key in zip(cases,('original','same','changed')):
            record=result[key]
            hits=audit(case,row['expr'],record)
            match=bool(fixed and any(h['positions']==fixed for h in hits))
            if key!='original': assert match==bool((record['held'] or {}).get('linked'))
            first=record['first'] or {}
            rows.append(dict(n=result['n'],sample=key,reads=record['reads'],skips=record['skips'],
                             eligible=record['pairs'],linked=len(hits),first=first.get('positions',''),
                             alone=first.get('alone',''),gain=first.get('gain',''),held=match if key!='original' else ''))
    if '--freeze' in sys.argv:
        with (OUT/'results.csv').open('x',encoding='utf8',newline='') as f:
            out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            out.writeheader()
            out.writerows(rows)
    with (OUT/'results.csv').open(encoding='utf8') as f:
        assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in rows]
    for name in ('original','same','changed'):
        g=[r for r in rows if r['sample']==name]
        print(name,len(g),sum(bool(r['linked']) for r in g),sum(bool(r['held']) for r in g),
              sum(r['eligible'] for r in g),sum(r['linked'] for r in g))


def regression():
    case=json.loads(Path(forge.__file__).with_name('loss.json').read_bytes())
    p=forge.evidence(case,'hot')
    assert p['counterexample']==dict(case,fee=0)
    assert p['diagnosis']['admit_once']['best']==dict(index=3,first_effect=4,gain=1,reads=4)
    assert forge.replay(p)==p['result']
    old=dict(version=1,program='hot',case=case,result=p['result'],counterexample=forge.shrink(case,'hot'))
    assert forge.replay(old)==p['result']
    p['diagnosis']['gross']=77
    try: forge.replay(p)
    except ValueError: pass
    else: raise AssertionError('corrupt evidence')
    fee=forge.evidence(dict(case,items=case['items'][:3]),'hot')
    assert fee['diagnosis']['reason']=='fee' and fee['counterexample']==fee['case']
    assert forge.replay(fee)==fee['result']
    sys.path.insert(0,str(OUT))
    import chainproof
    rule=next(r['expr'] for r in json.loads((OUT/'input.json').read_bytes()) if r['task']['n']==16)
    for c in range(2,33):
        for k in range(2,c+1):
            for r in range(k+1):
                a=chainproof.family(c,k,r)
                assert chainproof.accepts(a,c)==[forge.truth(rule,forge.signals(a[:i],x,c)) for i,x in enumerate(a)]


if __name__=='__main__':
    regression()
    baseline()
