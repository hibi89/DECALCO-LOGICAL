"""Offline plan for tasks with ordered resource lists, precedence and bounded reordering."""
import argparse
from collections import OrderedDict
import json
from pathlib import Path

FIXED = None  # frozen policy
FIELDS=('hits','resident','repeat','join','kept','rare','unlock','early','recent','next')
BASES={'original':['early'],'join':['join'],'greedy':['hits'],'overlap':['resident','hits'],
       'reuse':['hits','join','kept']}


def validate(data):
    if not isinstance(data,dict): raise ValueError('object required')
    for key,lo,hi in [('window',1,32),('capacity',1,64),('fee',0,1000000)]:
        if type(data.get(key))!=int or not lo<=data[key]<=hi: raise ValueError(key)
    tasks=data.get('tasks')
    if not isinstance(tasks,list) or not 1<=len(tasks)<=10000: raise ValueError('task count')
    for t in tasks:
        if not isinstance(t,list) or not 1<=len(t)<=12: raise ValueError('task size')
        if any(type(x) not in (int,str) or not 1<=len(str(x))<=100 for x in t): raise ValueError('invalid id')
    edges=data.get('deps',[])
    if type(edges)!=list or len(edges)>50000: raise ValueError('dependency count')
    for e in edges:
        if (type(e)!=list or len(e)!=2 or not all(type(v)==int for v in e)
            or not 0<=e[0]<e[1]<len(tasks)): raise ValueError('input must already be topologically sorted')


def audit(data,order):
    tasks=data['tasks']
    if sorted(order)!=list(range(len(tasks))): raise ValueError('missing or duplicated task')
    pos={v:i for i,v in enumerate(order)}
    if any(i//data['window']!=v//data['window'] for i,v in enumerate(order)):
        raise ValueError('window violation')
    if any(pos[a]>=pos[b] for a,b in data.get('deps',[])): raise ValueError('precedence violation')
    cache=OrderedDict()
    misses=0
    for i in order:
        for x in tasks[i]:
            if x in cache: cache.move_to_end(x)
            else:
                misses+=1
                cache[x]=1
                if len(cache)>data['capacity']: cache.popitem(last=False)
    return misses


ARITH=('add','sub','mul','lo','hi','gap')


def valid_term(x,depth=0):
    if isinstance(x,str): return x in FIELDS or (x.startswith('-') and x[1:] in FIELDS)
    return (depth<4 and type(x)==list and len(x)==3 and x[0] in ARITH
            and all(valid_term(a,depth+1) for a in x[1:]))


def score_term(x,s):
    if isinstance(x,str): return -s[x[1:]] if x.startswith('-') else s[x]
    op,a,b=x
    a,b=score_term(a,s),score_term(b,s)
    if op=='add': return a+b
    if op=='sub': return a-b
    if op=='mul': return a*b
    if op=='lo': return min(a,b)
    if op=='hi': return max(a,b)
    if op=='gap': return abs(a-b)
    raise ValueError('unrecognized operation')


def plan(data,policy):
    tasks=data['tasks']
    cap,window=data['capacity'],data['window']
    parents=[set() for _ in tasks]
    for a,b in data.get('deps',[]): parents[b].add(a)
    order,cache,done=[],[],set()
    reads=0
    for base in range(0,len(tasks),window):
        todo=list(range(base,min(base+window,len(tasks))))
        future=set(x for t in tasks[base+window:base+2*window] for x in t)
        while todo:
            best=None
            for j in todo:
                if not parents[j]<=done: continue
                after=cache.copy()
                hits=0
                for x in tasks[j]:
                    if x in after:
                        hits+=1
                        after.remove(x)
                    elif len(after)==cap: after.pop(0)
                    after.append(x)
                remaining=[k for k in todo if k!=j]
                pool=[x for k in remaining for x in tasks[k]]
                signals=dict(hits=hits,resident=sum(x in cache for x in tasks[j]),
                             repeat=sum(x in pool for x in tasks[j]),
                             join=int(bool(cache) and tasks[j][0]==cache[-1]),
                             kept=sum(x in after for x in pool),rare=sum(x not in pool for x in tasks[j]),
                             unlock=sum(parents[k]-done=={j} for k in remaining),
                             early=-j,recent=sum(cache.index(x)+1 for x in tasks[j] if x in cache),
                             next=sum(x in future for x in after))
                key=tuple(score_term(op,signals) for op in policy)
                if best is None or key>best[0]: best=key,j,after,len(tasks[j])-hits
            _,j,cache,extra=best
            order.append(j)
            reads+=extra
            todo.remove(j)
            done.add(j)
    if audit(data,order)!=reads: raise ValueError('read replay mismatch')
    return dict(order=order,reads=reads)


def decide(data,policy):
    validate(data)
    options={name:plan(data,p) for name,p in BASES.items()}
    options['generated']=plan(data,policy)
    costs={k:v['reads']+(data['fee'] if k=='generated' else 0) for k,v in options.items()}
    chosen=min(costs,key=costs.get)
    return dict(version=1,policy=policy,costs=costs,chosen=chosen,order=options[chosen]['order'],
                processed=len(data['tasks']),generated_order=options['generated']['order'],
                net=min(costs[k] for k in BASES)-costs['generated'])


def main():
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path)
    p.add_argument('--record',type=Path)
    p.add_argument('--replay',action='store_true')
    a=p.parse_args()
    if a.input.stat().st_size>16000000: raise ValueError('too large')
    payload=json.loads(a.input.read_text(encoding='utf-8-sig'))
    data=payload['case'] if a.replay else payload
    policy=payload['result']['policy'] if a.replay else FIXED
    if (not isinstance(policy,list) or not 1<=len(policy)<=6 or
        not all(valid_term(op) for op in policy)):
        raise ValueError('requires an exported policy or a replay record')
    result=decide(data,policy)
    if a.replay and result!=payload['result']: raise ValueError('record mismatch')
    if a.record:
        with a.record.open('x',encoding='utf8') as f: json.dump(dict(case=data,result=result),f)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__': main()
