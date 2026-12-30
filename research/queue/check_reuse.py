"""Replay fixed 082 observations and independently check all input-level scores."""
import csv
import json
from pathlib import Path
import statistics
import subprocess
import sys
from time import perf_counter
from check_online import independent
import interactions
import online
import reuse

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'experiments/082'


def sources():
    path=OUT/'training.json'
    if '--freeze' in sys.argv:
        src=json.loads((ROOT/'experiments/081/sources.json').read_bytes())
        bank=[]
        prior=None
        for row in src:
            q=interactions.propose(row,interactions.experiment(row))
            if q and q['positions']:
                model=online.fit(q,row['task']['env'],prior)
                prior=(online.evaluate(model)['loss'] or {}).get('case')
                bank.append([q,model])
        s=json.loads(subprocess.check_output(['git','show','df80b39:state.json'],cwd=ROOT))
        bank.append([s['pairs']['pending'],s['online']['history'][-1]['model']])
        with path.open('x',encoding='utf8') as f: json.dump(bank,f,indent=1)
    return json.loads(path.read_bytes())


def benchmark(q,m,data):
    order=['plain',*reuse.METHODS]
    times={k:[] for k in order}
    for i in range(5):
        for k in order[i%4:]+order[:i%4]:
            t=perf_counter()
            if k=='plain':
                opts=list(reuse.options(q,m,'fixed'))
                best=reuse.choose(reuse.raw(data,opts))
                assert opts[best]==m['models']['linked']
            else: reuse.search(q,m,data,k)
            times[k].append((perf_counter()-t)*1000)
    return {k:round(statistics.median(v),3) for k,v in times.items()}


def audit(q,m):
    assert online.fit(q,m['env'],m['prior'])==m
    data=reuse.training(q,m)
    result=reuse.experiment(q,m)
    for k in reuse.METHODS:
        policy=result['policies'][k]
        opts=list(reuse.options(q,m,k))
        rows,count=reuse.score(data,opts,result['budget'])
        assert count==policy['replays']<=result['budget']
        assert rows==reuse.raw(data,opts[:len(rows)])
        assert len(rows)==policy['tested']>=16
        assert opts[reuse.choose(rows)]==policy['pattern']
    costs={k:dict.fromkeys(reuse.NAMES,0) for k in result['stats']}
    losses=dict.fromkeys(costs,0)
    for name,seed,j,case in online.trials(dict(seed=82000000+100*q['n'],env=m['env'])):
        for k in reuse.NAMES:
            rule=None if k=='lru' else m['rule']
            pattern=result['policies'][k]['pattern'] if k in reuse.METHODS else None
            acts=independent(case,rule,pattern)
            cost=len(acts)-acts.count('hit')+int(k!='lru')
            costs[name][k]+=cost
            if k=='lru': lru=cost
            if k=='extend': losses[name]+=int(cost>lru)
    for name,v in result['stats'].items():
        assert costs[name]==v['costs'] and losses[name]==v['losses'] and v['count']==48
    return result


def counterexample():
    # End overlaps at t=2. It stops a timer that would admit x=3 at t=3.
    d=(1,[(0,True,0),(1,False,1),(2,False,3),(3,False,2),(3,False,0)])
    a=dict(start=[1,1],end=[2,2],gap=1)
    b=dict(a,end=[3,2])
    idx=reuse.Index(d)
    assert idx.key(a)!=idx.key(b)
    assert reuse.raw([d],[a,b])==[[5],[4]]
    assert reuse.score([d],[a,b],1)==([[5]],1)
    assert reuse.score([d],[a,a,b],2)==([[5],[5],[4]],2)


def main():
    counterexample()
    results=[]
    times=[]
    for q,m in sources():
        row=audit(q,m)
        results.append(row)
        print(q['n'],[(k,p['tested'],p['replays'],p['index']) for k,p in row['policies'].items()],
              [list(v['costs'].values()) for v in row['stats'].values()],flush=True)
        if '--time' in sys.argv:
            times.append(dict(n=q['n'],**benchmark(q,m,reuse.training(q,m))))
            print(times[-1],flush=True)
    path=OUT/'results.json'
    if '--freeze' in sys.argv:
        with path.open('x',encoding='utf8') as f: json.dump(results,f,indent=1)
    assert json.loads(path.read_bytes())==results
    if times and '--freeze' in sys.argv:
        with (OUT/'times.csv').open('x',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=times[0],lineterminator='\n')
            w.writeheader()
            w.writerows(times)


if __name__=='__main__': main()
