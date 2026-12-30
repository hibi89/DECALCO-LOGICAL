"""086. Holdout, independent checks, and checkpoint/resume."""
import json
from collections import Counter
from pathlib import Path
import sys
import allocator as a
from cache_audit import reference
import reduction as r
import witness as w
import trace_lab

OUT=Path(__file__).resolve().parents[2]/'experiments/086'


def run():
    cases=[]
    for block,arm in enumerate(trace_lab.FROZEN):
        for t in range(32):
            seed=86000000+100000*block+100*t
            q=a.question(seed,0,a.new())
            train=a.cases(q,1)
            pool=a.candidates(seed,arm)
            limit,values=a.evaluate(train,pool)
            best=max(range(len(pool)),key=lambda i:(sum(values[i]),min(values[i]),-len(str(pool[i]))))
            p=pool[best]
            task=w.create(p,train,seed+20)
            if not task['guess']: continue
            assert task['guess']==r.propose(p,train)['guess']
            seen=[]
            while not task.get('stop'):
                g=task['guess']
                assert g not in seen
                seen.append(g)
                for case in train:
                    assert reference(case['items'],case['capacity'],p)==reference(case['items'],case['capacity'],g)
                for prior in task['steps']:
                    e=prior['example']
                    assert reference(e['items'],e['capacity'],p)==reference(e['items'],e['capacity'],g)
                w.advance(task)
                step=task['steps'][-1]
                counts=[0,0,0]
                for c,seq in w.probes(step['seed']):
                    x,y=[reference(seq,c,rule) for rule in (p,g)]
                    counts[0]+=int(x[0]!=y[0])
                    counts[1]+=int(x[1]!=y[1])
                    # The state just after the penultimate request can differ even
                    # when the last request did not expose that difference.
                    example=w.first(seq,c,p,g)
                    if example:
                        counts[2]+=1
                        cl=example['items']
                        assert cl[-1]==cl[-2] and len(cl)<=len(seq)
                        assert r.play(cl[:-1],c,p)==r.play(cl[:-1],c,g)
                        assert abs(r.play(cl,c,p)[0]-r.play(cl,c,g)[0])==1
                assert counts==[step[k] for k in ('count','path','repeat')]
                task=json.loads(json.dumps(task))
            cases.append(task)
    summary=dict(eligible=len(cases),trials=sum(len(t['steps']) for t in cases),
                 refuted=sum(bool(s['example']) for t in cases for s in t['steps']),
                 stopped=dict(Counter(t['stop'] for t in cases)))
    for k in ('count','path','repeat'):
        summary[k]=sum(bool(t['steps'][0][k]) for t in cases)
        summary[k+'_streams']=sum(t['steps'][0][k] for t in cases)
    print(summary,flush=True)
    output=dict(summary=summary,cases=cases)
    path=OUT/'results.json'
    if '--freeze' in sys.argv:
        with path.open('x',encoding='utf8') as f: json.dump(output,f,indent=1)
    assert json.loads(path.read_bytes())==output
    state={}
    for _ in range(32):
        a.tick(state)
        r.tick(state)
        w.tick(state)
        state=json.loads(json.dumps(state))
        assert w.summary(state['witness'])
    assert state['witness']['checked']+state['witness'].get('received',0)>0
    print('live simulation',state['witness']['checked'],state['witness']['found'])


if __name__=='__main__': run()
