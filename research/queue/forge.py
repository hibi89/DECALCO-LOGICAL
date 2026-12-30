"""Decalco Forge 1. Standalone policy synthesis, cross-domain testing and replay."""
import argparse
import json
import random
from pathlib import Path

VERSION = 2
FIXED = None  # replaced on export
ATOMS = ('recent','repeat','dense','near','pair','hot','quiet','return','burst','crowd')
OPS = ('and','or','xor','unless')
DOMAINS = ('cache','order','grid')


def truth(expr, flags):
    if isinstance(expr,str):
        return flags[expr]
    op,left,right = expr
    a,b = truth(left,flags),truth(right,flags)
    if op=='and': return a and b
    if op=='or': return a or b
    if op=='xor': return a!=b
    if op=='unless': return a and not b
    raise ValueError(op)


def valid(expr,depth=0):
    if isinstance(expr,str): return expr in ATOMS
    return (depth<4 and type(expr)==list and len(expr)==3 and expr[0] in OPS
            and all(valid(x,depth+1) for x in expr[1:]))


def signals(history,x,c):
    last = history[-2*c:]
    return dict(recent=x in last,repeat=last.count(x)>=2,
                dense=len(set(last))<=c,near=x in last[-max(1,c//2):],
                pair=bool(last and last[-1]==x),hot=history.count(x)>=3,
                quiet=len(set(last[-c:]))<c,
                **{'return':x in history and x not in last},
                burst=last.count(x)>=3,crowd=len(set(last))>c+1)


def branch(rng,depth):
    if depth==0 or rng.random()<.28:
        return rng.choice(ATOMS)
    return [rng.choice(OPS),branch(rng,depth-1),branch(rng,depth-1)]


def subtree(rng,node):
    while type(node)==list and rng.random()<.7:
        node = rng.choice(node[1:])
    return node


def probe_set():
    rng = random.Random(1042)
    flags = set()
    for c in (2,3,4,6,8):
        for _ in range(800):
            size = rng.randrange(1,4*c+1)
            width = rng.randrange(1,4*c)
            values = signals([rng.randrange(width) for _ in range(size)],0,c)
            flags.add(tuple(values[k] for k in ATOMS))
    return [dict(zip(ATOMS,values)) for values in sorted(flags)]


PROBES = probe_set() if FIXED is None else []


def signature(expr):
    return tuple(truth(expr,row) for row in PROBES)


def generate(seed,parents,method,count):
    rng = random.Random(seed)
    result = []
    seen = {signature(x) for x in parents}
    for _ in range(2000):
        if len(result)==count: return result
        if method=='random':
            expr = branch(rng,3)
        else:
            a = subtree(rng,rng.choice(parents))
            b = branch(rng,2) if method=='mutate' else subtree(rng,rng.choice(parents))
            if rng.randrange(2): a,b=b,a
            expr = [rng.choice(OPS),a,b]
        if not valid(expr): continue
        key = signature(expr)
        if key not in seen and any(key) and not all(key):
            seen.add(key)
            result.append(expr)
    raise ValueError('not enough distinct rules')


def grid(w,h,omit=0):
    # Same orientation and marks as prototypes/loop/index.html.
    east = w>h
    m,span = sorted([w,h])
    def point(x,y):
        return (y,(-x)%h) if east else (x,y)
    marks = [point(m-1,0),point(m-1,span-1),point(m-2,span-1)]
    marks = [p for i,p in enumerate(marks,1) if i!=omit]
    def walk(pins):
        cells,seen,route = {},set(),[]
        x=y=0
        d = int(east)
        for step in range(64*w*h):
            if step==span:
                cells.update({p:2 for p in pins})
            p = x,y
            seen.add(p)
            route.append(x+w*y)
            if len(seen)==w*h:
                return route
            value = cells.get(p,0)
            cells[p] = (value+1)%4
            d = (d+(0,1,-1,0)[value])%4
            x = (x+(0,1,0,-1)[d])%w
            y = (y+(1,0,-1,0)[d])%h
        raise ValueError('incomplete grid')
    return walk([]),walk(marks),len(marks)


def requests(case):
    if case['domain']=='grid':
        return grid(case['w'],case['h'],case.get('omit',0))
    return case['items'],case['items'],0


def validate(case):
    if not isinstance(case,dict) or case.get('domain') not in DOMAINS:
        raise ValueError('domain')
    for key,low,high in [('capacity',1,32),('fee',0,1000000)]:
        if type(case.get(key))!=int or not low<=case[key]<=high:
            raise ValueError(key)
    if case['domain']=='grid':
        for key,low,high in [('w',5,81),('h',5,81),('omit',0,3)]:
            v = case.get(key,0)
            if type(v)!=int or not low<=v<=high: raise ValueError(key)
        return
    items = case.get('items')
    if not isinstance(items,list) or not 1<=len(items)<=20000:
        raise ValueError('items')
    if any(type(x) not in (str,int) or len(str(x))>64 for x in items):
        raise ValueError('item')
    if case['domain']=='order':
        deps = case.get('deps',[])
        if not isinstance(deps,list) or len(deps)>100000: raise ValueError('deps')
        for edge in deps:
            if (not isinstance(edge,list) or len(edge)!=2 or
                any(type(v)!=int for v in edge) or not 0<=edge[0]<edge[1]<len(items)):
                raise ValueError('deps require an initially legal order')


def schedule(items,case,expr):
    # Each fixed window contains at most capacity tasks. A move never crosses a window.
    c = case['capacity']
    deps = {}
    for a,b in case.get('deps',[]): deps.setdefault(b,set()).add(a)
    done,history,order = set(),[],[]
    for i in range(0,len(items),c):
        todo = list(range(i,min(i+c,len(items))))
        while todo:
            j = todo[0]
            if expr is not None:
                for k in todo:
                    if k in deps and not deps[k].issubset(done): continue
                    if truth(expr,signals(history,items[k],c)):
                        j=k
                        break
            todo.remove(j)
            done.add(j)
            order.append(j)
            history = (history+[items[j]])[-4*c:]
    pos = {task:i for i,task in enumerate(order)}
    if len(pos)!=len(items) or any(pos[a]>=pos[b] for a,b in case.get('deps',[])):
        raise ValueError('illegal order')
    return order


def execute(case,seq,expr):
    c = case['capacity']
    if case['domain']=='order':
        order = schedule(seq,case,expr)
        cost = 1+sum(seq[a]!=seq[b] for a,b in zip(order,order[1:]))
        return cost,order
    cache,history,miss = [],[],[]
    for i,x in enumerate(seq):
        if x in cache:
            cache.remove(x)
        else:
            miss.append(i)
            if len(cache)==c:
                if expr is not None and not truth(expr,signals(history,x,c)):
                    history = (history+[x])[-4*c:]
                    continue
                cache.pop(0)
        cache.append(x)
        history = (history+[x])[-4*c:]
    return len(miss),miss


def prepare(case):
    validate(case)
    a,b,writes = requests(case)
    value,path = execute(case,a,None)
    return case,b,value,path,writes,a,execute(case,b,None) if writes else (value,path)


def compare(problem,expr,detail=False):
    case,seq,base,old,writes,blank,pinned = problem
    trial,new = execute(case,seq,expr)
    cost = trial+writes+case['fee']
    if writes:
        # Isolate the rule's effect from the change of route.
        if pinned[0]+writes < base:
            base,old = pinned[0]+writes,pinned[1]
        else:
            seq = blank
            trial,new = execute(case,blank,expr)
            cost = trial+case['fee']
    if not detail: return base-cost
    diff = next((i for i,(a,b) in enumerate(zip(old,new)) if a!=b),None)
    if diff is None and len(old)!=len(new): diff=min(len(old),len(new))
    result = dict(base=base,trial=trial,marks=writes,fee=case['fee'],saving=base-cost,
                  chosen='rule' if cost<base else 'baseline',final=min(base,cost),
                  first_trace_difference=diff,trace=new if cost<base else old,
                  processed=len(seq))
    if case['domain']=='grid':
        result.update(route='blank' if seq is blank else '87',
                      marks=0 if seq is blank else writes,
                      blank_rule=execute(case,blank,expr)[0]+case['fee'],
                      blank_lru=problem[2],pinned_lru=pinned[0]+writes,
                      pinned_rule=execute(case,problem[1],expr)[0]+writes+case['fee'],
                      visits=[len(blank),len(problem[1])])
    return result


def shrink(case,expr):
    if case['domain']=='grid' or case.get('deps') or len(case['items'])>256:
        return case
    current = case['items'][:]
    size = max(1,len(current)//2)
    while size:
        i=0
        while i<len(current):
            test=current[:i]+current[i+size:]
            if test and compare(prepare(dict(case,items=test)),expr)<0:
                current=test
            else:
                i+=size
        size//=2
    return dict(case,items=current)


def intervention(seq,capacity,expr,budget=200000):
    """Admit one bypassed request. Future signals use the unchanged request history."""
    cache=[]
    skipped=[]
    misses=[]
    admissions=[]
    for i,x in enumerate(seq):
        hit=x in cache
        admit=truth(expr,signals(seq[max(0,i-4*capacity):i],x,capacity))
        admissions.append(admit)
        if hit: cache.remove(x)
        else:
            misses.append(i)
            if len(cache)==capacity:
                if not admit:
                    skipped.append(i)
                    continue
                cache.pop(0)
        cache.append(x)
    missed=set(misses)
    best=None
    checked=0
    # Bound the total number of simulated requests for long sequences.
    count=min(len(skipped),max(1,budget//len(seq)))
    for j in range(count):
        index=skipped[j*(len(skipped)-1)//max(1,count-1)]
        cache=[]
        first=None
        reads=0
        for i,x in enumerate(seq):
            hit=x in cache
            if (not hit)!=(i in missed) and first is None: first=i
            if hit: cache.remove(x)
            else:
                reads+=1
                if len(cache)==capacity:
                    if i!=index and not admissions[i]: continue
                    cache.pop(0)
            cache.append(x)
        checked+=1
        gain=len(misses)-reads
        if best is None or gain>best['gain']:
            best=dict(index=index,first_effect=first,gain=gain,reads=reads)
    return dict(checked=checked,available=len(skipped),best=best,reads=len(misses))


def loss_case(case,expr,result):
    # A fixed setup fee alone survives every deletion, even when all decisions are correct.
    if result['saving']+case['fee']>=0: return case
    return shrink(dict(case,fee=0),expr)


def evidence(case,expr):
    problem=prepare(case)
    result=compare(problem,expr,True)
    proof=dict(version=VERSION,program=expr,case=case,result=result)
    if result['saving']>=0: return proof
    gross=result['saving']+case['fee']
    proof['counterexample']=loss_case(case,expr,result)
    detail=dict(gross=gross,fee=case['fee'],reason='fee' if gross>=0 else 'rule')
    if gross<0 and case['domain'] in ('grid','cache'):
        seq=problem[5] if result.get('route')=='blank' else problem[1]
        test=intervention(seq,case['capacity'],expr)
        if test['reads']!=result['trial']: raise ValueError('intervention replay mismatch')
        detail['admit_once']=test
    proof['diagnosis']=detail
    return proof


def export(expr,path):
    if not valid(expr): raise ValueError('invalid program')
    source = Path(__file__).read_text(encoding='utf8')
    marker = 'FIXED = None  # replaced on export'
    if FIXED is not None: raise ValueError('already fixed')
    path.write_text(source.replace(marker,'FIXED = '+repr(expr),1),encoding='utf8')


def replay(payload):
    if isinstance(payload,dict) and payload.get('v')==1 and payload.get('mode')=='lab':
        if FIXED is not None: raise ValueError('old lab records require forge.py')
        return legacy_lab(payload)
    if payload.get('version') not in (1,VERSION) or not valid(payload['program']):
        raise ValueError('version or program')
    if FIXED is not None and payload['program']!=FIXED:
        raise ValueError('different tool')
    if payload['version']==VERSION:
        expected=evidence(payload['case'],payload['program'])
        if expected!=payload: raise ValueError('record or diagnosis mismatch')
        return expected['result']
    result = compare(prepare(payload['case']),payload['program'],True)
    if result!=payload['result']:
        raise ValueError('replay mismatch')
    if result['saving']<0 and shrink(payload['case'],payload['program'])!=payload.get('counterexample'):
        raise ValueError('counterexample mismatch')
    return result


def legacy_lab(data):
    """Independently replay prototypes/loop/lab.html lab v1, including selection."""
    seq,c,fee,seed = (data[k] for k in ('a','c','fee','seed'))
    validate(dict(domain='cache',items=seq,capacity=c,fee=fee))
    if len(seq)<6 or type(seed)!=int or not 0<=seed<=99999999:
        raise ValueError('legacy inputs')
    def count(xs,r):
        cache=[]
        n=0
        for i,x in enumerate(xs):
            if x in cache:
                cache.remove(x)
            else:
                n+=1
                if len(cache)==c:
                    if r and not (r['p'] and n%r['p']==0) and xs[max(0,i-r['w']):i].count(x)<r['k']:
                        continue
                    cache.pop(0)
            cache.append(x)
        return n
    cut = len(seq)*2//3
    train,test = seq[:cut],seq[cut:]
    choices=[dict(w=w,k=k,p=p) for w in (4,8,16,32,64) for k in (1,2,3) for p in (0,5,11,23)]
    pool=[]
    for _ in range(16):
        seed=(1664525*seed+1013904223)%(2**32)
        rule=choices.pop(seed*len(choices)//(2**32))
        pool.append(dict(rule,n=count(train,rule)))
    pool.sort(key=lambda x:x['n'])
    rule={key:pool[0][key] for key in ('w','k','p')}
    trainbase=count(train,None)
    base,trial=count(test,None),count(test,rule)
    counter=['D'+str(i) for i in range(c)]+['NEW','NEW']
    def loses(xs): return count(xs,rule)>count(xs,None)
    if not loses(counter): counter.insert(c,'EXTRA')
    if not loses(counter): counter=[]
    for i in reversed(range(len(counter))):
        shorter=counter[:i]+counter[i+1:]
        if loses(shorter): counter=shorter
    selected='candidate' if pool[0]['n']<trainbase and trial+fee<base else 'LRU'
    calculated=dict(pool=pool,r=rule,base=trainbase,baseline=base,trial=trial,
                    counter=counter,selected=selected)
    if any(data.get(k)!=v for k,v in calculated.items()): raise ValueError('legacy mismatch')
    return calculated


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input',type=Path)
    cli.add_argument('--record',type=Path)
    cli.add_argument('--export',type=Path)
    cli.add_argument('--replay',action='store_true')
    cli.add_argument('--seed',type=int,default=87)
    args = cli.parse_args()
    payload = json.loads(args.input.read_text(encoding='utf-8-sig'))
    if args.replay:
        print(json.dumps(replay(payload)))
        return
    expr = FIXED
    if expr is None:
        train = [prepare(c) for c in payload['train']]
        case = payload['test']
        if not train: raise ValueError('empty training')
        pool = generate(args.seed,['recent','repeat','dense','near'],'random',24)
        expr = max(pool,key=lambda e:(sum(compare(p,e) for p in train),-len(str(e))))
    else:
        case = payload
    record=evidence(case,expr)
    result=record['result']
    if args.record:
        args.record.write_text(json.dumps(record,ensure_ascii=False),encoding='utf8')
    if args.export:
        if result['chosen']!='rule': raise ValueError('holdout failed; no export')
        export(expr,args.export)
    print(json.dumps(dict(program=expr,result=result,diagnosis=record.get('diagnosis')),ensure_ascii=False))


if __name__=='__main__':
    main()
