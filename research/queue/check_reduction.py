"""085. Independently evaluate all truth rows and compare numbered request traces."""
from pathlib import Path
import json
import sys
import allocator
from cache_audit import interpret,reference
import reduction as r
import forge
import trace_lab

OUT=Path(__file__).resolve().parents[2]/'experiments/085'


def verify(proof):
    p,s,g=(proof[k] for k in ('original','safe','guess'))
    assert forge.valid(s) and r.size(s)<=r.size(p)
    for f in r.ROWS:
        assert interpret(p,f)==interpret(s,f)
    if g:
        assert r.size(g)<r.size(s)
        assert any(interpret(g,f)!=interpret(s,f) for f in r.ROWS)


def audit(row,q):
    arm=q['learn']
    pool=allocator.candidates(q['seed'],arm)
    train=allocator.cases(q,1)
    limit,values=allocator.evaluate(train,pool)
    best=max(range(len(pool)),key=lambda i:(sum(values[i]),min(values[i]),-len(str(pool[i]))))
    p=pool[best]
    proof=r.propose(p,train)
    verify(proof)
    g=proof['guess']
    out=dict(block=row['block'],t=q['t'],proof=proof,count_change=0,path_change=0)
    for index in (1,2,3):
        for case in allocator.cases(q,index):
            args=case['items'],case['capacity']
            value=reference(*args,p)
            assert r.play(*args,proof['safe'])==value
            if g:
                alt=reference(*args,g)
                if index==1: assert alt==value
                else:
                    out['path_change']+=int(value[1]!=alt[1])
                    out['count_change']+=int(value[0]!=alt[0])
    if g:
        seed=85000000+1000*row['block']+q['t']
        tests=r.challenge(p,g,seed)
        for key,k in [('chain',1),('random',2)]:
            count=sum(reference(pair[k],pair[0],p)[0]!=reference(pair[k],pair[0],g)[0]
                      for pair in r.pairs(seed))
            assert tests[key]['count']==count
        out['tests']=tests
    return out


def main():
    # Exercise a prior case without including it in the evaluation.
    source=json.loads((OUT.parent/'084/results.json').read_bytes())[1]['record']['rows']['learn']['rule']
    groups=json.loads((OUT.parent/'084/history.json').read_bytes())
    dev=r.propose(source,trace_lab.split(groups,8,1)[:1])
    verify(dev)
    assert dev['removed']==4 and dev['guess']==['or','recent','return']
    assert r.challenge(source,dev['guess'],85000000,8)['chain']['first']['original']==20
    rows=[]
    previous=json.loads((OUT.parent/'083/results.json').read_bytes())
    for block in previous['blocks']:
        for t in range(32,48):
            q=allocator.question(83000000+block['block']*100000,t,block['belief'])
            assert q['learn']==block['chosen']
            rows.append(audit(block,q))
    summary=dict(universe=len(r.ROWS),rules=len(rows),
                 distinct=len({json.dumps(x['proof']['original']) for x in rows}),
                 operations=sum(r.size(x['proof']['original']) for x in rows),
                 removed=sum(x['proof']['removed'] for x in rows),
                 reduced=sum(bool(x['proof']['removed']) for x in rows),
                 guessed=sum('tests' in x for x in rows))
    for key in ('path_change','count_change'):
        summary[key]=sum(bool(x[key]) for x in rows)
        summary[key+'_inputs']=sum(x[key] for x in rows)
    for key in ('chain','random'):
        summary[key]=sum(bool(x['tests'][key]['count']) for x in rows if 'tests' in x)
    summary['both']=sum(all(t['count'] for t in x['tests'].values()) for x in rows if 'tests' in x)
    print(summary,flush=True)
    data=dict(summary=summary,rows=rows)
    path=OUT/'results.json'
    if '--freeze' in sys.argv:
        with path.open('x',encoding='utf8') as f: json.dump(data,f,indent=1)
    assert json.loads(path.read_bytes())==data
    state={}
    for _ in range(8):
        allocator.tick(state)
        r.tick(state)
        state=json.loads(json.dumps(state))
        assert r.summary(state['reduction'])
    state['reduction']['pending']=dict(dev,seed=85000000)
    allocator.tick(state)
    r.tick(state)
    assert state['reduction']['last']['question']['original']==source


if __name__=='__main__': main()
