"""Independent coordinate implementation. Check the post-exploration prediction."""
from collections import Counter
from random import Random
from pathlib import Path
import csv

def finish(w,h,k,turn):
    p=0j
    d=-1j
    state=Counter()
    seen=set()
    for n in range(1,4*w*h+1):
        if n==h+1:
            state[complex(0,(-k)%h)]=0
        seen.add(p)
        if n==w*h+2*h-1:
            left=w*h-len(seen)
        if len(seen)==w*h:
            return n,left
        d*=1j**(0,1,-1,turn)[state[p]%4]
        state[p]+=1
        p=complex((p+d).real%w,(p+d).imag%h)
    return None,left

if __name__=='__main__':
    folder=Path(__file__).parent
    with (folder/'runs.csv').open() as src:
        rows=list(csv.reader(src))[1:]
    assert len(rows)==636
    for a,b,c,d,e,f,g in rows:
        assert finish(*map(int,(a,b,c,d)))==(int(f) if f else None,int(g))
    rng=Random(12012)
    excluded={(int(row[0]),int(row[1])) for row in rows}
    pool=[(w,h) for w in range(2,51) for h in range(2,51) if (w,h) not in excluded]
    sizes=[(2,2),(2,51),(51,2)]+rng.sample(pool[1:],60)
    count=0
    with (folder/'check.csv').open('w',newline='') as out:
        write=csv.writer(out).writerow
        write(['width','height','index','predicted','observed','missed_at_baseline'])
        for w,h in sizes:
            for k in range(h):
                predicted=w*h+2*h+k
                actual,missed=finish(w,h,k,0)
                assert predicted==actual and missed==min(k+1,w-1),(w,h,k,predicted,actual,missed)
                write([w,h,k,predicted,actual,missed])
                count+=1
    print('636 replayed',len(sizes),count)
