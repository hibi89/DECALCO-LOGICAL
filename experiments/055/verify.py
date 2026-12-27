from collections import defaultdict
import csv
def play(w,h,at,v):
    cells={}
    x=y=d=0
    for t in range(1,w*h+2*h):
        if len(cells)==w*h:return t-1
        p=x,y
        if p not in cells and len(cells)==w*h-1:return t
        z=cells.get(p,0)
        if t==at:
            if z==v:return -1
            z=v
        cells[p]=(z+1)%4
        d=(d+(0,1,-1,0)[z])%4
        x=(x+(0,1,0,-1)[d])%w
        y=(y+(1,0,-1,0)[d])%h
    return float('inf')
data=defaultdict(list)
for r in csv.DictReader(open('out.csv')):
    data[int(r['w']),int(r['h'])].append(r)
total=0
for (w,h),rows in data.items():
    target=w*h+2*min(w,h)-2-(w==2)
    assert min(float(r['best']) for r in rows)==target
    assert play(w,h,h,1 if w>=h else 2)==target+(w==2)
    if w<=8 and h<=8:
        runs=[play(w,h,t,v) for t in range(1,w*h+2*h-1) for v in range(4)]
        runs=[a for a in runs if a>=0]
        total+=len(runs)
        base=w*h+2*h-1
        assert sum(a<base for a in runs)==sum(int(r['faster']) for r in rows)
        assert sum(a==base for a in runs)==sum(int(r['equal']) for r in rows)
        assert min(runs)==target
print(len(data),total)
