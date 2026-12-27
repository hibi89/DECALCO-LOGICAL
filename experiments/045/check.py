from sweep import *
from time import perf_counter_ns
from statistics import median
from random import Random
def direct(jobs,k,hint,override=None):
    freq=Counter(k for s,q,d in jobs for k in (s,d))
    marks=set(sorted(freq,key=freq.get,reverse=True)[:3]) if hint else set()
    saved=[];queue=list(range(N));order=[];reads=0
    while queue:
        t=len(order)
        active=set(saved)|(marks if t<3 else set())
        options=queue[:k]
        j=max(options,key=lambda i:sum(x in active for x in jobs[i][::2]))
        if override and t+1==override[0]:
            j=override[1]-1
            assert j in options
        queue.remove(j);order.append(j)
        for x in jobs[j][::2]:
            if x in saved:saved.remove(x)
            else:reads+=1
            saved.append(x)
            saved=saved[-4:]
        if t==2:early=reads
    return reads,reads-early,order

def check():
    for seed in (0,46000,47000,47399):
        jobs=ordered(tasks,seed)
        for k in (range(1,N+1) if not seed else [1,2,8,9,22,49,50,66,110,128,129,130,131,N]):
            for h in (False,True):
                assert choose(jobs,k,h)==direct(jobs,k,h)
    print('direct verified',flush=True)
    for k,t,j in [(131,23,8),(129,25,10)]:
        a=direct(tasks,k,True,(t,j))
        print('override',k,t,j,a[0],a==direct(tasks,k-1,True),flush=True)
    traces=[]
    for k in [22,128,129,130,131]:
        for h in (False,True):
            reads,late,order=choose(tasks,k,h)
            cache={};cost=0
            for t,i in enumerate(order,1):
                for x in tasks[i][::2]:
                    if x in cache:del cache[x]
                    else:cost+=1
                    cache[x]=1
                    if len(cache)>4:del cache[next(iter(cache))]
                traces.append(dict(K=k,three=int(h),step=t,task=i+1,cumulative=cost))
            assert cost==reads
    write('trace',traces)
def bench():
    times=[]
    for t in range(32):
        for k in ordered([1,9,22,130,131,N],48100+t):
            r={}
            for h in ordered([False,True],49000+N*t+k):
                begin=perf_counter_ns()
                choose(tasks,k,h,True)
                r[h]=(perf_counter_ns()-begin)/1e6
            if t:times.append(dict(K=k,trial=t,history=r[False],three=r[True]))
    write('time',times)
    for k in [1,9,22,130,131,N]:
        group=[x for x in times if x['K']==k]
        print(k,*(round(median(x[m] for x in group),3) for m in ['history','three']),
              sum(x['three']<x['history'] for x in group))
if __name__=='__main__':
    check()
    bench()
