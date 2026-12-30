"""Q21. Turn the first different full-cache admission into a one-read witness."""
import json
import random
import forge
import reduction as r
from cache_audit import reference


def first(seq,c,p,q):
    box=[]
    for i,x in enumerate(seq[:-1]):
        if x in box: box.remove(x)
        elif len(box)==c:
            f=forge.signals(seq[max(0,i-4*c):i],x,c)
            left,right=forge.truth(p,f),forge.truth(q,f)
            if left!=right:
                a=seq[:i+1]+[x]
                old=reference(a,c,p)
                new=reference(a,c,q)
                if (old[0]-new[0]!=int(right)-int(left) or
                    old[1][:min(old[0],new[0])]!=new[1][:min(old[0],new[0])] or
                    max(old[1][-1],new[1][-1])!=len(a)-1):
                    raise ValueError('witness mismatch')
                return dict(items=a,capacity=c,index=i,admit=[left,right],reads=[old[0],new[0]])
            if not left: continue
            box.pop(0)
        box.append(x)
    return None


def probes(seed,cap=None):
    rng=random.Random(seed)
    for i in range(32):
        c=cap or 3+i%3
        yield c,[rng.randrange(2*c) for _ in range(4*c+2)]


def probe(p,q,seed,cap=None):
    result=dict(count=0,path=0,repeat=0,example=None)
    for c,a in probes(seed,cap):
        before,after=r.play(a,c,p),r.play(a,c,q)
        result['count']+=int(before[0]!=after[0])
        result['path']+=int(before[1]!=after[1])
        found=first(a,c,p,q)
        if found:
            result['repeat']+=1
            if not result['example']: result['example']=found
        elif before[1]!=after[1]: raise ValueError('missed divergence')
    return result


def create(p,train,seed,cap=None):
    mask=0
    for case in train: mask|=r.decisions(case,p)
    safe=r.reduce_rule(p)
    task=dict(original=p,safe=safe,mask=str(mask),seed=seed,cap=cap,steps=[])
    task['guess']=next_rule(task)
    return task


def next_rule(task):
    mask=int(task['mask'])
    target=r.bits(task['safe'])
    for bits,alt in r.library().items():
        if r.size(alt)>=r.size(task['safe']): break
        if bits!=target and not (bits^target)&mask: return alt
    return None


def incorporate(task,tests):
    # A witness from the prior experiment must constrain the same original/guess pair.
    if task.get('steps') or not task.get('guess'): return
    mask=int(task['mask'])
    inherited=[]
    for key in ('chain','random'):
        e=tests[key]['first']
        if not e: continue
        a,c=e['items'],e['capacity']
        p,q=task['original'],task['guess']
        if task.get('cap') and task['cap']!=c: raise ValueError('capacity mismatch')
        values=[reference(a,c,rule)[0] for rule in (p,q)]
        if values[0]==values[1] or values!=[e['original'],e['alternative']]:
            raise ValueError('stale witness')
        mask|=r.decisions(dict(domain='cache',items=a,capacity=c),p)
        inherited.append(e)
    if inherited:
        task['inherited']=dict(guess=task['guess'],examples=inherited)
        task['mask']=str(mask)
        task['guess']=next_rule(task)
        if task['guess']==task['inherited']['guess']: raise ValueError('repeated hypothesis')
        if not task['guess']: task['stop']='exhausted'


def advance(task):
    if task.get('stop') or not task['guess']: raise ValueError('no pending experiment')
    p,q=task['original'],task['guess']
    seed=task['seed']+len(task['steps'])
    test=probe(p,q,seed,task['cap'])
    task['steps'].append(dict(guess=q,seed=seed,**test))
    example=test['example']
    if not example:
        task['stop']='unresolved'
    else:
        mask=int(task['mask'])
        extra=r.decisions(dict(domain='cache',items=example['items'],capacity=example['capacity']),p)
        if not (r.bits(p)^r.bits(q))&extra or extra|mask==mask:
            raise ValueError('no new information')
        task['mask']=str(mask|extra)
        task['guess']=next_rule(task)
        if not task['guess']: task['stop']='exhausted'
        elif len(task['steps'])>=4: task['stop']='limit'
    return task


def tick(state):
    import allocator
    book=state.setdefault('witness',dict(started=0,checked=0,found=0,busy=0,history=[]))
    task=book.pop('pending',None)
    if task:
        last=state['reduction'].get('last')
        if last and task.get('source')==last['question']['source'] and not task['steps']:
            if task['guess']!=last['question']['guess']: raise ValueError('wrong hypothesis')
            incorporate(task,last['tests'])
            if task.get('inherited'): book['received']=book.get('received',0)+1
        if not task.get('stop'):
            advance(task)
            book['checked']+=1
            book['found']+=int(bool(task['steps'][-1]['example']))
            book['last']=task['steps'][-1]
        if task.get('stop'):
            book['history']=(book['history']+[task])[-6:]
            task=None
    row=state['reduction']['history'][-1]
    if row['guess']:
        if task: book['busy']+=1
        else:
            source=state['allocator']['history'][-1]['question']
            task=create(row['original'],allocator.cases(source,1),96000000+10*book['started'])
            task['source']=row['source']
            if task['guess']!=row['guess']: raise ValueError('wrong source')
            book['started']+=1
    if task: book['pending']=task


def summary(book):
    lines=['## Q21 · 처음 갈린 문서를 한 번 더 읽기','',
           f"가설 검사 {book['checked']}개 · 반례 발견 {book['found']}개 · Q20 반례 인계 {book.get('received',0)}회 · 앞선 검사 중 건너뛴 새 출발점 {book['busy']}개"]
    if book.get('pending'):
        task=book['pending']
        lines.append(f"다음 시험 {len(task['steps'])+1}/4 · `{json.dumps(task['guess'])}`")
    if book['history']:
        text=dict(exhausted='후보군 소진',unresolved='반례 미발견',limit='검사 한도 도달')
        lines.append('최근 종료 · '+text[book['history'][-1]['stop']])
    return lines+['[검사 방식과 한계](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/086)','']


def release(book,dest):
    if book['history'] or book.get('pending'):
        (dest/'witness.json').write_text(json.dumps(dict(last=book['history'][-1:] or [],
                                           pending=book.get('pending'))),encoding='utf8')
