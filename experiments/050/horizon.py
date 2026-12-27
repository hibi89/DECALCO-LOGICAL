"""Confirmed lookahead and erroneous hints. Offline model with fixed requests."""
import sys,csv,random
from pathlib import Path
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'049'))
from batches import write,run
edges=[tuple(e) for e in list(csv.reader(open('../049/edges.csv',encoding='utf8')))[1:]]
universe=sorted({x for e in edges for x in e})
others={x:[v for v in universe if v!=x] for x in universe}
C=8
rates=(0,10,25,50,75,100)
def replay(seq,h,forecast=None,exact=True):
    old={};cache={}
    at=miss=changed=0
    while at<len(seq):
        end=at;seen=set()
        while end<min(at+h,len(seq)):
            x=seq[end]
            if len(seen)==C and x not in seen:break
            seen.add(x);end+=1
        marks=seq[at:end] if forecast is None else forecast[at:end]
        for x in marks:
            if x in cache:cache[x]=cache.pop(x)
        for x in seq[at:end]:
            old.pop(x,None)
            old[x]=1
            if len(old)>C:del old[next(iter(old))]
            if x in cache:del cache[x]
            else:
                miss+=1
                if len(cache)==C:del cache[next(iter(cache))]
            cache[x]=1
        changed+=tuple(old)!=tuple(cache)
        at=end
    if exact:assert changed==0
    return miss,changed
def main():
    rows=[];errors=[]
    for seed in [0,*range(56000,56100)]:
        a=edges.copy()
        if seed:random.Random(seed).shuffle(a)
        seq=[x for e in a for x in e]
        truth=run(seq,C,'lru')[0]
        full=run(seq,C,'long')[0]
        for h in [1,2,4,8,16,32,len(seq)]:
            reads,_=replay(seq,h)
            assert reads<=truth
            if h==1:assert reads==truth
            if h==len(seq):assert reads==full
            rows.append(dict(seed=seed,H=h,base=truth,reads=reads,gain=truth-reads))
        r=random.Random(57000+seed)
        chance=[r.random()*100 for _ in seq]
        wrong=[r.choice(others[x]) for x in seq]
        safe=[x if i%8<2 else None for i,x in enumerate(seq)]
        cautious=replay(seq,8,safe,False)[0]
        pair=replay(seq,2)[0]
        for rate in rates:
            for known in [0,2]:
                guess=[wrong[i] if chance[i]<rate and i%8>=known else x for i,x in enumerate(seq)]
                miss,diffs=replay(seq,8,guess,rate==0)
                if rate==0:assert miss==rows[-4]['reads']
                errors.append(dict(seed=seed,known=known,error=rate,base=truth,reads=miss,gain=truth-miss,
                  shifted_blocks=diffs,first_two=cautious,pair=pair))
    write('horizon',rows);write('error',errors)
    for h in sorted({r['H'] for r in rows}):
        a=[r for r in rows if r['H']==h]
        print(h,a[0]['reads'],mean(r['gain'] for r in a[1:]))
    for known in [0,2]:
        for rate in rates:
            a=[r for r in errors if r['known']==known and r['error']==rate and r['seed']]
            g=[r['gain'] for r in a]
            print(known,rate,mean(g),min(g),max(g),sum(d<0 for d in g),mean(r['shifted_blocks'] for r in a))
    print('safe',mean(r['base']-r['first_two'] for r in a),'pairs',mean(r['base']-r['pair'] for r in a))
if __name__=='__main__':main()
