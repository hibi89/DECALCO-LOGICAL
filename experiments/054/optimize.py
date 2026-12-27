"""Compare a one-shot hint, fixed cuts, and exact bounded segmentation."""
import csv,sys
from pathlib import Path
from random import Random
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'053'))
from cold import demotions
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'051'))
from one import sim,write

def profits(cache,q,c):
    # The threshold for x only depends on the prefix before x.
    newer=set(cache)
    ranks={}
    for x in cache:
        newer.remove(x)
        ranks[x]=newer.copy()
    seen=set();count=[0]*(c+1);highest=0;best=(0,0)
    for x in q:
        if x not in seen:
            if x in ranks:
                d=len(ranks[x]|seen)+1-c
                if d>0:
                    count[d]+=1;highest=max(highest,d)
                    n=0
                    for k in range(1,highest+1):
                        n+=count[k]
                        best=max(best,(n-k,-k))
            seen.add(x)
        yield max(0,count[1]-1),best

def solve(seq,c):
    n=len(seq)
    score=[(0,0)]*(n+1);single=[(0,0)]*(n+1)
    prev=[None]*(n+1);prev1=[None]*(n+1)
    fixed=[];once=(0,0,0)
    cache=();base=0
    for i,x in enumerate(seq):
        for j,(one,(gain,nk)) in enumerate(profits(cache,seq[i:i+c],c),i+1):
            v=(score[i][0]+gain,score[i][1]+nk)
            if prev[j] is None or v>score[j]:
                score[j]=v;prev[j]=(i,-nk)
            v=(single[i][0]+one,single[i][1]-int(one>0))
            if prev1[j] is None or v>single[j]:
                single[j]=v;prev1[j]=(i,int(one>0))
            if one>once[0]:once=(one,i,j)
            if i%c==0 and j==min(n,i+c):fixed.append((i,j,-nk))
        b,cache=sim(cache,[x],cap=c);base+=b
    def trace(prev):
        j=n;parts=[]
        while j:
            i,k=prev[j]
            parts.append((i,j,k));j=i
        return parts[::-1]
    def verify(parts):
        state=();reads=0;marks=0;events=[]
        for i,j,k in parts:
            q=seq[i:j]
            b,end=sim(state,q,cap=c)
            if k:
                keys=demotions(state,q,c)[:k]
                start=list(state)
                for key in keys:
                    start.remove(key);start.insert(0,key)
                t,final=sim(start,q,cap=c)
                assert final==end and len(keys)==k
                events.append((i+1,j,'|'.join(map(str,keys)),b-t))
                reads+=t;marks+=k
            else:reads+=b
            state=end
        return (base-reads-marks,-marks),events
    f,_=verify(fixed)
    s,_=verify(trace(prev1));d,events=verify(trace(prev))
    g,a,b=once
    if g:
        z,shot=verify([(0,a,0),(a,b,1),(b,n,0)])
        assert z==(g,-1)
    else:shot=[]
    assert s==single[n] and d==score[n] and d[0]>=max(f[0],s[0]) and s[0]>=g
    return dict(base=base,once=g,fixed=f[0],fixed_marks=-f[1],single=s[0],single_marks=-s[1],
                net=d[0],marks=-d[1],reads=base-d[0]+d[1]),events,shot
def main():
    edges=list(csv.reader(open('../049/edges.csv',encoding='utf8')))[1:]
    rows=[];details=[]
    for seed in [0,*range(61000,61100)]:
        a=edges.copy()
        if seed:Random(seed).shuffle(a)
        seq=[x for e in a for x in e]
        for c in [4,8,16,32]:
            r,events,shot=solve(seq,c)
            rows.append(dict(seed=seed,C=c,**r))
            if seed==0:
                print(c,r,shot,flush=True)
                for kind,ev in [('once',shot),('best',events)]:
                    for i,j,keys,g in ev:
                        details.append(dict(C=c,method=kind,start=i,end=j,demote=keys,reads_saved=g))
        if seed%20==0:print(seed,flush=True)
    write('results',rows);write('decisions',details)
    for c in [4,8,16,32]:
        rs=[r for r in rows if r['C']==c and r['seed']]
        print(c,{k:mean(x[k] for x in rs) for k in r},sum(x['net']>0 for x in rs))
if __name__=='__main__':main()
