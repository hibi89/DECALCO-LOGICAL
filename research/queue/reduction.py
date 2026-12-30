"""Q20. Separate provable policy rewrites from example-only simplifications."""
from functools import lru_cache
from itertools import product
import json
import random
import forge
from cache_audit import reference


def allowed(f):
    return (not f['pair'] or f['near']) and (not f['near'] or f['recent']) and (
        not f['repeat'] or f['recent']) and (not f['burst'] or f['repeat'] and f['hot']) and (
        not f['hot'] or f['recent'] or f['return']) and not (
        f['recent'] and f['return'] or f['crowd'] and f['dense'])


ROWS=[dict(zip(forge.ATOMS,v)) for v in product((False,True),repeat=10)
      if allowed(dict(zip(forge.ATOMS,v)))]
IDS={tuple(f[k] for k in forge.ATOMS):i for i,f in enumerate(ROWS)}
FULL=(1<<len(ROWS))-1
ATOM={k:sum(1<<i for i,f in enumerate(ROWS) if f[k]) for k in forge.ATOMS}


def size(p):
    return 0 if isinstance(p,str) else 1+size(p[1])+size(p[2])


def combine(op,a,b):
    if op=='and': return a&b
    if op=='or': return a|b
    if op=='xor': return a^b
    if op=='unless': return a&~b
    raise ValueError(op)


def bits(p):
    if isinstance(p,str): return ATOM[p]
    return combine(p[0],bits(p[1]),bits(p[2]))


@lru_cache(maxsize=1)
def library():
    # Each truth table has one representative of at most two operators.
    groups=[{v:k for k,v in ATOM.items()}]
    known=dict(groups[0])
    for n in (1,2):
        level={}
        for i in range(n):
            for x,a in groups[i].items():
                for y,b in groups[n-1-i].items():
                    for op in forge.OPS:
                        k=combine(op,x,y)
                        if k not in known and k not in level: level[k]=[op,a,b]
        groups.append(level)
        known.update(level)
    return known


def reduce_rule(p):
    if not forge.valid(p): raise ValueError('unsupported rule')
    if isinstance(p,str): return p
    left,right=map(reduce_rule,p[1:])
    candidate=[p[0],left,right]
    target=bits(p)
    for alt in (left,right,library().get(target)):
        if alt is not None and size(alt)<size(candidate) and bits(alt)==target: candidate=alt
    if not forge.valid(candidate) or bits(candidate)!=target: raise ValueError('rewrite mismatch')
    return candidate


def decisions(case,rule):
    if case['domain']!='cache': raise ValueError('cache only')
    a,c=case['items'],case['capacity']
    resident=[]
    mask=0
    for i,x in enumerate(a):
        if x in resident: resident.remove(x)
        elif len(resident)==c:
            flags=forge.signals(a[max(0,i-4*c):i],x,c)
            idx=IDS[tuple(flags[k] for k in forge.ATOMS)]
            mask|=1<<idx
            if not forge.truth(rule,flags): continue
            resident.pop(0)
        resident.append(x)
    return mask


def propose(p,train):
    safe=reduce_rule(p)
    target=bits(safe)
    seen=0
    for case in train: seen|=decisions(case,safe)
    guess=None
    for v,other in library().items():
        if size(other)>=size(safe): break
        if (v^target)&seen==0 and v!=target:
            guess=other
            break
    return dict(original=p,safe=safe,guess=guess,observed=seen.bit_count(),
                removed=size(p)-size(safe))


def play(a,c,p):
    return forge.execute(dict(domain='cache',capacity=c),a,p)


def shrink(a,c,p,q):
    a=list(a)
    for i in reversed(range(len(a))):
        b=a[:i]+a[i+1:]
        if play(b,c,p)[0]!=play(b,c,q)[0]: a=b
    before,after=[play(a,c,expr) for expr in (p,q)]
    if before[0]==after[0] or before!=reference(a,c,p) or after!=reference(a,c,q):
        raise ValueError('counterexample mismatch')
    return dict(items=a,capacity=c,original=before[0],alternative=after[0])


def pairs(seed,cap=None):
    shape=random.Random(seed)
    uniform=random.Random(seed+1000000)
    for i in range(32):
        c=cap if cap is not None else 3+i%3
        old=list(range(c))
        extra=[c]*(1+i//3%4)
        revisit=old[:]
        if i>=12: shape.shuffle(revisit)
        if i>=24: revisit=revisit[:shape.randrange(1,c+1)]
        chain=old+extra+revisit+[c,c]
        yield c,chain,[uniform.randrange(c+1) for _ in chain]


def challenge(p,q,seed,cap=None):
    if bits(p)==bits(q): raise ValueError('no distinguishing input')
    out={k:dict(count=0,first=None) for k in ('chain','random')}
    for i,(c,chain,uniform) in enumerate(pairs(seed,cap)):
        for name,seq in [('chain',chain),('random',uniform)]:
            if play(seq,c,p)[0]==play(seq,c,q)[0]: continue
            out[name]['count']+=1
            if out[name]['first'] is None:
                out[name]['first']=dict(index=i,**shrink(seq,c,p,q))
    return out


def tick(state):
    import allocator
    book=state.setdefault('reduction',dict(total=0,reduced=0,guesses=0,checked=0,chain=0,random=0,history=[]))
    pending=book.pop('pending',None)
    if pending:
        tests=challenge(pending['original'],pending['guess'],pending['seed'])
        book['last']=dict(question=pending,tests=tests)
        book['checked']+=1
        for key in tests: book[key]+=int(tests[key]['count']>0)
    source=state['allocator']['history'][-1]
    q=source['question']
    p=source['arms'][q['learn']]['program']
    row=propose(p,allocator.cases(q,1))
    row.update(seed=95000000+book['total'],source=q['seed'])
    book['total']+=1
    book['reduced']+=int(row['removed']>0)
    if row['guess'] is not None:
        book['guesses']+=1
        book['pending']=row
    book['history']=(book['history']+[row])[-8:]


def summary(book):
    row=book['history'][-1]
    lines=['## Q20 · 동등식과 검증할 가설','',
           f"규칙 {book['total']}개 중 동등하게 단축 {book['reduced']}개 · 추가 가설 {book['guesses']}개",
           f"이번 연산 수 {size(row['original'])} → {size(row['safe'])} · 확인된 식 `{json.dumps(row['safe'])}`",
           f"검증 {book['checked']}개 중 반례 발견 · 반복 {book['chain']}개 / 무작위 {book['random']}개"]
    if book.get('pending'):
        lines.append(f"다음 질문 · `{json.dumps(row['guess'])}`로 더 줄이면 언제 읽기 수가 달라질까?")
    return lines+['[실험 기준과 재생](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/085)','']


def release(book,dest):
    payload=dict(current=book['history'][-1],last=book.get('last'))
    (dest/'reduction.json').write_text(json.dumps(payload),encoding='utf8')
