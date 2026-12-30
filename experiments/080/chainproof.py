"""Independent replay of the family from CHAIN.md. Standard library, no network."""
import argparse
import csv
import json
from pathlib import Path
import random


def family(c,k,r):
    if not 2<=k<=c<=32 or not 0<=r<=k: raise ValueError('require 2 <= k <= C <= 32 and 0 <= r <= k')
    return list(range(c+k))+list(range(r))+list(range(c,c+k))


def accepts(seq,c):
    # Input history depends only on the requests, never on admission decisions.
    return [x in seq[max(0,i-c//2):i] or len(set(seq[max(0,i-c):i]))<c
            or seq[max(0,i-2*c):i].count(x)>=2 for i,x in enumerate(seq)]


def replay(seq,c,k,allowed,mask,trace=None):
    cache=[]
    reads=0
    for i,x in enumerate(seq):
        hit=x in cache
        force=c<=i<c+k and (mask>>(i-c))&1
        if hit:
            cache.remove(x)
            cache.append(x)
        else:
            reads+=1
            if len(cache)<c or allowed[i] or force:
                if len(cache)==c: cache.pop(0)
                cache.append(x)
        if trace is not None:
            trace.append(dict(request=i+1,item=x,forced=bool(force),read=not hit,cache=cache[:],total=reads))
    return reads


def verify(full):
    rng=random.Random(80016)
    for k in range(2,33):
        exhaustive=k<=10 and full
        count=0
        lru_checked=0
        for c in range(k,33):
            for r in range(k+1):
                seq=family(c,k,r)
                allow=accepts(seq,c)
                assert not any(allow[c:c+k])
                lru=replay(seq,c,k,[True]*len(seq),0)
                assert lru==c+k+r+k*(c<k+r),(c,k,r,lru)
                lru_checked+=1
                if exhaustive: masks=range(1<<k)
                else:
                    masks={0,(1<<k)-1,1<<rng.randrange(k),(1<<k)-2}
                    masks.update(rng.getrandbits(k) for i in range(12 if full else 1))
                for mask in masks:
                    j=mask.bit_count()
                    expected=c+2*k-max(0,j-r)
                    actual=replay(seq,c,k,allow,mask)
                    assert actual==expected,(c,k,r,j,mask,actual,expected)
                    count+=1
        yield dict(k=k,mode='all' if exhaustive else 'sample',checked=count,lru=lru_checked)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--full',action='store_true')
    p.add_argument('--write',action='store_true')
    p.add_argument('--case',nargs=4,type=int,metavar=('C','k','r','mask'))
    a=p.parse_args()
    if a.case:
        c,k,r,mask=a.case
        seq=family(c,k,r)
        if not 0<=mask<1<<k: raise ValueError('invalid mask')
        trace=[]
        actual=replay(seq,c,k,accepts(seq,c),mask,trace)
        print(json.dumps(dict(reads=actual,gain=c+2*k-actual,trace=trace)))
        return
    rows=list(verify(a.full or a.write))
    path=Path(__file__).with_name('chain.csv')
    if a.write:
        with path.open('x',encoding='utf8',newline='') as f:
            out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            out.writeheader()
            out.writerows(rows)
    if a.full:
        with path.open(encoding='utf8') as f:
            assert list(csv.DictReader(f))==[{k:str(v) for k,v in row.items()} for row in rows]
    for mode in ('all','sample'):
        print(mode,sum(x['checked'] for x in rows if x['mode']==mode))
    print('LRU',sum(x['lru'] for x in rows))


if __name__=='__main__': main()
