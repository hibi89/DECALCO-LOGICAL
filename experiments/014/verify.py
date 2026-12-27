import csv,statistics
from pathlib import Path
from collections import Counter
from itertools import product

def walk(w,h,j,s):
    grid=bytearray(w*h)
    seen=set()
    miss=0
    x=y=0
    dx,dy=0,-1
    for t in range(1,100*w*h+1):
        if t==h+1:
            grid[(1-j)%h*w]=s
        i=x+y*w
        seen.add(i)
        if t==w*h+2*h-1:
            miss=w*h-len(seen)
        if len(seen)==w*h:
            return t,t-(w*h+2*h-1),miss
        if grid[i]==1:dx,dy=-dy,dx
        elif grid[i]==2:dx,dy=dy,-dx
        grid[i]=(grid[i]+1)%4
        x,y=(x+dx)%w,(y+dy)%h
    return None,None,miss

with Path('paired.csv').open() as f:
    rows=list(csv.reader(f))[1:]
data={}
for row in rows:
    w,h,j,s,t,d,m=[int(v) if v else None for v in row]
    assert (w,h,j,s) not in data
    assert walk(w,h,j,s)==(t,d,m)
    data[w,h,j,s]=d
    if s==3:assert d==j+h
assert len(data)==636
for w,h in sorted({k[:2] for k in data}):
    ds=[data[w,h,j,2] for j in range(1,h+1)]
    print(w,h,Counter('timeout' if d is None else 'slower' if d>i else 'same' if d==i else 'faster' for i,d in enumerate(ds,1)))
    if w==81:print('faster/same',[(i,d) for i,d in enumerate(ds,1) if d<=i], 'median',statistics.median(ds),'max',max(ds))
count=0
for w,h in product(range(2,17),repeat=2):
    for j in range(1,h+1):
        assert walk(w,h,j,3)[1]==h+j
        count+=1
print(len(data),'reproduced;',count,'state 3 checks')

