"""Independent full walker, from the first step. Positive vertical axis points up."""
import csv

from collections import Counter

def walk(w,h,changes):
    pos=0j
    heading=1j
    state=Counter()
    seen=set()
    for t in range(1,4*w*h+1):
        if t==h+1:

            for x,y,v in changes:state[complex(x,y)]=v
        seen.add(pos)
        if len(seen)==w*h:return t
        heading*=(1,-1j,1j,1)[state[pos]%4]
        state[pos]+=1
        pos+=heading
        pos=complex(pos.real%w,pos.imag%h)
    raise AssertionError((w,h,changes))

def snake(w,h,bends):
    # Preload a zigzag only on the final bends+1 rows.
    for i,y in enumerate(range(h-1-bends,h-1)):
        x,v=(w-1,2) if i%2==0 else (1,1)
        yield x,y,v
        yield x,y+1,v

with open('first.csv') as src:
    rows=list(csv.DictReader(src))
for r in rows:
    if not r['best']:continue
    changes=[(0,i,int(v)) for i,v in enumerate(r['pattern']) if v!='1']
    assert walk(int(r['w']),int(r['h']),changes)==int(r['best'])
for w in range(2,17):
    for h in range(2,11):
        valid=[int(r['best']) for r in rows if r['best'] and int(r['w'])==w and int(r['h'])==h]
        assert min(valid)==w*h+2*min(w,h)-1
        assert sum(int(r['total']) for r in rows if int(r['w'])==w and int(r['h'])==h)==3**h
with open('strategies.csv','w',newline='') as f:
    write=csv.writer(f,lineterminator='\n').writerow
    write(['w','h','strategy','writes','baseline','visits','saved','saved_minus_writes'])
    for w in [2,3,4,5,8,13,17,41,80,81]:
        base=walk(w,81,[])
        for k in (1,2,3,81):
            t=walk(w,81,[(0,i,2) for i in range(k)])
            write([w,81,'prefix',k,base,t,base-t,base-t-k])
            assert t==w*81+2*w-1
    for w,h in [(81,81),(4,5),(13,17),(17,13),(31,31),(3,81)]:
        base=walk(w,h,[])
        for b in range(h):
            changes=list(snake(w,h,b))
            assert len(set((x,y) for x,y,v in changes))==len(changes)
            t=walk(w,h,changes)
            assert t==base-2*b
            write([w,h,'snake',len(changes),base,t,base-t,base-t-len(changes)])
print(len(rows),'groups checked')
