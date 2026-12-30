"""Recombine legal order fragments. The cache crosses every window boundary."""
import json
from pathlib import Path

from planner import BASES, validate, audit, plan

FROZEN = None  # recipe


def join(data,options,limit=32):
    tasks=data['tasks']
    cap,win=data['capacity'],data['window']
    paths={(): (0,None)}
    pruned=0
    for i in range(0,len(tasks),win):
        fragments={}
        for k,opt in options.items():
            fragment=tuple(opt['order'][i:i+win])
            fragments.setdefault(fragment,k)
        candidates={}
        for state,(paid,prev) in paths.items():
            for seq,label in fragments.items():
                cache=list(state)
                cost=paid
                for j in seq:
                    for x in tasks[j]:
                        if x in cache: cache.remove(x)
                        else:
                            cost+=1
                            if len(cache)==cap: cache.pop(0)
                        cache.append(x)
                key=tuple(cache)
                if key not in candidates or cost<candidates[key][0]:
                    candidates[key]=(cost,(label,seq,prev))
        pruned+=max(0,len(candidates)-limit)
        paths=dict(sorted(candidates.items(),key=lambda kv:kv[1][0])[:limit])
    cost,node=min(paths.values(),key=lambda item:item[0])
    labels=[]
    blocks=[]
    while node:
        label,seq,node=node
        blocks.append(seq)
        labels.append(label)
    order=[j for seq in reversed(blocks) for j in seq]
    if audit(data,order)!=cost: raise ValueError('invalid recombination')
    return dict(order=order,reads=cost,pruned=pruned,labels=labels[::-1])


def compare(data,policy):
    validate(data)
    plans={k:plan(data,v) for k,v in BASES.items()}
    fixed=min(plans,key=lambda k:plans[k]['reads'])
    simple=join(data,plans)
    trial=plan(data,policy)
    combined=join(data,dict(plans,generated=trial))
    options={'fixed':plans[fixed],'simple':simple,'combined':combined}
    costs={k:v['reads']+(0 if k=='fixed' else data['fee']) for k,v in options.items()}
    mode=min(costs,key=costs.get)
    return dict(version=1,policy=policy,mode=mode,fixed=fixed,costs=costs,order=options[mode]['order'],
                simple=simple,combined=combined,standalone_reads=trial['reads'],
                contribution=simple['reads']-combined['reads']-data['fee'],
                gain=plans[fixed]['reads']-simple['reads']-data['fee'])


def export(policy,path):
    a=Path(__file__).with_name('planner.py').read_text(encoding='utf8').split('def decide(')[0]
    b=Path(__file__).read_text(encoding='utf8')
    b=b[b.index('FROZEN = None  # recipe'):].replace('FROZEN = None  # recipe','FROZEN = '+repr(policy),1)
    b=b[:b.index('def export(')]+b[b.index('\ndef cli('):]
    compile(a+b,'planner_export','exec')
    with path.open('x',encoding='utf8') as f: f.write(a+b)


def cli():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('--record',type=Path)
    p.add_argument('--replay',action='store_true')
    a=p.parse_args()
    if not FROZEN: p.error('run the exported file')
    if a.path.stat().st_size>16000000: p.error('too large')
    payload=json.loads(a.path.read_text(encoding='utf-8-sig'))
    data=payload['case'] if a.replay else payload
    r=compare(data,FROZEN)
    if a.replay and payload['result']!=r: raise ValueError('record mismatch')
    if a.record:
        with a.record.open('x',encoding='utf8') as f: json.dump(dict(case=data,result=r),f)
    print(json.dumps({k:r[k] for k in ('mode','fixed','costs','order','contribution','gain')}))


if __name__=='__main__': cli()
