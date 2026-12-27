import sys
from pathlib import Path
from random import Random
from time import perf_counter_ns
from statistics import mean,median
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'046'))
from probe import tasks,queue,docs,choose,N,write
from run import parse
KS=[1,2,9,22,63,130,155]
def play(jobs,k,kind,seed=0,actual=False,log=True):
    cache={};masks={};reads=0;risks=0;used=0;cue='';rec=[]
    for i,(s,q,d) in enumerate(jobs):
        for x in (s,d):masks[x]=masks.get(x,0)|(1<<i)
    window=(1<<k)-1
    for step in range(1,N+1):
        one=two=0
        for x in cache:
            mask=masks[x]
            two|=one&mask
            one|=mask
        eligible=window&two or window&one or window
        i=(eligible&-eligible).bit_length()-1
        s,q,d=jobs[i]
        if len(cache)==4 and s not in cache and d==next(iter(cache)):
            risks+=1
            if kind=='all' or (kind=='once' and not used):
                cache[d]=cache.pop(d)
                if not used:used=step
            elif not used and kind in ('cue','random'):
                options={}
                for x,mask in masks.items():
                    if x in cache:continue
                    cand=(one&mask&window) or ((one|mask)&window)
                    j=(cand&-cand).bit_length()-1
                    if j==i:continue
                    a,_,b=jobs[j]
                    if (a in cache or b in cache) and not (a not in cache and b==d):
                        options[j]=x
                if options:
                    if kind=='cue':i=min(options);cue=options[i];used=step
                    else:
                        choices={}
                        for x,mask in masks.items():
                            if x in cache:continue
                            cand=(one&mask&window) or ((one|mask)&window)
                            j=(cand&-cand).bit_length()-1
                            if j!=i:choices[j]=x
                        i=Random(seed*10000+step*10+k).choice(sorted(choices))
                        cue=choices[i];used=step
                    s,q,d=jobs[i]
        window^=1<<i
        if step+k<=N:window|=1<<(step+k-1)
        for x in (s,d):
            if x in cache:v=cache.pop(x)
            else:
                reads+=1
                if len(cache)==4:del cache[next(iter(cache))]
                v=parse(x) if actual else None
            cache[x]=v
            if actual:
                assert v[0].startswith('#')
                if x==s:assert (s,q,d) in v[1]
        if log:rec.append((i,tuple(cache)))
    return reads,risks,used,cue,rec

def main():
    out=[]
    for seed in [0,*range(52000,52200)]:
        for style in (['original'] if not seed else ['shuffle','blocks']):
            jobs=queue(style,seed)
            for k in KS:
                a,n,_,_,base=play(jobs,k,'base')
                assert len(set(i for i,_ in base))==N
                if not seed or seed<52003:assert choose(jobs,k,False)[0]==a
                once,_,_,_,u=play(jobs,k,'once')
                all_,_,_,_,v=play(jobs,k,'all')
                assert u==v==base and once==a-bool(n) and all_==a-n
                b,_,t,c,tr=play(jobs,k,'cue',seed)
                r,_,rt,_,rr=play(jobs,k,'random',seed)
                assert rt==t and len(set(i for i,_ in tr))==len(set(i for i,_ in rr))==N
                if t:
                    before=set(base[t-2][1])|{c}
                    pending=[i for i in range(N) if i not in {j for j,_ in base[:t-1]}][:k]
                    assert tr[t-1][0]==max(pending,key=lambda i:sum(x in before for x in jobs[i][::2]))
                out.append(dict(style=style,seed=seed,K=k,base=a,risks=n,once=once,all=all_,cue=b,random=r,step=t,doc=c))
        if seed%50==0:print(seed,flush=True)
    write('runs',out)
    summary=[]
    for style in ('original','shuffle','blocks'):
        for k in KS:
            group=[r for r in out if r['style']==style and r['K']==k]
            row=dict(style=style,K=k,n=len(group),activated=sum(bool(r['step']) for r in group),
                     win=sum(r['cue']<r['base'] for r in group),loss=sum(r['cue']>r['base'] for r in group))
            for name in ['base','cue','random','once','all']:row[name]=mean(r[name] for r in group)
            summary.append(row)
    write('summary',summary)
def bench():
    times=[]
    for i in range(22):
        cases=[(k,kind) for k in KS for kind in ['base','cue','all']]
        Random(53000+i).shuffle(cases)
        for k,kind in cases:
            t=perf_counter_ns()
            reads=play(tasks,k,kind,actual=True,log=False)[0]
            ms=(perf_counter_ns()-t)/1e6
            if i:times.append(dict(trial=i,K=k,method=kind,reads=reads,ms=ms))
    write('timing',times)
    for k in KS:
        print(k,*(round(median(r['ms'] for r in times if r['K']==k and r['method']==m),3) for m in ['base','cue','all']))
if __name__=='__main__':
    if 'bench' in sys.argv:bench()
    else:main()
