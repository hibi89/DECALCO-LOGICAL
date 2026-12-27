import re
from collections import Counter
from time import perf_counter_ns
from statistics import median,mean
from run import tasks,fold,raw,parse,ordered,schedule,prepare,metrics,write

def lookup(groups,sc,n):
    results=[]
    for i,(train,test) in enumerate(groups):
        hints=[x for x,v in Counter(d for s,q,d in train).most_common(n)] if n>0 else []
        recent=[]
        for j,(s,q,d) in enumerate(test):
            b=set(recent)
            if j<3:b.update(hints)
            v=sc[s,q]
            match=re.search(r'(?i)\bDL-(\d{3})\b',q)
            num=re.search(r'(?<!\d)(\d{3})(?!\d)',q)
            exact=('discoveries/DL-'+match[1]+'.md' if match else
                   'experiments/'+num[1]+'/README.md' if num else '')
            rank=sorted(v,key=lambda k:(k!=exact,-(v[k]+.15*(k in b))))
            if n>=0:recent=([rank[0]]+recent)[:3]
            results.append((i,j,s,q,d,rank[0],rank.index(d)+1))
    return results

def fast(jobs,n,cap=4):
    cache={};queue=(1<<len(jobs))-1
    masks={};out=[];reads=0
    if n>=0:
        for i,(s,q,d) in enumerate(jobs):
            for k in (s,d):masks[k]=masks.get(k,0)|(1<<i)
    hints=[x for x,v in Counter(k for s,q,d in jobs for k in (s,d)).most_common(n)] if n>0 else []
    while queue:
        if n<0:best=queue
        else:
            once=twice=0
            active=set(cache)
            if len(out)<3:active.update(hints)
            for k in active:
                twice|=once&masks[k]
                once|=masks[k]
            best=(twice&queue) or (once&queue) or queue
        bit=best&-best
        i=bit.bit_length()-1
        queue^=bit
        out.append(i)
        s,q,d=jobs[i]
        for k in (s,d):
            if k in cache:obj=cache.pop(k)
            else:
                reads+=1
                obj=parse(k)
                if len(cache)==cap:del cache[next(iter(cache))]
            cache[k]=obj
            assert obj[0].startswith('#')
            if k==s:assert (s,q,d) in obj[1]
    assert sorted(out)==list(range(len(jobs)))
    return reads,out

def main():
    sc=prepare(False)
    data=[]
    for seed in [0,*range(45000,45030)]:
        groups=[([x for x in tasks if fold[x[0]]!=i],
                 ordered([x for x in tasks if fold[x[0]]==i],seed)) for i in range(5)]
        jobs=ordered(tasks,seed)
        for n in range(-1,6):
            reads,order=fast(jobs,n)
            if n in (-1,0,3):
                orig,trace=schedule(jobs,{-1:'input',0:'history',3:'three'}[n],4,seed)
                assert order==trace and reads==orig['reads']
            data.append(dict(seed=seed,n=n,**metrics(lookup(groups,sc,n)),reads=reads))
    write('followup',data)
    for n in range(-1,6):
        arr=[r for r in data if r['n']==n]
        print(n,arr[0],*[round(mean(r[k] for r in arr[1:]),3) for k in ['hit','late','top5','mrr','reads']])
    times=[]
    for t in range(32):
        for n in ordered([-1,0,3],46000+t):
            for mode in ['search','jobs']:
                begin=perf_counter_ns()
                if mode=='search':lookup(natural,sc,n)
                else:fast(tasks,n)
                elapsed=(perf_counter_ns()-begin)/1e6
                if t:times.append(dict(round=t,mode=mode,n=n,ms=round(elapsed,5)))
    write('fast_time',times)
    for mode in ('search','jobs'):
        for n in [-1,0,3]:
            print(mode,n,median(r['ms'] for r in times if r['mode']==mode and r['n']==n))
if __name__=='__main__':
    natural=[([x for x in tasks if fold[x[0]]!=i],[x for x in tasks if fold[x[0]]==i]) for i in range(5)]
    main()
