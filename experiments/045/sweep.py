import sys,csv
from pathlib import Path
from statistics import mean,stdev
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'043-044'))
from run import tasks,ordered,parse,write
N=len(tasks)
assert N==155
def choose(jobs,k,hint,execute=False):
    masks={}
    for i,(a,_,b) in enumerate(jobs):
        masks[a]=masks.get(a,0)|(1<<i)
        masks[b]=masks.get(b,0)|(1<<i)
    cues=[x for x,_ in Counter(x for a,q,b in jobs for x in (a,b)).most_common(3)] if hint else []
    cache={};reads=0;order=[]
    window=(1<<k)-1
    for t in range(N):
        once=twice=0
        active=cache if t>=3 else set(cache).union(cues)
        for x in active:
            twice|=once&masks[x]
            once|=masks[x]
        best=(twice&window) or (once&window) or window
        bit=best&-best
        i=bit.bit_length()-1
        window^=bit
        if t+k<N:window|=1<<(t+k)
        order.append(i)
        a,q,b=jobs[i]
        for x in (a,b):
            if x in cache:val=cache.pop(x)
            else:
                reads+=1
                val=parse(x) if execute else None
                if len(cache)==4:del cache[next(iter(cache))]
            cache[x]=val
            if execute:
                assert val[0].startswith('#')
                if x==a:assert (a,q,b) in val[1]
        if t==2:early=reads
    assert not window and len(set(order))==N
    return reads,reads-early,order

def run():
    stats={'explore':[],'confirm':[]}
    orig=[]
    with open('pairs.csv','w',newline='') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow('seed K history three delta late_delta'.split())
        for seed in [0,*range(46000,46100),*range(47000,47400)]:
            if seed%100==0:print(seed,flush=True)
            jobs=ordered(tasks,seed)
            batch=[]
            for k in range(N,0,-1):
                a,x,u=choose(jobs,k,False)
                b,y,v=choose(jobs,k,True)
                if k==1:assert u==v==list(range(N))
                if k==N and not seed:assert (a,b)==(78,80)
                wr.writerow([seed,k,a,b,a-b,x-y])
                batch.append((a,b,a-b,x-y))
            if seed:stats['explore' if seed<47000 else 'confirm'].append(batch)
            else:orig=batch
    out=[]
    for i,(a,b,d,l) in enumerate(orig):
        e=mean(row[i][2] for row in stats['explore'])
        batch=[row[i] for row in stats['confirm']]
        aa,bb,ds,ls=zip(*batch)
        m=mean(ds);rad=3.6*stdev(ds)/len(ds)**.5
        out.append(dict(K=N-i,original_history=a,original_three=b,original_delta=d,original_late=l,
          explore=e,history=mean(aa),three=mean(bb),delta=m,low=round(m-rad,5),high=round(m+rad,5),
          late=mean(ls),win=sum(t>0 for t in ds),tie=ds.count(0),loss=sum(t<0 for t in ds)))
    write('summary',out)
    print('wins',[r['K'] for r in out if r['original_delta']>0])
    print('confirmed',[r['K'] for r in out if r['explore']>0 and r['low']>0])
    print('first',next((r for r in out if r['original_delta']>0),None))
    print('largest',max(out,key=lambda r:r['delta']))
if __name__=='__main__':run()
