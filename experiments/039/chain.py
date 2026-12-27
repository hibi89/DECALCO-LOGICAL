"""Prefix of an alternating turn chain. Columns count from the right."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'038'))
from routes import run, horizontal, vertical, bound

def chain(w,h,k,correct=True):
    assert w>=3 and h>=3 and 3<=k<=2*w-3 and k%2
    if k==2*w-3 and correct:return vertical(w,h)
    marks={(w-1,0):2}
    for i in range(k//2):
        if correct and k%4==1 and i==k//2-1:i+=1
        x=w-1-i
        y,state=(h-1,2) if i%2==0 else (1,1)
        marks[(x,y)]=marks[(x-1,y)]=state
    return marks

def design(w,h,k):
    if not 3<=w<=h or not 3<=k<=2*w-3:
        raise ValueError('requires 3 <= width <= height, 3 <= k <= 2*width-3')
    if k%2:return chain(w,h,k)
    return {(1,0):1,**{(x+1,y):s for (x,y),s in chain(w-1,h,k-1).items()}}

def row_tail(w,h):
    return {(w-1,h-2):2,(w-1,h-1):2}

def standard(n,k):
    if k==0:return {}
    if k==1:return {(1,0):3}
    if k==2:return row_tail(n,n)
    return design(n,n,k)

if __name__=='__main__':
    import json,csv
    with open('budget.csv','w',newline='') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(['writes','visits','new_savings_vs_natural','savings_after_writes','paid_turns','additional_revisits'])
        marks=[]
        for k in range(160):
            plan=standard(81,k)
            assert len(plan)==k
            t,turns=run(81,81,plan)
            target=6722 if k<=1 else 6720 if k==2 else 6721-k
            assert t==target and t-6562+k>=159,(k,t)
            marks.append([[x,y,s] for (x,y),s in plan.items()])
            wr.writerow([k,t,6722-t,6722-t-k,turns,t-6562])
    Path('marks.json').write_text(json.dumps(marks,separators=(',',':')))
    print('five without correction',run(81,81,chain(81,81,5,False)))
    with open('other_sizes.csv','w',newline='') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(['width','height','K_min','K_max','cases','savings_with_writes'])
        for w,h in [(i,j) for i in range(3,23) for j in range(i,33)]+[(3,111),(15,83),(37,80),(54,99),(66,67),(80,84)]:
            for k in range(3,2*w-2):
                plan=design(w,h,k)
                assert len(plan)==k
                visits,turns=run(w,h,plan)
                assert turns==2*w-3 and visits==w*h+1+bound(w,h)-k,(w,h,k,visits)
            wr.writerow([w,h,3,2*w-3,2*w-5,2*(h-w)+1])
    print('verified')
