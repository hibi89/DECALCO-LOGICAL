"""Exact per-stream grouping for the offline lab's untimed policies."""
import forge
from cache_audit import reference


def column(problem,programs):
    case,seq,base=problem[:3]
    if case['domain']!='cache': raise ValueError('cache required')
    c=case['capacity']
    values={}
    labels=[]
    flags=[]
    for i,x in enumerate(seq):
        observation=forge.signals(seq[max(0,i-4*c):i],x,c)
        key=tuple(observation[k] for k in forge.ATOMS)
        if key not in values:
            values[key]=len(flags)
            flags.append(observation)
        labels.append(values[key])
    scores={}
    out=[]
    for expr in programs:
        signature=tuple(forge.truth(expr,v) for v in flags)
        if signature not in scores:
            misses=0
            box=[]
            for x,label in zip(seq,labels):
                if x in box: box.remove(x)
                else:
                    misses+=1
                    if len(box)==c:
                        if not signature[label]: continue
                        box.pop(0)
                box.append(x)
            scores[signature]=base-misses-case['fee']
        out.append(scores[signature])
    return out,len(scores)


def score(methods,train,rechecks):
    programs=[expr for pool in methods.values() for expr in pool]
    problems=train+rechecks
    columns=[]
    count=0
    for problem in problems:
        scores,used=column(problem,programs)
        count+=used
        columns.append(scores)
    table=iter(zip(*columns))
    result={}
    for name,pool in methods.items():
        group=[]
        for expr in pool:
            values=next(table)
            group.append(dict(expr=expr,score=sum(values[:len(train)]),replay=list(values[len(train):])))
        result[name]=group
    return result,dict(required=len(programs)*len(problems),simulated=count)


def check_winner(winner,train,rechecks,trial,proof):
    def independent(case):
        a,c=case['items'],case['capacity']
        base=reference(a,c,None)[0]
        value=reference(a,c,winner['expr'])[0]
        return base-value-case['fee']
    if (sum(map(independent,train))!=winner['score'] or
            list(map(independent,rechecks))!=winner['replay']):
        raise ValueError('training mismatch')
    r=proof['result']
    a,c=trial['items'],trial['capacity']
    base,b_trace=reference(a,c,None)
    value,v_trace=reference(a,c,winner['expr'])
    saving=base-value-trial['fee']
    if (base,value,saving,v_trace if saving>0 else b_trace)!=(r['base'],r['trial'],r['saving'],r['trace']):
        raise ValueError('test trace mismatch')
