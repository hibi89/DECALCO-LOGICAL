"""Prequential tests for 083, including a reference replay with a second simulator."""
import csv
import json
from pathlib import Path
import sys
import tempfile

import allocator as a
import forge
from cache_audit import reference

OUT=Path(__file__).resolve().parents[2]/'experiments/083'


def audit(row):
    q=row['question']
    pools={k:a.candidates(q['seed'],k) for k in a.ARMS}
    for options in pools.values():
        assert len(options)==a.WIDTH
        assert len({a.behavior(p) for p in options})==a.WIDTH
        for p in options:
            assert a.behavior(p)==sum(1<<j for j,v in enumerate(forge.signature(p)) if v)
    for index in (1,2,3):
        samples=a.cases(q,index)
        def scores(p):
            out=[]
            for case in samples:
                args=case['items'],case['capacity']
                out.append(reference(*args,None)[0]-reference(*args,p)[0]-case['fee'])
            return out
        limit=max([0]+[sum(scores(p)) for p in forge.ATOMS])
        for arm,r in row['arms'].items():
            if index==1:
                candidates=[(p,scores(p)) for p in pools[arm]]
                winner=max(candidates,key=lambda x:(sum(x[1]),min(x[1]),-len(str(x[0]))))
                assert winner[0]==r['program']
            values=scores(r['program'])
            assert r['gain'][index-1]==sum(values) and r['margin'][index-1]==sum(values)-limit
            assert r['worst'][index-1]==min(values)
            assert r['success']==all(x>0 for x in r['margin'])
            assert r['eligible']==(r['success'] and all(x>=0 for x in r['worst'][1:]))


def run(block):
    belief=a.new()
    train=a.blank()
    blind=a.blank()
    rows=[]
    names=set()
    for t in range(48):
        q=a.question(83000000+100000*block,t,belief)
        before=json.loads(json.dumps(belief))
        row=a.experiment(q)
        if t in (0,32,47): audit(row)
        selected=row['arms'][q['learn']]
        a.learn(belief,q,selected)
        if t<32:
            assert sum(map(sum,belief.values()))==9+t
            assert all(belief[k]==before[k] for k in a.ARMS if k!=q['learn'])
        else:
            names.add(q['learn'])
            assert belief==before and len(names)==1
        a.add(train if t<32 else blind,row)
        rows.append(dict(block=block,**q,**{k:row['arms'][k]['margin'] for k in a.ARMS}))
    return rows,dict(block=block,chosen=q['learn'],belief=belief,train=train,blind=blind)


def integration():
    s={}
    for i in range(3):
        a.tick(s)
        s=json.loads(json.dumps(s))
    b=s['allocator']
    assert b['total']==3 and b['next']['t']==3
    assert a.summary(b)
    with tempfile.TemporaryDirectory() as td:
        a.release(b,Path(td))
        assert json.loads((Path(td)/'allocation.json').read_bytes())==b['history'][-1]
    b['next']['seed']+=1
    try: a.tick(s)
    except ValueError: pass
    else: raise AssertionError('pending question overwritten')
    b.update(total=47,next=a.question(93000000,47,b['belief']))
    a.tick(s)
    assert b['next']==a.question(93100000,0,a.new()) and b['blocks'][-1]['block']==0
    assert a.summary(b)


def main():
    integration()
    all_rows=[]
    reports=[]
    for block in range(8):
        rows,r=run(block)
        all_rows.extend(rows)
        reports.append(r)
        print(block,r['chosen'],r['blind']['success'],flush=True)
    wins=sum(r['blind']['success']['learn']>r['blind']['success']['uniform'] for r in reports)
    totals={k:sum(r['blind']['success'][k] for r in reports) for k in a.POLICIES}
    unique={k:len(set(x for r in reports for x in r['blind']['signatures'][k])) for k in a.POLICIES}
    eligible={k:sum(r['blind']['eligible'][k] for r in reports) for k in a.POLICIES}
    passed=wins>=6 and totals['learn']>max(v for k,v in totals.items() if k!='learn')
    summary=dict(wins=wins,totals=totals,unique=unique,eligible=eligible,passed=passed)
    print(summary)
    result=dict(summary=summary,blocks=reports)
    if '--freeze' in sys.argv:
        with (OUT/'results.json').open('x',encoding='utf8') as f: json.dump(result,f,indent=1)
        with (OUT/'rounds.csv').open('x',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=all_rows[0],lineterminator='\n')
            w.writeheader()
            w.writerows(all_rows)
    assert json.loads((OUT/'results.json').read_bytes())==result
    with (OUT/'rounds.csv').open(encoding='utf8') as f:
        assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in all_rows]


if __name__=='__main__': main()
