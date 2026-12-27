"""Exact coverage on a torus after returning to the origin, one prewrite round."""
from functools import lru_cache
from itertools import product
import csv

def bound(w,h):
    if min(w,h)<2: raise ValueError('both dimensions must be >=2')
    return min(2*h-2,2*w-3)

def horizontal(w,h):
    # Row 0 is swept to the east, row 1 to the west, etc.
    if w==2: raise ValueError('use vertical for a single remaining column')
    marks={}
    for y in range(h-1):
        x,s=(w-1,2) if y%2==0 else (1,1)
        marks[x,y]=marks[x,y+1]=s
    return marks

def vertical(w,h):
    # Enter (1,0) facing east. Traverse vertical runs of H-1 edges.
    marks={(1,0):2}
    for x in range(1,w-1):
        y,s=(h-1,1) if x%2 else (0,2)
        marks[x,y]=marks[x+1,y]=s
    return marks

def faster_plan(w,h):
    return (vertical if w<=h else horizontal)(w,h)

def run(w,h,marks,cap=None):
    """Unmodified four-state rule. Count the start. Stop on actual coverage."""
    assert all(0<x<w and 0<=y<h and s in (1,2,3) for (x,y),s in marks.items())
    state=bytearray(w*h)
    seen=bytearray(w*h)
    left=w*h
    x=y=d=0
    paid_turns=0
    for t in range(1,(cap or w*h+4*(w+h))+1):
        if t==h+1:
            assert (x,y,d)==(0,0,0)
            for (a,b),s in marks.items():state[b*w+a]=s
        p=x+y*w
        if not seen[p]:
            seen[p]=1
            left-=1
            if left==0:return t,paid_turns
        s=state[p]
        if t>h+1 and s in (1,2): paid_turns+=1
        state[p]=(s+1)%4
        d=(d+(0,1,-1,0)[s])%4
        x=(x+(0,1,0,-1)[d])%w
        y=(y+(1,0,-1,0)[d])%h
    return None,paid_turns

def independent(w,h):
    """No mark formula. Enumerate every legal non-repeating suffix by bitmask DP."""
    target=(1<<(w*h))-1
    start=sum(1<<(i*w) for i in range(h))
    @lru_cache(None)
    def visit(p,dir,mask):
        if mask==target:return 0
        best=10**6
        for turn in (0,-1,1):
            d=(dir+turn)%4
            x=(p%w+(1,0,-1,0)[d])%w
            y=(p//w+(0,1,0,-1)[d])%h
            q=x+y*w
            if not mask>>q & 1:
                best=min(best,abs(turn)+visit(q,d,mask|(1<<q)))
        return best
    cost=visit(1,0,start|2)
    return cost,visit.cache_info().currsize

if __name__=='__main__':
    with open('exact.csv','w',newline='') as f:
        wr=csv.writer(f,lineterminator='\n');wr.writerow(['W','H','proposed','exact','DP_states'])
        for w,h in product(range(2,8),repeat=2):
            if (w-1)*h>22:continue
            v,n=independent(w,h)
            assert v==bound(w,h),(w,h,v)
            wr.writerow([w,h,bound(w,h),v,n])
    with open('construct.csv','w',newline='') as f:
        wr=csv.writer(f,lineterminator='\n');wr.writerow(['W','H','min_writes','visits','natural','row_writes','column_writes'])
        cases=list(product(range(2,40),repeat=2))+[(81,81),(41,81),(81,41),(2,81),(81,2),(13,268),(268,13),(127,128),(128,127),(128,128)]
        for w,h in cases:
            opt=faster_plan(w,h)
            t,turns=run(w,h,opt)
            assert t==w*h+1 and turns==len(opt)==bound(w,h)
            v=vertical(w,h)
            assert run(w,h,v)==(t,len(v))
            row=None
            if w>2:
                a=horizontal(w,h)
                assert run(w,h,a)==(t,len(a))
                row=len(a)
            base,_=run(w,h,{})
            assert base==w*h+2*h-1
            wr.writerow([w,h,len(opt),t,base,row,len(v)])
    print('checked',len(cases),'shapes')
