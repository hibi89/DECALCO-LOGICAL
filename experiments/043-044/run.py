"""Python 3.11, stdlib only. Run from this folder with full Git history."""
import csv,io,posixpath,re,subprocess,zipfile
from collections import Counter
from statistics import mean,median
from time import perf_counter_ns
from random import Random

snap=zipfile.ZipFile(io.BytesIO(subprocess.check_output(
    ['git','archive','--format=zip','c1b4535','--','*.md'],cwd='../..')))
raw={k:snap.read(k) for k in sorted(snap.namelist()) if k.endswith('.md')}
link=re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
def parse(k):
    text=raw[k].decode('utf-8-sig')
    edges=[]
    for label,url in link.findall(text):
        url=url.split('#')[0]
        if not url: continue
        dst=posixpath.normpath(posixpath.join(posixpath.dirname(k),url))
        if url.endswith('/'): dst+='/README.md'
        if dst in raw and dst!=k:edges.append((k,label,dst))
    return text.splitlines()[0],edges
tasks=[e for k in raw for e in parse(k)[1]]
sources=sorted({s for s,q,d in tasks})
fold={s:i%5 for i,s in enumerate(sources)}
def grams(s,mask=False):
    s=re.sub(r'\d+',' ',s) if mask else s
    s=re.sub(r'[^가-힣a-z0-9]','',s.lower())
    return {s[i:i+2] for i in range(len(s)-1)}
def prepare(mask):
    tokens={k:grams(k+' '+link.sub('',raw[k].decode('utf-8-sig')),mask) for k in raw}
    scores={}
    for s,q,d in tasks:
        g=grams(q,mask)
        scores[s,q]={k:len(t&g)/max(1,len(g)) for k,t in tokens.items() if k!=s}
    return scores
def write(name,rows):
    with open(name+'.csv','w',newline='',encoding='utf8') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        wr.writeheader();wr.writerows(rows)
def ordered(items,seed):
    a=list(items)
    if seed:Random(seed).shuffle(a)
    return a
def top3(items):
    return [k for k,v in Counter(items).most_common(3)]
def search(groups,scores,method,seed):
    results=[]
    for i,(train,test) in enumerate(groups):
        hints=[]
        if method in ('three','only'): hints=top3(d for s,q,d in train)
        if method=='random':hints=Random(seed+1000+i).sample(sorted(raw),3)
        recent=[]
        for j,(s,q,d) in enumerate(test):
            bonus=set(recent)
            if j<3:bonus.update(hints)
            vals=scores[s,q]
            rank=sorted(vals,key=lambda k:-(vals[k]+.15*(k in bonus)))
            if method in ('history','three','random'):recent=([rank[0]]+recent)[:3]
            results.append((i,j,s,q,d,rank[0],rank.index(d)+1))
    return results
def metrics(res):
    return dict(hit=sum(r==1 for *_,r in res),late=sum(t[1]>=3 and t[-1]==1 for t in res),
                top5=sum(r<=5 for *_,r in res),mrr=round(mean(1/r for *_,r in res),5))
def schedule(jobs,method,cap,seed,execute=False):
    # Distinguish cache state from hints. Never skip a real read on a hint.
    hints=[]
    if method in ('three','only'):hints=top3(k for s,q,d in jobs for k in (s,d))
    if method=='random':hints=Random(seed+1044).sample(sorted(raw),3)
    queue=list(range(len(jobs)))
    if method=='src':queue.sort(key=lambda i:(jobs[i][0],jobs[i][2]))
    if method=='dst':queue.sort(key=lambda i:(jobs[i][2],jobs[i][0]))
    cache={};trace=[];reads=0;early=0
    while queue:
        t=len(trace)
        idx=0
        if method in ('history','random','three','only') and (method!='only' or t<3):
            active=set(cache) if method!='only' else set()
            if t<3:active.update(hints)
            idx=max(range(len(queue)),key=lambda i:
                    (jobs[queue[i]][0] in active)+(jobs[queue[i]][2] in active))
        no=queue.pop(idx)
        s,q,d=jobs[no]
        for k in (s,d):
            if k in cache:obj=cache.pop(k)
            else:
                reads+=1
                if t<3:early+=1
                obj=parse(k) if execute else None
                if len(cache)==cap:del cache[next(iter(cache))]
            cache[k]=obj
            if execute:
                assert obj[0].startswith('#')
                if k==s:assert (s,q,d) in obj[1]
        trace.append(no)
    assert sorted(trace)==list(range(len(jobs)))
    return dict(reads=reads,late=reads-early),trace

def main():
    print(len(raw),len(tasks),len(sources),len(set(tasks)))
    retrieval=[];scheduling=[];details=[];orders=[];timings=[]
    scores=[prepare(False),prepare(True)]
    sm=['plain','history','only','random','three']
    wm=['input','src','dst','history','only','random','three']
    for seed in [0,*range(43000,43030)]:
        groups=[([x for x in tasks if fold[x[0]]!=i],
                 ordered([x for x in tasks if fold[x[0]]==i],seed)) for i in range(5)]
        for mask,sc in enumerate(scores):
            for method in sm:
                res=search(groups,sc,method,seed)
                retrieval.append(dict(seed=seed,masked=mask,method=method,**metrics(res)))
                if not seed and not mask:
                    for i,j,s,q,d,k,r in res:
                        details.append(dict(method=method,fold=i,step=j+1,source=s,label=q,target=d,predicted=k,rank=r))
        jobs=ordered(tasks,seed)
        for cap in (2,4,8):
            for method in wm:
                out,order=schedule(jobs,method,cap,seed)
                scheduling.append(dict(seed=seed,capacity=cap,method=method,**out))
                if not seed and cap==4:
                    assert out==schedule(jobs,method,cap,seed,True)[0]
                    for n,id_ in enumerate(order):
                        orders.append(dict(method=method,step=n+1,task=id_+1,source=jobs[id_][0],target=jobs[id_][2]))
    for i in range(22):
        for kind,method in ordered([('search',x) for x in sm]+[('jobs',x) for x in wm],44000+i):
            start=perf_counter_ns()
            if kind=='search':
                search(base,scores[0],method,0)
            else:schedule(tasks,method,4,0,True)
            elapsed=(perf_counter_ns()-start)/1e6
            if i:timings.append(dict(round=i,kind=kind,method=method,ms=round(elapsed,5)))
    for name,rows in [('search',retrieval),('jobs',scheduling),('ranks',details),('orders',orders),('timing',timings)]:
        write(name,rows)
    for rs,methods,key,metric in [(retrieval,sm,'masked','hit'),(scheduling,wm,'capacity','reads')]:
        for value in sorted({r[key] for r in rs}):
            for m in methods:
                a=[r for r in rs if r[key]==value and r['method']==m]
                print(list(a[0].values())[1:],round(mean(r[metric] for r in a[1:]),2),
                      round(mean(r['late'] for r in a[1:]),2))
    for kind,ms in [('search',sm),('jobs',wm)]:
        print(kind,[(m,round(median(r['ms'] for r in timings if r['kind']==kind and r['method']==m),3)) for m in ms])
if __name__=='__main__':
    base=[([x for x in tasks if fold[x[0]]!=i],[x for x in tasks if fold[x[0]]==i]) for i in range(5)]
    main()
