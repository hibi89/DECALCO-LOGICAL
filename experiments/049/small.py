"""Check small alphabets and find counterexamples. No scheduling shortcuts."""
from itertools import product
from batches import run,write
def read(order,seq,c):
    arr=list(order);reads=0
    for x in seq:
        if x in arr:arr.remove(x)
        else:reads+=1
        arr.append(x)
        arr=arr[-c:]
    return tuple(arr),reads
def prewarm(order,forecast):
    a=list(order)
    for x in forecast:
        if x in a:a.remove(x);a.append(x)
    return a
def check():
    rows=[]
    for c in [2,3,4]:
        good=wrong=0;wide=bad=None;first=None
        for n in range(1,7):
            for seq in product(range(c+2),repeat=n):
                init=tuple(range(c))
                end,old=read(init,seq,c)
                new,r=read(prewarm(init,seq),seq,c)
                if len(set(seq))<=c:
                    assert new==end and r==len(set(seq)-set(init)) and r<=old
                    good+=1
                    if bad is None:
                        for guess in product(range(c+2),repeat=n):
                            if len(set(guess))>c:continue
                            e,f=read(prewarm(init,guess),seq,c)
                            if f>old:
                                bad=(seq,guess,old,f);break
                elif r>old and wide is None:wide=(seq,old,r)
        # Independently enumerate all partitions of short strings.
        for n in range(1,8):
            for seq in product(range(3),repeat=n):
                least=n
                for mask in range(1<<(n-1)):
                    j=0;cache=();cost=0
                    for i in range(1,n+1):
                        if i==n or mask&(1<<(i-1)):
                            part=seq[j:i]
                            if len(set(part))>c:break
                            cache,m=read(prewarm(cache,part),part,c)
                            cost+=m;j=i
                    if j==n:least=min(least,cost)
                assert least==run(seq,c,'dp')[0]
                wrong+=1
                if first is None and least<run(seq,c,'long')[0]:first=(seq,least,run(seq,c,'long')[0])
        rows.append(dict(capacity=c,legal=good,partitioned=wrong,oversize=str(wide),forecast=str(bad),greedy=str(first)))
        print(rows[-1],flush=True)
    write('proof_checks',rows)
if __name__=='__main__':check()
