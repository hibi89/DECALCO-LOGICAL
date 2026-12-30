"""Experiment 074: produce the locked search program before running the held-out suite."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import random
from time import perf_counter
import zlib
import mine
import sequence
import strategy as s
from check_sequence import independent

FOLDER=Path(__file__).resolve().parents[2]/'experiments'/'074'


def split():
    data=mine.streams()
    groups=sorted({k.split('/')[1] for k in data})
    random.Random(74031).shuffle(groups)
    sections=[]
    prior=set()
    for ids in (groups[:8],groups[8:16],groups[16:]):
        part={k:x for k,x in data.items() if k.split('/')[1] in ids and tuple(x) not in prior}
        prior.update(tuple(x) for x in part.values())
        sections.append(part)
    return sections


def group(key): return key.split('/')[1]


def objective(rows):
    totals={}
    for k,(base,size) in rows.items():
        a,b=totals.get(group(k),(0,0))
        totals[group(k)]=(a+base,b+size)
    return (sum(Fraction(a-b,a) for a,b in totals.values())/len(totals),
            -sum(size for base,size in rows.values()))


def score(columns,policy):
    return objective({k:(c.base,c.search(policy)['size']) for k,c in columns.items()})


def propose(rng,parents):
    def instruction():
        return [rng.choice(choices) for choices in (s.OBSERVE,s.SIGNAL,s.APPLY)]
    if not parents: return [instruction() for _ in range(s.WIDTH)]
    a,b=rng.sample(parents,2)
    pivot=rng.randint(1,s.WIDTH-1)
    child=a[:pivot]+b[pivot:]
    child[rng.randrange(s.WIDTH)]=instruction()
    return child


def learn(develop,select):
    rng=random.Random(74032)
    dev={k:s.Column(x) for k,x in develop.items()}
    valid={k:s.Column(x) for k,x in select.items()}
    history=[]
    parents=[]
    for generation in range(4):
        children=[]
        while len(children)<12:
            child=propose(rng,parents)
            if child not in children+parents: children.append(child)
        ranked=sorted([(score(dev,p),p) for p in parents+children],reverse=True)
        history.append([dict(score=str(a),total=-b,policy=p) for (a,b),p in ranked])
        parents=[p for _,p in ranked[:4]]
    finals=sorted([(score(valid,p),p) for p in parents],reverse=True)
    return dict(policy=finals[0][1],dev=history,
                validation=[dict(score=str(a),total=-b,policy=p) for (a,b),p in finals],
                zlib=zlib.ZLIB_RUNTIME_VERSION,develop=list(dev),select=list(valid))


def benchmark(data,policy):
    rows={}
    for name,x in data.items():
        report={}
        for key,method in [('fixed','fixed'),('random','random'),('q7','q7'),('evolved',policy)]:
            start=perf_counter()
            c=s.Column(x)
            result=c.search(method)
            elapsed=perf_counter()-start
            assert len(c.sizes)==len(result['tried'])==12
            assert independent(c.blob(result['winner']))==x
            report[key]=dict(result,ms=round(1000*elapsed,3))
        start=perf_counter()
        _,trials=sequence.discover(x)
        best=min(trials,key=lambda item:item['size'])
        if best['size']<=len(sequence.decimal(x)):
            blob=sequence.encode(x,best['lags'])
        else: blob=sequence.decimal(x)
        elapsed=perf_counter()-start
        assert independent(blob)==x
        report['full']=dict(size=len(blob),ms=round(1000*elapsed,3),trials=len(trials)+1)
        rows[name]=dict(base=c.base,report=report)
    return rows


def summary(rows):
    methods=['fixed','random','q7','evolved','full']
    stats={}
    for method in methods:
        val,total=objective({k:(x['base'],x['report'][method]['size']) for k,x in rows.items()})
        totals={}
        for key,r in rows.items():
            pid=group(key)
            totals[pid]=totals.get(pid,0)+r['report'][method]['size']
        stats[method]=dict(percent=round(float(val)*100,5),total=-total,groups=totals,
                           ms=round(sum(x['report'][method]['ms'] for x in rows.values()),2))
    new=stats['evolved']
    for key,r in stats.items():
        r['new_wins']=sum(new['groups'][i]<size for i,size in r['groups'].items())
        r['ties']=sum(new['groups'][i]==size for i,size in r['groups'].items())
    passed=all(new['percent']>stats[m]['percent'] and new['total']<stats[m]['total']
               and stats[m]['new_wins']>len(new['groups'])/2 for m in methods[:3])
    return dict(passed=passed,stats=stats)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['learn','test'])
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    if args.output.exists(): raise ValueError('choose a fresh path')
    dev,sel,test=split()
    if args.mode=='learn':
        result=learn(dev,sel)
        print(result['validation'][0],flush=True)
    else:
        locked=json.loads((FOLDER/'locked.json').read_text(encoding='utf8'))
        if list(dev)!=locked['develop'] or list(sel)!=locked['select']:
            raise ValueError('archive changed')
        rows=benchmark(test,locked['policy'])
        result=dict(rows=rows,summary=summary(rows),zlib=zlib.ZLIB_RUNTIME_VERSION)
        print(result['summary'],flush=True)
    args.output.write_text(json.dumps(result,indent=1),encoding='utf8')


if __name__=='__main__': main()
