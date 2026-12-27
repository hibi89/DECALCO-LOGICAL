"""Keep physical coordinates fixed. Vary starting direction and marks."""
from pathlib import Path
import csv, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'039'))
from chain import design, vertical

def trace(w,h,east,marks):
    dx,dy=(1,0) if east else (0,1)
    x=y=0
    seen=set()
    mem={}
    for t in range(1,w*h+2*max(w,h)+1):
        if t==1+(w if east else h):
            assert x==y==0 and seen.isdisjoint(marks)
            mem.update(marks)
        p=x,y
        seen.add(p)
        if len(seen)==w*h:return t
        s=mem.get(p,0)
        if s==1:dx,dy=dy,-dx
        if s==2:dx,dy=-dy,dx
        mem[p]=(s+1)%4
        x,y=(x+dx)%w,(y+dy)%h
    raise AssertionError((w,h,east))

def measure(w,h):
    a,b=sorted((w,h))
    up=trace(w,h,False,{})
    right=trace(w,h,True,{})
    assert (up,right)==(w*h+2*h-1,w*h+2*w-1)
    def cost(east,plan):
        if east:plan={(y,-x%h):s for (x,y),s in plan.items()}
        return trace(w,h,east,plan)+len(plan)
    cheap=vertical(a,b) if a==2 else design(a,b,3)
    total=cost(w>h,cheap)
    full=cost(w>h,vertical(a,b))
    assert total==full==min(up,right)-1
    fixed=cost(False,cheap) if w<=h else None
    return [w,h,up,right,up-min(up,right),len(cheap),total,full,up-total,min(up,right)-total,fixed]

if __name__=='__main__':
    shapes=[(w,h) for w in range(2,41) for h in range(2,41)]
    shapes.extend([(2,81),(81,2),(41,81),(81,41),(81,81),(13,268),(268,13),(127,128),(128,127)])
    with open('compare.csv','w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('width height up east turn_only_gain sparse_writes sparse_total full_total gain_vs_up gain_vs_best_empty fixed_up_sparse_total'.split())
        for w,h in shapes:out.writerow(measure(w,h))
    print(len(shapes))
