"""All single soft hints. Run from experiments/046."""
import sys,csv,time
from collections import Counter,defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'045'))
from sweep import tasks,ordered,choose,N
from run import raw,write
docs=sorted(raw)
ids={s:i for i,s in enumerate(docs)}
groups=defaultdict(list)
for job in tasks:groups[job[0]].append(job)
def queue(style,seed):
    if style=='blocks':return [z for g in ordered(groups.values(),seed) for z in g]
    return ordered(tasks,seed)
def prepare(jobs):
    edge=[(ids[s],ids[d]) for s,q,d in jobs]
    masks=[0]*len(docs)
    for i,(a,b) in enumerate(edge):
        masks[a]|=1<<i
        masks[b]|=1<<i
    return edge,masks

def evaluate(jobs,k,trace=False):
    edge,masks=prepare(jobs)
    base,_,order=choose(jobs,k,False)
    three=choose(jobs,k,True)[0]
    adds=[1<<(t+k) if t+k<N else 0 for t in range(N)]
    def tail(t,w,c,r):
        for step in range(t,N):
            one=two=0
            for x in c:
                m=masks[x];two|=one&m;one|=m
            opts=(w&two) or (w&one) or w
            bit=opts&-opts
            w=(w^bit)|adds[step]
            for x in edge[bit.bit_length()-1]:
                if x in c:del c[x]
                else:
                    r+=1
                    if len(c)==4:del c[next(iter(c))]
                c[x]=1
        return r
    def visit(c,i,r):
        for x in edge[i]:
            if x in c:del c[x]
            else:
                r+=1
                if len(c)==4:del c[next(iter(c))]
            c[x]=1
        return r
    w=(1<<k)-1;c={};r=0;stats=Counter();choices=0
    high=low=0;best=worst=(0,'-',0,0)
    rows=[]
    for t,i in enumerate(order):
        one=two=0
        for x in c:
            m=masks[x];two|=one&m;one|=m
        hits=w&one;both=w&two
        branches=defaultdict(list)
        for x,m in enumerate(masks):
            if x in c:continue
            opts=(both|(hits&m)) or (hits|(w&m)) or w
            j=(opts&-opts).bit_length()-1
            if j!=i:branches[j].append(x)
        for j,xs in branches.items():
            new=c.copy()
            before=visit(new,j,r)
            total=tail(t+1,(w^(1<<j))|adds[t],new,before)
            d=base-total
            stats[d]+=len(xs);choices+=1
            event=(t+1,docs[xs[0]],i+1,j+1)
            if d>high:high=d;best=event
            if d<low:low=d;worst=event
            if trace:
                rows.append(dict(K=k,step=t+1,old=i+1,new=j+1,marks='|'.join(map(str,xs)),gain=d,
                                 immediate=visit(c.copy(),i,r)-before))
        r=visit(c,i,r);w=(w^(1<<i))|adds[t]
    assert r==base and w==0
    n=N*len(docs)
    total=sum(stats.values())
    assert total<=n
    win=sum(v for d,v in stats.items() if d>0)
    lose=sum(v for d,v in stats.items() if d<0)
    result=dict(K=k,base=base,three=three,changed=total,distinct=choices,win=win,loss=lose,
       tie=n-win-lose,netwin=sum(v for d,v in stats.items() if d>1),
       gain_sum=sum(d*v for d,v in stats.items()),best=high,worst=low)
    for name,event in [('best',best),('worst',worst)]:
        for suffix,v in zip(('step','doc','old','new'),event):result[name+'_'+suffix]=v
    return result,rows

Ks=[22,130,155,9,63,2,1,128,131,49,110]
def main():
    start=time.perf_counter()
    if sys.argv[1]=='original':
        out=[]
        events=[]
        for k in range(1,N+1):
            r,rows=evaluate(tasks,k,k in Ks)
            out.append(r);events.extend(rows)
            if k in Ks: print(k,r['base'],r['best'],r['worst'],r['distinct'],round(time.perf_counter()-start,1),flush=True)
        write('original',out);write('events',events)
        print('done',time.perf_counter()-start)
    else:
        first,count=map(int,sys.argv[1:3])
        with open(f'batch-{first}.csv','x',newline='',encoding='utf8') as f:
            for seed in range(first,first+count):
                for style in ['shuffle','blocks']:
                    jobs=queue(style,seed)
                    for k in Ks:
                        r,_=evaluate(jobs,k)
                        row=dict(seed=seed,style=style,**r)
                        if f.tell()==0:
                            wr=csv.DictWriter(f,fieldnames=list(row),lineterminator='\n');wr.writeheader()
                        wr.writerow(row)
                f.flush()
                if (seed-first)%5==0:print(seed,round(time.perf_counter()-start,2),flush=True)
if __name__=='__main__':main()
